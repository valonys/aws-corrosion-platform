"""
Production Lambda handler for processing inspection documents
Triggered by S3 uploads, performs professional corrosion analysis
"""

import json
import os
import boto3
import logging
from datetime import datetime
from typing import Dict, Any
from urllib.parse import unquote_plus

# Import our analysis modules
import sys
sys.path.append('/opt/python')  # Lambda layer path

from app.agent.bedrock_client import create_bedrock_analyzer

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
sns_client = boto3.client('sns')
cloudwatch = boto3.client('cloudwatch')

# Environment variables
INSPECTION_BUCKET = os.getenv('INSPECTION_BUCKET')
REPORTS_BUCKET = os.getenv('REPORTS_BUCKET')
INSPECTION_TABLE = os.getenv('INSPECTION_TABLE')
CRITICAL_ALERTS_TOPIC = os.getenv('CRITICAL_ALERTS_TOPIC')
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')

def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for processing inspection document uploads
    
    Args:
        event: S3 event containing upload details
        context: Lambda context
        
    Returns:
        Processing result
    """
    
    try:
        logger.info(f"🔍 Processing inspection upload event: {json.dumps(event)}")
        
        # Extract S3 event details
        if 'Records' not in event:
            raise ValueError("No S3 records found in event")
        
        results = []
        
        for record in event['Records']:
            try:
                # Extract S3 information
                bucket = record['s3']['bucket']['name']
                key = unquote_plus(record['s3']['object']['key'])
                
                logger.info(f"📄 Processing document: s3://{bucket}/{key}")
                
                # Process the inspection document
                result = process_inspection_document(bucket, key)
                results.append(result)
                
                # Store results in DynamoDB
                store_inspection_record(key, result)
                
                # Check for critical findings and alert
                if has_critical_findings(result):
                    send_critical_alert(key, result)
                
                # Send metrics to CloudWatch
                send_metrics(result)
                
            except Exception as e:
                logger.error(f"❌ Failed to process record {record}: {str(e)}")
                results.append({
                    "status": "error",
                    "key": record.get('s3', {}).get('object', {}).get('key', 'unknown'),
                    "error": str(e)
                })
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": f"Processed {len(results)} documents",
                "results": results
            })
        }
        
    except Exception as e:
        logger.error(f"❌ Handler error: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": str(e)
            })
        }

def process_inspection_document(bucket: str, key: str) -> Dict[str, Any]:
    """Process a single inspection document"""
    
    try:
        # Initialize Bedrock analyzer
        analyzer = create_bedrock_analyzer(region=AWS_REGION)
        
        # Get document content (in production, would use PDF parsing tool)
        document_content = get_document_content(bucket, key)
        
        # Perform professional corrosion analysis
        analysis_result = analyzer.analyze_document(document_content, key)
        
        # Generate report key
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_filename = os.path.splitext(os.path.basename(key))[0]
        report_key = f"reports/{timestamp}_{base_filename}.json"
        
        # Save analysis report to S3
        s3_client.put_object(
            Bucket=REPORTS_BUCKET,
            Key=report_key,
            Body=json.dumps(analysis_result, indent=2).encode('utf-8'),
            ContentType='application/json',
            Metadata={
                'source_document': key,
                'analysis_timestamp': datetime.now().isoformat(),
                'analysis_method': 'bedrock_professional'
            }
        )
        
        logger.info(f"✅ Analysis completed for {key}, report saved to {report_key}")
        
        return {
            "status": "completed",
            "source_key": key,
            "report_key": report_key,
            "analysis_summary": extract_summary(analysis_result),
            "processing_timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Failed to process {key}: {str(e)}")
        return {
            "status": "failed",
            "source_key": key,
            "error": str(e),
            "processing_timestamp": datetime.now().isoformat()
        }

def get_document_content(bucket: str, key: str) -> str:
    """Extract content from uploaded document"""
    
    try:
        # In production, would use proper PDF parsing
        # For now, return metadata for analysis
        obj_metadata = s3_client.head_object(Bucket=bucket, Key=key)
        
        return f"""
        INSPECTION DOCUMENT METADATA
        
        Document: {key}
        Upload Time: {obj_metadata.get('LastModified', 'Unknown')}
        Size: {obj_metadata.get('ContentLength', 0)} bytes
        
        Note: This is a placeholder for PDF content extraction.
        In production, this would contain the full extracted text from the PDF.
        """
        
    except Exception as e:
        logger.error(f"Failed to get document content: {e}")
        return f"Document: {key}\nError extracting content: {str(e)}"

def store_inspection_record(key: str, result: Dict[str, Any]) -> None:
    """Store inspection record in DynamoDB"""
    
    try:
        table = dynamodb.Table(INSPECTION_TABLE)
        
        # Generate inspection ID
        inspection_id = f"INSP-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # Extract key metrics
        summary = result.get('analysis_summary', {})
        
        item = {
            'inspection_id': inspection_id,
            'timestamp': datetime.now().isoformat(),
            'source_document': key,
            'report_key': result.get('report_key'),
            'status': result.get('status'),
            'findings_count': summary.get('total_findings', 0),
            'critical_count': summary.get('critical_count', 0),
            'high_count': summary.get('high_count', 0),
            'severity': determine_overall_severity(summary),
            'processing_method': 'bedrock_professional',
            'ttl': int(datetime.now().timestamp()) + (7 * 365 * 24 * 60 * 60)  # 7 years retention
        }
        
        table.put_item(Item=item)
        logger.info(f"✅ Stored inspection record: {inspection_id}")
        
    except Exception as e:
        logger.error(f"❌ Failed to store inspection record: {e}")

def has_critical_findings(result: Dict[str, Any]) -> bool:
    """Check if analysis contains critical findings"""
    
    summary = result.get('analysis_summary', {})
    critical_count = summary.get('critical_count', 0)
    
    return critical_count > 0

def send_critical_alert(key: str, result: Dict[str, Any]) -> None:
    """Send SNS alert for critical findings"""
    
    try:
        summary = result.get('analysis_summary', {})
        
        message = {
            "alert_type": "CRITICAL_CORROSION_FINDING",
            "timestamp": datetime.now().isoformat(),
            "document": key,
            "report": result.get('report_key'),
            "findings": {
                "total": summary.get('total_findings', 0),
                "critical": summary.get('critical_count', 0),
                "high": summary.get('high_count', 0)
            },
            "action_required": "IMMEDIATE INSPECTION AND ASSESSMENT REQUIRED"
        }
        
        sns_client.publish(
            TopicArn=CRITICAL_ALERTS_TOPIC,
            Subject=f"🚨 CRITICAL: Corrosion Finding Detected - {os.path.basename(key)}",
            Message=json.dumps(message, indent=2)
        )
        
        logger.info(f"🚨 Critical alert sent for {key}")
        
    except Exception as e:
        logger.error(f"❌ Failed to send critical alert: {e}")

def send_metrics(result: Dict[str, Any]) -> None:
    """Send custom metrics to CloudWatch"""
    
    try:
        summary = result.get('analysis_summary', {})
        
        metrics = [
            {
                'MetricName': 'InspectionsProcessed',
                'Value': 1,
                'Unit': 'Count'
            },
            {
                'MetricName': 'TotalFindings',
                'Value': summary.get('total_findings', 0),
                'Unit': 'Count'
            },
            {
                'MetricName': 'CriticalFindings',
                'Value': summary.get('critical_count', 0),
                'Unit': 'Count'
            },
            {
                'MetricName': 'HighFindings',
                'Value': summary.get('high_count', 0),
                'Unit': 'Count'
            }
        ]
        
        cloudwatch.put_metric_data(
            Namespace='CorrosionAnalysis',
            MetricData=metrics
        )
        
        logger.info("📊 Metrics sent to CloudWatch")
        
    except Exception as e:
        logger.error(f"❌ Failed to send metrics: {e}")

def extract_summary(analysis_result: Dict[str, Any]) -> Dict[str, Any]:
    """Extract key summary metrics from analysis result"""
    
    summary = analysis_result.get('summary', {})
    
    return {
        'total_findings': summary.get('total_findings', 0),
        'critical_count': summary.get('critical_count', 0),
        'high_count': summary.get('high_count', 0),
        'medium_count': summary.get('medium_count', 0),
        'low_count': summary.get('low_count', 0),
        'overall_condition': summary.get('overall_asset_condition', 'unknown'),
        'professional_analysis_applied': analysis_result.get('professional_enhancement', {}).get('corrosion_science_applied', False)
    }

def determine_overall_severity(summary: Dict[str, Any]) -> str:
    """Determine overall severity level"""
    
    if summary.get('critical_count', 0) > 0:
        return 'CRITICAL'
    elif summary.get('high_count', 0) > 0:
        return 'HIGH'
    elif summary.get('medium_count', 0) > 0:
        return 'MEDIUM'
    else:
        return 'LOW'
