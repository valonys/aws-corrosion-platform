import os
import json
import boto3
import re
from typing import Dict, Any, List, Optional
from pypdf import PdfReader
from io import BytesIO
from datetime import datetime

# Environment variables
INSPECTION_BUCKET = os.environ.get("INSPECTION_BUCKET")
REPORTS_BUCKET = os.environ.get("REPORTS_BUCKET")

# Initialize AWS clients
s3_client = boto3.client("s3")

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract text content from PDF bytes"""
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
        text_content = []
        
        for page_num, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_content.append(f"--- Page {page_num + 1} ---\n{page_text}\n")
        
        return "\n".join(text_content)
    except Exception as e:
        raise Exception(f"Failed to extract text from PDF: {str(e)}")

def parse_measurements(text: str) -> List[Dict[str, Any]]:
    """Extract numerical measurements from text using regex patterns"""
    measurements = []
    
    # Common measurement patterns
    patterns = {
        'wall_thickness': r'(?:wall\s+thickness|thickness)[:\s]*(\d+(?:\.\d+)?)\s*mm',
        'depth': r'(?:depth|deep)[:\s]*(\d+(?:\.\d+)?)\s*mm',
        'length': r'(?:length|long)[:\s]*(\d+(?:\.\d+)?)\s*(?:mm|cm)',
        'width': r'(?:width|wide)[:\s]*(\d+(?:\.\d+)?)\s*(?:mm|cm)',
        'diameter': r'(?:diameter|dia)[:\s]*(\d+(?:\.\d+)?)\s*(?:mm|cm)',
        'area': r'(?:area)[:\s]*(\d+(?:\.\d+)?)\s*(?:cm2|cm²|sq\s*cm)'
    }
    
    for measurement_type, pattern in patterns.items():
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            try:
                value = float(match.group(1))
                measurements.append({
                    'type': measurement_type,
                    'value': value,
                    'unit': 'mm' if measurement_type != 'area' else 'cm2',
                    'context': match.group(0)
                })
            except (ValueError, IndexError):
                continue
    
    return measurements

def identify_defect_types(text: str) -> List[str]:
    """Identify types of defects mentioned in the text"""
    defect_keywords = {
        'pitting': ['pitting', 'pit', 'pitted'],
        'general_corrosion': ['general corrosion', 'uniform corrosion', 'corrosion'],
        'crevice_corrosion': ['crevice', 'crevice corrosion'],
        'cracking': ['crack', 'cracking', 'fissure'],
        'erosion': ['erosion', 'erosive', 'wear'],
        'coating_failure': ['coating', 'paint', 'protective coating', 'coating failure']
    }
    
    found_defects = []
    text_lower = text.lower()
    
    for defect_type, keywords in defect_keywords.items():
        for keyword in keywords:
            if keyword in text_lower:
                found_defects.append(defect_type)
                break
    
    return found_defects

def extract_component_info(text: str) -> List[Dict[str, Any]]:
    """Extract component and location information"""
    components = []
    
    # Common component patterns
    component_patterns = [
        r'(?:component|part|section)[:\s]+([A-Z0-9\-]+)',
        r'(?:pump|tank|vessel|pipe|pipeline)[:\s]+([A-Z0-9\-]+)',
        r'([A-Z]+[0-9]+[A-Z0-9]*)',  # Generic alphanumeric IDs
    ]
    
    for pattern in component_patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            component_id = match.group(1).upper()
            if len(component_id) >= 2:  # Filter out very short matches
                components.append({
                    'component_id': component_id,
                    'context': match.group(0)
                })
    
    return components

def classify_severity(defect_type: str, measurements: List[Dict[str, Any]], text: str) -> str:
    """Basic severity classification based on defect type and measurements"""
    
    # Get depth measurements
    depths = [m['value'] for m in measurements if m['type'] == 'depth']
    wall_thicknesses = [m['value'] for m in measurements if m['type'] == 'wall_thickness']
    
    # Critical keywords
    critical_keywords = ['immediate', 'critical', 'urgent', 'shutdown', 'safety']
    high_keywords = ['significant', 'major', 'extensive', 'severe']
    
    text_lower = text.lower()
    
    # Check for critical keywords
    if any(keyword in text_lower for keyword in critical_keywords):
        return 'CRITICAL'
    
    # Check for high severity keywords
    if any(keyword in text_lower for keyword in high_keywords):
        return 'HIGH'
    
    # Severity based on measurements
    if depths and wall_thicknesses:
        max_depth = max(depths)
        min_thickness = min(wall_thicknesses)
        if max_depth > min_thickness * 0.5:  # More than 50% wall loss
            return 'CRITICAL'
        elif max_depth > min_thickness * 0.3:  # More than 30% wall loss
            return 'HIGH'
        elif max_depth > min_thickness * 0.1:  # More than 10% wall loss
            return 'MEDIUM'
    
    # Severity based on defect type
    if defect_type == 'cracking':
        return 'HIGH'
    elif defect_type == 'pitting' and depths and max(depths) > 2.0:
        return 'HIGH'
    elif defect_type in ['general_corrosion', 'crevice_corrosion']:
        return 'MEDIUM'
    
    return 'LOW'

def extract_findings_from_text(text: str) -> Dict[str, Any]:
    """Main function to extract structured findings from inspection text"""
    
    # Extract basic information
    measurements = parse_measurements(text)
    defect_types = identify_defect_types(text)
    components = extract_component_info(text)
    
    findings = []
    
    # Create findings based on extracted information
    if defect_types or measurements:
        # Group measurements by component if possible
        for i, defect_type in enumerate(defect_types or ['general_corrosion']):
            component_id = components[min(i, len(components)-1)]['component_id'] if components else f"Component_{i+1}"
            
            # Get relevant measurements
            relevant_measurements = {}
            for measurement in measurements:
                if measurement['type'] not in relevant_measurements:
                    relevant_measurements[measurement['type']] = measurement['value']
            
            # Classify severity
            severity = classify_severity(defect_type, measurements, text)
            
            # Determine classification (NI/NC)
            classification = 'NI' if severity in ['HIGH', 'CRITICAL'] else 'NC'
            
            # Generate recommendation
            recommendations = {
                'CRITICAL': 'Immediate shutdown and repair required',
                'HIGH': 'Schedule repair within 30 days, increase monitoring',
                'MEDIUM': 'Schedule maintenance within 6 months',
                'LOW': 'Monitor at next scheduled inspection'
            }
            
            finding = {
                'component': component_id,
                'location': f"As per inspection report section {i+1}",
                'classification': classification,
                'defect_type': defect_type,
                'measurements': relevant_measurements,
                'severity': severity,
                'recommendation': recommendations.get(severity, 'Monitor condition'),
                'rationale': f"Based on {defect_type} with severity indicators in inspection text"
            }
            
            findings.append(finding)
    
    # If no specific findings, create a general assessment
    if not findings:
        findings.append({
            'component': 'General Assessment',
            'location': 'Overall inspection area',
            'classification': 'NC',
            'defect_type': 'none',
            'measurements': {},
            'severity': 'LOW',
            'recommendation': 'Continue normal operation, maintain inspection schedule',
            'rationale': 'No significant defects identified in inspection report'
        })
    
    # Create summary
    ni_count = sum(1 for f in findings if f['classification'] == 'NI')
    nc_count = sum(1 for f in findings if f['classification'] == 'NC')
    critical_count = sum(1 for f in findings if f['severity'] == 'CRITICAL')
    high_count = sum(1 for f in findings if f['severity'] == 'HIGH')
    
    # Determine overall condition
    if critical_count > 0:
        overall_condition = 'critical'
    elif high_count > 0:
        overall_condition = 'poor'
    elif ni_count > nc_count:
        overall_condition = 'fair'
    else:
        overall_condition = 'good'
    
    return {
        'inspection_metadata': {
            'report_id': f"AUTO_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'inspection_date': datetime.now().strftime('%Y-%m-%d'),
            'inspector': 'Automated Analysis',
            'asset_type': 'pipeline'  # Default, could be improved with text analysis
        },
        'findings': findings,
        'summary': {
            'total_findings': len(findings),
            'ni_count': ni_count,
            'nc_count': nc_count,
            'critical_count': critical_count,
            'high_count': high_count,
            'overall_asset_condition': overall_condition,
            'next_inspection_recommended': '12 months' if overall_condition == 'good' else '6 months'
        }
    }

def lambda_handler(event, context):
    """
    AWS Lambda handler for PDF parsing tool
    
    Expected event format:
    {
        "s3_bucket": "bucket-name",
        "s3_key": "path/to/file.pdf"
    }
    """
    try:
        # Extract parameters
        s3_bucket = event.get("s3_bucket", INSPECTION_BUCKET)
        s3_key = event["s3_key"]
        
        print(f"Processing PDF: s3://{s3_bucket}/{s3_key}")
        
        # Download PDF from S3
        response = s3_client.get_object(Bucket=s3_bucket, Key=s3_key)
        pdf_bytes = response['Body'].read()
        
        # Extract text from PDF
        text_content = extract_text_from_pdf(pdf_bytes)
        
        # Extract structured findings
        findings = extract_findings_from_text(text_content)
        
        # Save parsed results to S3
        output_key = f"parsed/{datetime.now().strftime('%Y%m%d_%H%M%S')}_{os.path.basename(s3_key)}.json"
        
        s3_client.put_object(
            Bucket=REPORTS_BUCKET,
            Key=output_key,
            Body=json.dumps(findings, indent=2).encode('utf-8'),
            ContentType='application/json'
        )
        
        print(f"Parsed results saved to: s3://{REPORTS_BUCKET}/{output_key}")
        
        return {
            'statusCode': 200,
            'parsed_key': output_key,
            'findings': findings,
            'text_length': len(text_content),
            'message': f'Successfully parsed PDF with {len(findings["findings"])} findings'
        }
        
    except KeyError as e:
        error_msg = f"Missing required parameter: {str(e)}"
        print(error_msg)
        return {
            'statusCode': 400,
            'error': error_msg
        }
    
    except Exception as e:
        error_msg = f"Error processing PDF: {str(e)}"
        print(error_msg)
        return {
            'statusCode': 500,
            'error': error_msg
        }

# For local testing
if __name__ == "__main__":
    # Test event
    test_event = {
        "s3_bucket": "test-bucket",
        "s3_key": "test/sample.pdf"
    }
    
    result = lambda_handler(test_event, None)
    print(json.dumps(result, indent=2))
