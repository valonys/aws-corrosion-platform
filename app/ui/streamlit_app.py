import os
import json
import time
import requests
import streamlit as st
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List
from io import BytesIO
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.utils import ImageReader
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from PIL import Image as PILImage

# Page configuration
st.set_page_config(
    page_title="Corrosion Inspection Agent",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS with Tw Cen MT font and modern styling
st.markdown("""
<style>
@import url('https://fonts.cdnfonts.com/css/tw-cen-mt');

* {
    font-family: 'Tw Cen MT', 'Arial', sans-serif !important;
}

.main-header {
    font-size: 3rem;
    font-weight: bold;
    text-align: center;
    color: #1f2937;
    margin-bottom: 2rem;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
}

.sub-header {
    font-size: 1.5rem;
    color: #4b5563;
    text-align: center;
    margin-bottom: 3rem;
}

.metric-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 1rem;
    border-radius: 10px;
    color: white;
    text-align: center;
    margin: 0.5rem 0;
}

.severity-critical {
    background: linear-gradient(135deg, #ff6b6b 0%, #ee5a52 100%);
    color: white;
    padding: 0.5rem 1rem;
    border-radius: 20px;
    font-weight: bold;
    text-align: center;
}

.severity-high {
    background: linear-gradient(135deg, #ffa726 0%, #ff9800 100%);
    color: white;
    padding: 0.5rem 1rem;
    border-radius: 20px;
    font-weight: bold;
    text-align: center;
}

.severity-medium {
    background: linear-gradient(135deg, #ffeb3b 0%, #fbc02d 100%);
    color: #333;
    padding: 0.5rem 1rem;
    border-radius: 20px;
    font-weight: bold;
    text-align: center;
}

.severity-low {
    background: linear-gradient(135deg, #4caf50 0%, #388e3c 100%);
    color: white;
    padding: 0.5rem 1rem;
    border-radius: 20px;
    font-weight: bold;
    text-align: center;
}

.upload-area {
    border: 2px dashed #cbd5e0;
    border-radius: 10px;
    padding: 2rem;
    text-align: center;
    background: #f7fafc;
    margin: 1rem 0;
}

.status-success {
    background: #d4edda;
    color: #155724;
    padding: 1rem;
    border-radius: 8px;
    border-left: 4px solid #28a745;
}

.status-error {
    background: #f8d7da;
    color: #721c24;
    padding: 1rem;
    border-radius: 8px;
    border-left: 4px solid #dc3545;
}

.status-processing {
    background: #fff3cd;
    color: #856404;
    padding: 1rem;
    border-radius: 8px;
    border-left: 4px solid #ffc107;
}

.sidebar-section {
    background: #f8f9fa;
    padding: 1rem;
    border-radius: 8px;
    margin: 1rem 0;
}

.logo-container {
    position: fixed;
    top: 10px;
    right: 10px;
    z-index: 999;
    background: rgba(255, 255, 255, 0.9);
    padding: 5px;
    border-radius: 8px;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}
</style>
""", unsafe_allow_html=True)

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

def generate_pdf_report(report_data: Dict[str, Any], filename: str = None) -> BytesIO:
    """Generate a PDF report from the analysis data with ValonyLabs logo in landscape A3 format"""
    buffer = BytesIO()
    # Use landscape A3 for better readability of detailed findings
    from reportlab.lib.pagesizes import A3, landscape
    page_size = landscape(A3)
    doc = SimpleDocTemplate(buffer, pagesize=page_size, 
                           rightMargin=40, leftMargin=30,  # Minimal margins for maximum table space
                           topMargin=80, bottomMargin=50)
    
    # Create custom styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#1f2937')
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        spaceAfter=12,
        textColor=colors.HexColor('#4b5563')
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=6
    )
    
    # Build the PDF content
    story = []
    
    # Add logo to top-left corner with tagline (we'll add it as a callback function)
    def add_logo_and_header(canvas, doc):
        """Add logo and header to each page"""
        try:
            # Download and add logo
            logo_url = "https://github.com/valonys/DigiTwin/blob/29dd50da95bec35a5abdca4bdda1967f0e5efff6/ValonyLabs_Logo.png?raw=true"
            logo_response = requests.get(logo_url, timeout=10)
            if logo_response.status_code == 200:
                logo_image = PILImage.open(BytesIO(logo_response.content))
                logo_buffer = BytesIO()
                logo_image.save(logo_buffer, format='PNG')
                logo_buffer.seek(0)
                
                # Add smaller logo to top-left (landscape A3)
                logo = Image(logo_buffer, width=60, height=60)
                logo.drawOn(canvas, 20, page_size[1] - 80)
                
                # Add only "AI Beyond Compare" tagline next to logo
                canvas.setFont("Helvetica-Bold", 11)
                canvas.setFillColor(colors.HexColor('#4b5563'))
                canvas.drawString(90, page_size[1] - 55, "AI Beyond Compare")
                canvas.setFillColor(colors.black)  # Reset color
        except Exception as e:
            # If logo fails, add text tagline only
            canvas.setFont("Helvetica-Bold", 11)
            canvas.setFillColor(colors.HexColor('#4b5563'))
            canvas.drawString(20, page_size[1] - 55, "AI Beyond Compare")
            canvas.setFillColor(colors.black)
        
        # Add page number (centered at bottom)
        canvas.setFont("Helvetica", 9)
        page_text = f"Page {doc.page}"
        text_width = canvas.stringWidth(page_text, "Helvetica", 9)
        canvas.drawString((page_size[0] - text_width) / 2, 30, page_text)
    
    # Title
    story.append(Paragraph("🧪 Corrosion Inspection Report", title_style))
    story.append(Spacer(1, 20))

    # If enhanced render_blocks present, render them directly for reliable PDF output
    if isinstance(report_data, dict) and report_data.get("render_blocks"):
        for block in report_data["render_blocks"]:
            try:
                block_type = block.get("type", "p")
                block_text = str(block.get("text", "")).strip()
                if not block_text:
                    continue
                if block_type == "h2":
                    story.append(Paragraph(block_text, heading_style))
                elif block_type == "li":
                    story.append(Paragraph(f"• {block_text}", normal_style))
                else:
                    story.append(Paragraph(block_text, normal_style))
                story.append(Spacer(1, 8))
            except Exception:
                # Skip malformed blocks instead of failing PDF generation
                continue

        # Build PDF with custom page template and return early
        doc.build(story, onFirstPage=add_logo_and_header, onLaterPages=add_logo_and_header)
        buffer.seek(0)
        return buffer

    # Report metadata
    if 'inspection_metadata' in report_data:
        metadata = report_data['inspection_metadata']
        story.append(Paragraph("Inspection Details", heading_style))
        
        meta_data = [
            ['Report ID:', metadata.get('report_id', 'N/A')],
            ['Inspection Date:', metadata.get('inspection_date', 'N/A')],
            ['Inspector:', metadata.get('inspector', 'N/A')],
            ['Asset Type:', metadata.get('asset_type', 'N/A')],
            ['Location:', metadata.get('location', 'N/A')],
            ['Generated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
        ]
        
        meta_table = Table(meta_data, colWidths=[2.5*inch, 4*inch])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8f9fa')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e5e7eb'))
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 20))
    
    # Summary
    if 'summary' in report_data:
        summary = report_data['summary']
        story.append(Paragraph("Executive Summary", heading_style))
        
        summary_data = [
            ['Total Findings:', str(summary.get('total_findings', 0))],
            ['NI (Action Required):', str(summary.get('ni_count', 0))],
            ['NC (Acceptable):', str(summary.get('nc_count', 0))],
            ['Critical Findings:', str(summary.get('critical_count', 0))],
            ['High Priority:', str(summary.get('high_count', 0))],
            ['Overall Condition:', summary.get('overall_asset_condition', 'Unknown').title()]
        ]
        
        summary_table = Table(summary_data, colWidths=[2.5*inch, 2.5*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.white),
            ('TEXTCOLOR', (1, 0), (1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e5e7eb'))
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 20))
    
    # Findings - Support both legacy and Vision+RAG formats
    if 'findings' in report_data and report_data['findings']:
        # Check if this is Vision+RAG format for text analysis summary
        first_finding = report_data['findings'][0] if report_data['findings'] else {}
        is_vision_rag_summary = 'source' in first_finding and 'description' in first_finding
        
        # Skip text analysis summary - focus on visual findings only
        
        story.append(Paragraph("Visual Inspection Findings", heading_style))
        
        # Check if this is Vision+RAG format or legacy format
        first_finding = report_data['findings'][0] if report_data['findings'] else {}
        is_vision_rag = 'source' in first_finding and 'description' in first_finding
        
        if is_vision_rag:
            # Vision+RAG format - separate image and text findings
            image_findings = [f for f in report_data['findings'] if f.get('source') == 'image_analysis']
            text_findings = [f for f in report_data['findings'] if f.get('source') == 'text_analysis']
            
            # Create table only for image findings (visual inspection findings)
            findings_data = [['ID', 'Type', 'Description']]
            
            for i, finding in enumerate(image_findings, 1):
                finding_type = finding.get('type', 'N/A').replace('_', ' ').title()
                description = finding.get('description', 'N/A')
                
                # Keep full description for better readability - no truncation
                finding_id = f'IMG-{i:03d}'
                
                findings_data.append([
                    finding_id,
                    finding_type,
                    description
                ])
            
            # Maximized description column for landscape A3 format - full content visibility
            findings_table = Table(findings_data, colWidths=[0.7*inch, 1.3*inch, 11*inch])
        else:
            # Legacy format with wider columns for landscape A3
            findings_data = [['Component', 'Location', 'Classification', 'Severity', 'Defect Type', 'Recommendation']]
            
            for finding in report_data['findings']:
                severity = finding.get('severity', 'N/A')
                # Allow longer recommendations in landscape format
                recommendation = finding.get('recommendation', 'N/A')
                if len(str(recommendation)) > 100:
                    recommendation = recommendation[:100] + '...'
                
                findings_data.append([
                    finding.get('component', 'N/A'),
                    finding.get('location', 'N/A'),
                    finding.get('classification', 'N/A'),
                    severity,
                    finding.get('defect_type', 'N/A'),
                    recommendation
                ])
            
            # Wider columns for landscape A3 format
            findings_table = Table(findings_data, colWidths=[1.5*inch, 1.5*inch, 1.2*inch, 1*inch, 1.3*inch, 3.5*inch])
        
        # Style the table
        table_style = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4b5563')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e5e7eb')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 1), (-1, -1), 15),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 15)
        ]
        
        if is_vision_rag:
            # Clean styling for Vision+RAG format - focus on content readability
            pass  # No additional styling needed with improved padding
        else:
            # Legacy severity color coding
            for i, row in enumerate(findings_data[1:], 1):
                severity = row[3].upper()
                if severity == 'CRITICAL':
                    table_style.append(('BACKGROUND', (3, i), (3, i), colors.HexColor('#ff6b6b')))
                    table_style.append(('TEXTCOLOR', (3, i), (3, i), colors.white))
                elif severity == 'HIGH':
                    table_style.append(('BACKGROUND', (3, i), (3, i), colors.HexColor('#ffa726')))
                    table_style.append(('TEXTCOLOR', (3, i), (3, i), colors.white))
                elif severity == 'MEDIUM':
                    table_style.append(('BACKGROUND', (3, i), (3, i), colors.HexColor('#ffeb3b')))
                    table_style.append(('TEXTCOLOR', (3, i), (3, i), colors.black))
                elif severity == 'LOW':
                    table_style.append(('BACKGROUND', (3, i), (3, i), colors.HexColor('#4caf50')))
                    table_style.append(('TEXTCOLOR', (3, i), (3, i), colors.white))
        
        findings_table.setStyle(TableStyle(table_style))
        story.append(findings_table)
        story.append(Spacer(1, 20))
    
    # Recommendations
    if 'summary' in report_data and 'recommendations' in report_data['summary']:
        story.append(Paragraph("Recommendations", heading_style))
        recommendations = report_data['summary']['recommendations']
        for i, rec in enumerate(recommendations, 1):
            story.append(Paragraph(f"{i}. {rec}", normal_style))
        story.append(Spacer(1, 20))
    
    # Footer with agent info
    if 'agent_metadata' in report_data:
        agent_meta = report_data['agent_metadata']
        story.append(Paragraph("Analysis Details", heading_style))
        story.append(Paragraph(f"Generated by: Corrosion Inspection Agent", normal_style))
        story.append(Paragraph(f"Model: {agent_meta.get('model_used', 'N/A')}", normal_style))
        story.append(Paragraph(f"Processing Time: {agent_meta.get('processing_time_seconds', 0):.3f} seconds", normal_style))
        story.append(Paragraph(f"Confidence Score: {agent_meta.get('confidence_score', 0):.2%}", normal_style))
    
    # Build PDF with custom page template
    doc.build(story, onFirstPage=add_logo_and_header, onLaterPages=add_logo_and_header)
    buffer.seek(0)
    return buffer

def initialize_session_state():
    """Initialize session state variables"""
    if 'uploaded_file' not in st.session_state:
        st.session_state.uploaded_file = None
    if 'upload_response' not in st.session_state:
        st.session_state.upload_response = None
    if 'analysis_results' not in st.session_state:
        st.session_state.analysis_results = None
    if 'processing_history' not in st.session_state:
        st.session_state.processing_history = []

def check_api_health() -> bool:
    """Check if the API is healthy"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False

def upload_file(file) -> Dict[str, Any]:
    """Upload file to API"""
    try:
        files = {"file": (file.name, file.getvalue(), "application/pdf")}
        response = requests.post(f"{API_BASE_URL}/upload", files=files, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Upload failed: {str(e)}")
        return None

def run_analysis(s3_key: str) -> Dict[str, Any]:
    """Run corrosion analysis with extended timeout for Vision+RAG processing"""
    try:
        payload = {"s3_key": s3_key}
        # Extended timeout for Vision+RAG analysis which processes images and text
        response = requests.post(f"{API_BASE_URL}/run", json=payload, timeout=300)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        st.error("⏰ Analysis timed out (5 minutes). The document may be too complex or contain many images. Please try again or contact support.")
        return None
    except requests.exceptions.RequestException as e:
        st.error(f"Analysis failed: {str(e)}")
        return None

def get_report(report_key: str) -> Dict[str, Any]:
    """Get detailed report"""
    try:
        response = requests.get(f"{API_BASE_URL}/reports/{report_key}", timeout=30)
        response.raise_for_status()
        report_data = response.json()
        
        # Check if report_text is base64 encoded and decode it
        if 'report_text' in report_data and isinstance(report_data['report_text'], str):
            report_text = report_data['report_text']
            # Try to detect if it's base64 encoded (starts with common base64 patterns)
            if len(report_text) > 100 and report_text.isalnum() or '+' in report_text or '/' in report_text:
                try:
                    import base64
                    decoded_bytes = base64.b64decode(report_text)
                    decoded_text = decoded_bytes.decode('utf-8')
                    # Try to parse as JSON
                    import json
                    report_data['report_text'] = decoded_text
                    st.info("🔧 Decoded base64 report data")
                except Exception as decode_error:
                    st.warning(f"Could not decode report data: {str(decode_error)}")
        
        return report_data
    except requests.exceptions.RequestException as e:
        st.error(f"Failed to get report: {str(e)}")
        return None

def display_severity_badge(severity: str):
    """Display severity badge with appropriate styling"""
    severity_lower = severity.lower()
    st.markdown(f'<div class="severity-{severity_lower}">{severity}</div>', unsafe_allow_html=True)

def display_findings_table(findings: List[Dict[str, Any]]):
    """Display findings in a professional formatted table with Vision+RAG support"""
    if not findings:
        st.info("No findings to display")
        return
    
    # Check if these are Vision+RAG findings
    has_vision_findings = any(f.get('source') == 'image_analysis' for f in findings)
    has_text_findings = any(f.get('source') == 'text_analysis' for f in findings)
    
    if has_vision_findings or has_text_findings:
        display_vision_rag_findings(findings)
    else:
        display_legacy_findings(findings)

def display_vision_rag_findings(findings: List[Dict[str, Any]]):
    """Display Vision+RAG findings with enhanced table structure"""
    
    st.subheader("🔍 **PROFESSIONAL FINDINGS ANALYSIS**")
    
    # Separate findings by source
    text_findings = [f for f in findings if f.get('source') == 'text_analysis']
    image_findings = [f for f in findings if f.get('source') == 'image_analysis']
    
    # Display text analysis findings
    if text_findings:
        st.write("### 📄 **Text Analysis Findings**")
        text_table_data = []
        
        for i, finding in enumerate(text_findings, 1):
            text_table_data.append({
                'ID': f'TXT-{i:03d}',
                'Type': finding.get('type', 'N/A').replace('_', ' ').title(),
                'Keyword': finding.get('keyword', 'N/A'),
                'Context': finding.get('context', 'N/A')[:100] + '...' if len(finding.get('context', '')) > 100 else finding.get('context', 'N/A'),
                'Method': finding.get('processing_method', 'N/A'),
                'Line': finding.get('line_number', 'N/A')
            })
        
        text_df = pd.DataFrame(text_table_data)
        
        # Style text findings
        def style_text_findings(val):
            if 'textract' in str(val).lower():
                return 'background-color: #e6f3ff; font-weight: bold'
            return ''
        
        text_styled = text_df.style.applymap(style_text_findings, subset=['Method'])
        st.dataframe(text_styled, use_container_width=True)
        
        # Export text findings
        csv_data = text_df.to_csv(index=False)
        st.download_button(
            label="📊 Download Text Findings CSV",
            data=csv_data,
            file_name=f"text_findings_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    # Display image analysis findings
    if image_findings:
        st.write("### 🖼️ **Vision Analysis Findings**")
        image_table_data = []
        
        for i, finding in enumerate(image_findings, 1):
            analysis = finding.get('analysis', {})
            image_table_data.append({
                'ID': f'IMG-{i:03d}',
                'Page': f"Page {finding.get('page', 'N/A')}",
                'Type': finding.get('type', 'N/A').replace('_', ' ').title(),
                'Description': finding.get('description', 'N/A')[:80] + '...' if len(finding.get('description', '')) > 80 else finding.get('description', 'N/A'),
                'Confidence': f"{analysis.get('confidence', 0):.0%}",
                'Model': analysis.get('model_used', 'N/A'),
                'Status': analysis.get('status', 'N/A')
            })
        
        image_df = pd.DataFrame(image_table_data)
        
        # Style image findings
        def style_confidence(val):
            if '%' in str(val):
                try:
                    confidence = float(val.replace('%', ''))
                    if confidence >= 80:
                        return 'background-color: #4caf50; color: white'
                    elif confidence >= 60:
                        return 'background-color: #ffeb3b; color: black'
                    else:
                        return 'background-color: #ff6b6b; color: white'
                except:
                    pass
            return ''
        
        image_styled = image_df.style.applymap(style_confidence, subset=['Confidence'])
        st.dataframe(image_styled, use_container_width=True)
        
        # Export image findings
        csv_data = image_df.to_csv(index=False)
        st.download_button(
            label="🖼️ Download Vision Findings CSV",
            data=csv_data,
            file_name=f"vision_findings_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Findings", len(findings))
    with col2:
        st.metric("Text Findings", len(text_findings))
    with col3:
        st.metric("Vision Findings", len(image_findings))
    with col4:
        avg_confidence = 0
        if image_findings:
            confidences = [f.get('analysis', {}).get('confidence', 0) for f in image_findings]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        st.metric("Avg Confidence", f"{avg_confidence:.0%}")

def display_legacy_findings(findings: List[Dict[str, Any]]):
    """Display legacy findings format for backward compatibility"""
    
    # Prepare data for table
    table_data = []
    for finding in findings:
        measurements = finding.get('measurements', {})
        depth = measurements.get('depth_mm', 'N/A')
        thickness = measurements.get('wall_thickness_mm', 'N/A')
        
        table_data.append({
            'Component': finding.get('component', 'Unknown'),
            'Location': finding.get('location', 'N/A'),
            'Classification': finding.get('classification', 'N/A'),
            'Defect Type': finding.get('defect_type', 'N/A'),
            'Severity': finding.get('severity', 'N/A'),
            'Depth (mm)': depth,
            'Wall Thickness (mm)': thickness,
            'Recommendation': finding.get('recommendation', 'N/A')[:50] + '...' if len(str(finding.get('recommendation', ''))) > 50 else finding.get('recommendation', 'N/A')
        })
    
    df = pd.DataFrame(table_data)
    
    # Color code the severity column
    def color_severity(val):
        color_map = {
            'CRITICAL': 'background-color: #ff6b6b; color: white',
            'HIGH': 'background-color: #ffa726; color: white', 
            'MEDIUM': 'background-color: #ffeb3b; color: black',
            'LOW': 'background-color: #4caf50; color: white'
        }
        return color_map.get(val, '')
    
    styled_df = df.style.applymap(color_severity, subset=['Severity'])
    st.dataframe(styled_df, use_container_width=True)

def main():
    """Main Streamlit application"""
    initialize_session_state()
    
    # Display logo (smaller, top-right)
    st.markdown(
        """
        <div class="logo-container">
            <img src="https://github.com/valonys/DigiTwin/blob/29dd50da95bec35a5abdca4bdda1967f0e5efff6/ValonyLabs_Logo.png?raw=true" width="70">
        </div>
        """,
        unsafe_allow_html=True
    )
    
    # Header
    st.markdown('<h1 class="main-header">🧪 Corrosion Inspection Agent</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Autonomous corrosion analysis using AWS Bedrock + AgentCore</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
        st.markdown("### 🔧 System Status")
        
        # API Health Check
        if check_api_health():
            st.success("✅ API Connected")
        else:
            st.error("❌ API Offline")
            st.stop()
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # File Upload Section in Sidebar
        st.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
        st.markdown("### 📤 Upload Inspection Report")
        
        # File upload with debugging
        st.markdown("*Debug: File uploader should appear below:*")
        
        # Debug info for file uploader
        st.markdown("*If you don't see a 'Browse files' button below, check the troubleshooting section.*")
        
        uploaded_file = st.file_uploader(
            "Choose a PDF file",
            type=['pdf'],
            help="Upload an inspection report in PDF format (max 50MB)",
            key="sidebar_uploader",
            accept_multiple_files=False
        )
        st.markdown(f"*Debug: Upload state: {uploaded_file is not None}*")
        
        # Troubleshooting for sidebar uploader
        if uploaded_file is None:
            with st.expander("🔧 Upload Not Working?"):
                st.markdown("""
                **Try these fixes:**
                1. **Refresh page** (Ctrl+F5)
                2. **Clear browser cache**
                3. **Try different browser**
                4. **Disable ad blockers**
                5. **Check file size < 50MB**
                6. **Ensure file is PDF**
                7. **Check browser console** (F12 → Console)
                8. **Try alternative uploader below** ⬇️
                """)
        
        if uploaded_file is not None:
            st.session_state.uploaded_file = uploaded_file
            
            # Display file info
            st.write(f"**File:** {uploaded_file.name}")
            st.write(f"**Size:** {uploaded_file.size / 1024:.1f} KB")
            
            # Upload button
            if st.button("🚀 Upload & Analyze", type="primary", use_container_width=True, key="sidebar_analyze"):
                with st.spinner("Uploading file..."):
                    upload_response = upload_file(uploaded_file)
                    
                if upload_response:
                    st.session_state.upload_response = upload_response
                    st.success("✅ File uploaded!")
                    
                    # Run analysis
                    with st.spinner("🧠 Running professional Vision+RAG analysis... This may take 2-5 minutes for complex documents with images."):
                        progress_bar = st.progress(0)
                        for i in range(100):
                            time.sleep(0.02)  # Faster for sidebar
                            progress_bar.progress(i + 1)
                        
                        analysis_result = run_analysis(upload_response['key'])
                    
                    if analysis_result:
                        st.session_state.analysis_results = analysis_result
                        
                        # Add to history
                        history_entry = {
                            'filename': uploaded_file.name,
                            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                            'status': analysis_result['status'],
                            'processing_time': analysis_result.get('processing_time_seconds', 0),
                            'report_key': analysis_result['report_key']
                        }
                        st.session_state.processing_history.append(history_entry)
                        
                        st.success("🎉 Analysis complete!")
                        st.balloons()
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Quick Stats
        st.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
        st.markdown("### 📊 Quick Stats")
        if st.session_state.processing_history:
            total_processed = len(st.session_state.processing_history)
            avg_processing_time = sum(h.get('processing_time', 0) for h in st.session_state.processing_history) / total_processed
            st.metric("Files Processed", total_processed)
            st.metric("Avg Processing Time", f"{avg_processing_time:.1f}s")
        else:
            st.info("No analyses yet")
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Recent History
        if st.session_state.processing_history:
            st.markdown("### 📝 Recent Analysis")
            for i, history in enumerate(st.session_state.processing_history[-3:]):
                with st.expander(f"Analysis {len(st.session_state.processing_history) - i}"):
                    st.write(f"**File:** {history['filename']}")
                    st.write(f"**Time:** {history['timestamp']}")
                    st.write(f"**Status:** {history['status']}")
                    if 'findings_count' in history:
                        st.write(f"**Findings:** {history['findings_count']}")
    
    # Main content tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📤 Upload & Analyze", "📊 Results", "🤖 AI Assistant", "📋 Reports"])
    
    with tab1:
        st.markdown("### 📋 Analysis Instructions")
        
        st.info("📤 **Upload your inspection report using the sidebar** to get started!")
        
        st.markdown("""
        ### How to Use the Corrosion Inspection Agent
        
        1. **📄 Upload PDF**: Use the file uploader in the sidebar to select your inspection report
        2. **🚀 Analyze**: Click "Upload & Analyze" to start the autonomous analysis
        3. **📊 View Results**: Switch to the "Results" tab to see detailed findings
        4. **📋 Download**: Get structured JSON reports from the "Reports" tab
        
        ### What the Agent Does
        
        - **🔍 PDF Parsing**: Extracts text and measurements from inspection documents
        - **🤖 AI Analysis**: Uses AWS Bedrock to classify findings as NI/NC
        - **⚡ Severity Scoring**: Automatically assigns CRITICAL/HIGH/MEDIUM/LOW ratings
        - **🎫 Auto-Ticketing**: Creates maintenance tickets for high-priority findings
        - **📈 Reporting**: Generates structured JSON reports with recommendations
        
        ### Supported Document Types
        
        - ✅ **Inspection Reports**: Corrosion assessment documents
        - ✅ **NDT Results**: Ultrasonic thickness measurements
        - ✅ **Visual Inspection**: Photo documentation with findings
        - ✅ **Technical Reports**: Engineering assessments
        """)
        
        # Sample data section
        if st.button("🎯 Try with Sample Data", type="secondary"):
            # Load the sample PDF from the data directory
            sample_file_path = "data/samples/inspection_example.pdf"
            if os.path.exists(sample_file_path):
                st.info("📄 Loading sample inspection report...")
                # You could implement sample file processing here
                st.success("✅ Sample data loaded! Check the Results tab.")
            else:
                st.warning("Sample data not found. Please upload your own PDF file.")
    
    with tab2:
        if st.session_state.analysis_results:
            st.markdown("### 📊 Analysis Results")
            
            result = st.session_state.analysis_results
            
            # Summary metrics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.markdown('<div class="metric-card"><h3>Status</h3><p>✅ Completed</p></div>', unsafe_allow_html=True)
            with col2:
                st.markdown(f'<div class="metric-card"><h3>Processing Time</h3><p>{result.get("processing_time_seconds", 0):.1f}s</p></div>', unsafe_allow_html=True)
            with col3:
                st.markdown(f'<div class="metric-card"><h3>Tools Used</h3><p>{result.get("tool_calls_executed", 0)}</p></div>', unsafe_allow_html=True)
            with col4:
                st.markdown(f'<div class="metric-card"><h3>Report</h3><p>📄 Generated</p></div>', unsafe_allow_html=True)
            
            # Summary text
            st.markdown("### 📝 Executive Summary")
            st.write(result.get('summary', 'No summary available'))
            
            # Get detailed report
            col1, col2 = st.columns([2, 1])
            
            with col1:
                load_report = st.button("📋 Load Detailed Report", use_container_width=True)
            
            with col2:
                generate_pdf = st.button("📄 Generate PDF", use_container_width=True)
            
            if load_report:
                with st.spinner("Loading detailed report..."):
                    detailed_report = get_report(result['report_key'])
                    
                    # Debug: Show what we received
                    with st.expander("🔧 Debug: Raw Report Data"):
                        if detailed_report:
                            st.write("**Keys in report:**", list(detailed_report.keys()))
                            if 'report_text' in detailed_report:
                                report_text = detailed_report['report_text']
                                st.write(f"**Report text type:**", type(report_text))
                                st.write(f"**Report text length:**", len(str(report_text)))
                                st.write(f"**First 200 chars:**", str(report_text)[:200])
                        else:
                            st.write("No report data received")
                    
                if detailed_report:
                    # Check if this is already a structured enhanced report (new format)
                    if 'report_header' in detailed_report and 'detailed_findings' in detailed_report:
                        # This is the new enhanced report format - use directly
                        report_data = detailed_report
                        st.markdown("### 📋 Enhanced Comprehensive Report")
                        
                        # Display executive summary
                        exec_summary = report_data.get('executive_summary', {})
                        if exec_summary:
                            st.markdown("#### 📊 Executive Summary")
                            overview = exec_summary.get('inspection_overview', {})
                            
                            col1, col2, col3, col4 = st.columns(4)
                            with col1:
                                st.metric("Images Analyzed", overview.get('total_images_analyzed', 0))
                            with col2:
                                st.metric("Corrosion Images", overview.get('images_with_corrosion_content', 0))
                            with col3:
                                st.metric("Total Findings", overview.get('total_findings', 0))
                            with col4:
                                st.metric("Critical Issues", overview.get('critical_findings', 0))
                            
                            condition = overview.get('overall_condition_assessment', 'unknown').title()
                            condition_colors = {
                                'Excellent': '🟢', 'Good': '🟢',
                                'Fair': '🟡', 'Poor': '🟠', 'Critical': '🔴'
                            }
                            emoji = condition_colors.get(condition, '⚪')
                            st.metric("Overall Condition", f"{emoji} {condition}")
                        
                        # NEW: Image-First Findings Display
                        image_gallery = report_data.get('image_analysis_section', {}).get('image_gallery', {})
                        findings_matrix = report_data.get('detailed_findings', {}).get('comprehensive_findings_matrix', [])
                        
                        if image_gallery and image_gallery.get('images'):
                            st.markdown("#### 🎯 Image-First Findings Analysis")
                            display_image_first_findings(image_gallery, findings_matrix)
                        
                        # Traditional findings matrix (for non-image findings)
                        non_image_findings = [f for f in findings_matrix if not f.get('related_images')]
                        if non_image_findings:
                            st.markdown("#### 📋 Additional Technical Findings")
                            display_enhanced_findings_table(non_image_findings)
                        
                        # Display report statistics
                        report_stats = report_data.get('report_statistics', {})
                        if report_stats:
                            st.markdown("#### 📈 Report Statistics")
                            
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Reading Time", f"{report_stats.get('estimated_reading_time_minutes', 0)} min")
                            with col2:
                                st.metric("Completeness Score", f"{report_stats.get('report_completeness_score', 0):.1f}")
                            with col3:
                                st.metric("Total Sections", report_stats.get('total_sections', 0))
                    
                    # Check if this is a legacy report with report_text field
                    elif 'report_text' in detailed_report:
                        try:
                            # Try to parse the report text as JSON
                            report_data = json.loads(detailed_report['report_text'])
                            
                            # Handle legacy report format
                            if 'findings' in report_data:
                                st.markdown("### 🔍 Detailed Findings")
                                display_findings_table(report_data['findings'])
                            
                            # Summary statistics
                            if 'summary' in report_data:
                                summary = report_data['summary']
                                st.markdown("### 📊 Summary Statistics")
                                
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.metric("Total Findings", summary.get('total_findings', 0))
                                with col2:
                                    st.metric("NI (Action Required)", summary.get('ni_count', 0))
                                with col3:
                                    st.metric("NC (Acceptable)", summary.get('nc_count', 0))
                                
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.metric("Critical Findings", summary.get('critical_count', 0))
                                with col2:
                                    st.metric("High Priority", summary.get('high_count', 0))
                                
                                # Overall condition
                                condition = summary.get('overall_asset_condition', 'unknown').title()
                                condition_colors = {
                                    'Excellent': '🟢', 'Good': '🟢',
                                    'Fair': '🟡', 'Poor': '🟠', 'Critical': '🔴'
                                }
                                emoji = condition_colors.get(condition, '⚪')
                                st.metric("Overall Condition", f"{emoji} {condition}")
                            else:
                                # Fallback: display report content in a more readable format
                                st.markdown("### 📄 Report Content")
                                
                                # Try to display key sections in a readable way
                                if 'findings' in report_data and report_data['findings']:
                                    st.markdown("#### 🔍 Key Findings:")
                                    for i, finding in enumerate(report_data['findings'][:5], 1):
                                        st.markdown(f"**{i}.** {finding.get('description', 'No description available')}")
                                        if finding.get('severity'):
                                            st.markdown(f"   - *Severity: {finding['severity']}*")
                                
                                if 'summary' in report_data:
                                    summary = report_data['summary']
                                    st.markdown("#### 📊 Summary:")
                                    st.markdown(f"- **Total Findings:** {summary.get('total_findings', 'Unknown')}")
                                    st.markdown(f"- **Overall Condition:** {summary.get('overall_asset_condition', 'Unknown')}")
                                
                                # If all else fails, show structured JSON
                                with st.expander("📋 Raw Technical Data", expanded=False):
                                    st.json(report_data)
                                
                        except json.JSONDecodeError:
                            # If not JSON, display as text
                            st.markdown("### 📄 Report Content")
                            st.text_area("Report Content", detailed_report['report_text'], height=300)
                    
                    else:
                        # Fallback: display the enhanced report structure in a readable way
                        st.markdown("### 📄 Report Overview")
                        
                        # Show basic report info
                        if 'report_header' in detailed_report:
                            header = detailed_report['report_header']
                            st.markdown(f"**Report ID:** {header.get('report_id', 'Unknown')}")
                            st.markdown(f"**Generated:** {header.get('generation_timestamp', 'Unknown')}")
                        
                        # Show key metrics if available
                        if 'report_statistics' in detailed_report:
                            stats = detailed_report['report_statistics']
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Total Sections", stats.get('total_sections', 0))
                            with col2:
                                st.metric("Images Processed", stats.get('images_processed', 0))
                            with col3:
                                st.metric("Reading Time", f"{stats.get('estimated_reading_time_minutes', 0)} min")
                        
                        # Raw data for debugging
                        with st.expander("🔧 Technical Details", expanded=False):
                            st.json(detailed_report)
            
            if generate_pdf:
                with st.spinner("Generating PDF report..."):
                    detailed_report = get_report(result['report_key'])
                    if detailed_report:
                        try:
                            pdf_buffer = generate_pdf_report(
                                detailed_report, 
                                f"corrosion_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                            )
                            st.download_button(
                                label="💾 Download PDF Report",
                                data=pdf_buffer.getvalue(),
                                file_name=f"corrosion_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                                mime="application/pdf",
                                use_container_width=True
                            )
                            st.success("✅ PDF report generated! Click the download button above.")
                        except Exception as e:
                            st.error(f"Failed to generate PDF: {str(e)}")
                    else:
                        st.error("Failed to retrieve report data")
        else:
            st.info("🔍 Upload and analyze a document to see results here")
    
    with tab3:
        st.markdown("### 🤖 Intelligent Chatbot")
        
        # Chatbot interface
        st.markdown("#### 💬 Ask the AI Assistant")
        st.write("Get expert insights, ask technical questions, or discuss report findings with our intelligent corrosion engineering assistant.")
        
        # Chat input
        user_message = st.text_area("Your question:", placeholder="Ask about corrosion mechanisms, inspection findings, or get technical recommendations...", height=100)
        
        col1, col2 = st.columns(2)
        with col1:
            chat_type = st.selectbox("Context:", ["General Knowledge", "Report Analysis"], key="chat_context")
        with col2:
            if st.session_state.analysis_results:
                report_key = st.session_state.analysis_results.get('report_key', '')
                st.write(f"**Report:** {report_key.split('/')[-1] if report_key else 'No report selected'}")
        
        if st.button("💬 Ask Assistant", use_container_width=True):
            if user_message.strip():
                with st.spinner("🤖 AI Assistant is thinking..."):
                    try:
                        # Prepare chat request
                        chat_data = {
                            "message": user_message,
                            "context_type": "report_summary" if chat_type == "Report Analysis" and st.session_state.analysis_results else "general"
                        }
                        
                        # Add report key if analyzing a report
                        if chat_type == "Report Analysis" and st.session_state.analysis_results:
                            chat_data["report_key"] = st.session_state.analysis_results.get('report_key', '')
                        
                        # Call chatbot API
                        response = requests.post(f"{API_BASE_URL}/chat", json=chat_data, timeout=30)
                        
                        if response.status_code == 200:
                            chat_response = response.json()
                            
                            # Display response
                            st.markdown("#### 🤖 AI Assistant Response:")
                            st.markdown(f"**Response:** {chat_response.get('response', 'No response received')}")
                            
                            # Display insights if available
                            insights = chat_response.get('insights', {})
                            if insights:
                                st.markdown("#### 💡 Key Insights:")
                                for key, value in insights.items():
                                    if value:
                                        st.write(f"• **{key.replace('_', ' ').title()}:** {value}")
                            
                            # Display context info
                            context_info = f"Context: {chat_response.get('context_type', 'general').title()}"
                            if chat_response.get('conversation_length'):
                                context_info += f" | Conversation Length: {chat_response.get('conversation_length')} messages"
                            st.caption(context_info)
                            
                        else:
                            st.error(f"Chat request failed: {response.text}")
                            
                    except requests.exceptions.RequestException as e:
                        st.error(f"Failed to connect to chatbot: {str(e)}")
                    except Exception as e:
                        st.error(f"Unexpected error: {str(e)}")
            else:
                st.warning("Please enter a question or message.")
        
        # Quick action buttons
        st.markdown("#### 🚀 Quick Actions")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📊 Summarize Report", disabled=not st.session_state.analysis_results):
                if st.session_state.analysis_results:
                    with st.spinner("Generating intelligent summary..."):
                        try:
                            summary_data = {"report_key": st.session_state.analysis_results.get('report_key', '')}
                            response = requests.post(f"{API_BASE_URL}/summarize", json=summary_data, timeout=30)
                            
                            if response.status_code == 200:
                                summary_response = response.json()
                                st.markdown("#### 📋 Intelligent Report Summary:")
                                
                                # Extract the actual natural language summary
                                summary_text = summary_response.get('summary', {})
                                if isinstance(summary_text, dict):
                                    # If summary is a dict, get the 'response' field
                                    actual_summary = summary_text.get('response', 'No summary available')
                                else:
                                    # If summary is already a string, use it directly
                                    actual_summary = summary_text or 'No summary available'
                                
                                st.markdown(actual_summary)
                                
                                # Display executive insights in a more readable format
                                executive_insights = summary_response.get('executive_insights', {})
                                if executive_insights:
                                    st.markdown("#### 🎯 Executive Insights:")
                                    
                                    # Create columns for better layout
                                    col1, col2, col3 = st.columns(3)
                                    
                                    with col1:
                                        st.metric("Total Findings", executive_insights.get('total_findings', 0))
                                        st.metric("Critical Issues", executive_insights.get('critical_count', 0))
                                    
                                    with col2:
                                        st.metric("High Priority", executive_insights.get('high_priority_count', 0))
                                        risk_level = executive_insights.get('overall_risk_level', 'UNKNOWN')
                                        risk_colors = {'LOW': '🟢', 'MEDIUM': '🟡', 'HIGH': '🟠', 'CRITICAL': '🔴'}
                                        risk_emoji = risk_colors.get(risk_level, '⚪')
                                        st.metric("Risk Level", f"{risk_emoji} {risk_level}")
                                    
                                    with col3:
                                        repair_complexity = executive_insights.get('estimated_repair_complexity', 'UNKNOWN')
                                        st.metric("Repair Complexity", repair_complexity)
                                        immediate_action = "Yes" if executive_insights.get('immediate_actions_required', False) else "No"
                                        action_emoji = "⚠️" if executive_insights.get('immediate_actions_required', False) else "✅"
                                        st.metric("Immediate Action", f"{action_emoji} {immediate_action}")
                                    
                                    # Display business impact
                                    business_impact = summary_response.get('business_impact', {})
                                    if business_impact:
                                        st.markdown("#### 💼 Business Impact:")
                                        
                                        col1, col2, col3 = st.columns(3)
                                        with col1:
                                            op_risk = business_impact.get('operational_risk', 'UNKNOWN')
                                            op_emoji = risk_colors.get(op_risk, '⚪')
                                            st.metric("Operational Risk", f"{op_emoji} {op_risk}")
                                        
                                        with col2:
                                            safety = business_impact.get('safety_implications', False)
                                            safety_text = "Yes" if safety else "No"
                                            safety_emoji = "⚠️" if safety else "✅"
                                            st.metric("Safety Implications", f"{safety_emoji} {safety_text}")
                                        
                                        with col3:
                                            downtime = business_impact.get('estimated_downtime_risk', 'UNKNOWN')
                                            downtime_emoji = risk_colors.get(downtime, '⚪')
                                            st.metric("Downtime Risk", f"{downtime_emoji} {downtime}")
                            else:
                                st.error(f"Summary request failed: {response.text}")
                        except Exception as e:
                            st.error(f"Failed to generate summary: {str(e)}")
        
        with col2:
            if st.button("🔄 Clear Chat History"):
                try:
                    response = requests.delete(f"{API_BASE_URL}/chat/clear", timeout=10)
                    if response.status_code == 200:
                        st.success("Chat history cleared!")
                    else:
                        st.error("Failed to clear chat history")
                except Exception as e:
                    st.error(f"Error: {str(e)}")
        
        with col3:
            if st.button("💡 Get Conversation Summary"):
                try:
                    response = requests.get(f"{API_BASE_URL}/chat/conversation-summary", timeout=10)
                    if response.status_code == 200:
                        conv_summary = response.json()
                        st.markdown("#### 💬 Conversation Summary:")
                        st.write(f"**Messages:** {conv_summary.get('message_count', 0)}")
                        st.write(f"**Topics:** {', '.join(conv_summary.get('topics', []))}")
                    else:
                        st.error("Failed to get conversation summary")
                except Exception as e:
                    st.error(f"Error: {str(e)}")

    with tab4:
        st.markdown("### 📋 Report Management")
        
        if st.button("🔄 Refresh Reports"):
            # This would call the API to list reports
            st.info("Report listing feature - integrate with /reports endpoint")
        
        # Download current report
        if st.session_state.analysis_results:
            report_key = st.session_state.analysis_results['report_key']
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("📥 Download JSON Report", use_container_width=True):
                    detailed_report = get_report(report_key)
                    if detailed_report:
                        st.download_button(
                            label="💾 Download JSON",
                            data=json.dumps(detailed_report, indent=2),
                            file_name=f"corrosion_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                            mime="application/json",
                            use_container_width=True
                        )
            
            with col2:
                if st.button("📄 Download PDF Report", use_container_width=True):
                    with st.spinner("Generating PDF report..."):
                        detailed_report = get_report(report_key)
                        if detailed_report:
                            try:
                                pdf_buffer = generate_pdf_report(
                                    detailed_report, 
                                    f"corrosion_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
                                )
                                st.download_button(
                                    label="💾 Download PDF",
                                    data=pdf_buffer.getvalue(),
                                    file_name=f"corrosion_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                                    mime="application/pdf",
                                    use_container_width=True
                                )
                                st.success("✅ PDF report generated successfully!")
                            except Exception as e:
                                st.error(f"Failed to generate PDF: {str(e)}")
                        else:
                            st.error("Failed to retrieve report data")
        
        # Export functionality
        st.markdown("### 📤 Export Options")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📊 Export to Excel", disabled=True):
                st.info("Excel export - coming soon!")
        with col2:
            if st.button("📧 Email Report", disabled=True):
                st.info("Email integration - coming soon!")

def display_enhanced_findings_table(findings_matrix: List[Dict[str, Any]]):
    """Display enhanced findings matrix in a comprehensive table format"""
    if not findings_matrix:
        st.info("No findings to display")
        return
    
    # Create DataFrame for enhanced findings
    df_data = []
    for finding in findings_matrix:
        df_data.append({
            'ID': finding.get('finding_id', 'N/A'),
            'Source': finding.get('source', 'N/A'),
            'Component': finding.get('component', 'N/A'),
            'Location': finding.get('location', 'N/A'),
            'Severity': finding.get('severity', 'N/A'),
            'Classification': finding.get('classification', 'N/A'),
            'Damage Mechanism': finding.get('damage_mechanism', 'N/A'),
            'Confidence': f"{finding.get('confidence_score', 0):.2f}" if finding.get('confidence_score') else 'N/A'
        })
    
    df = pd.DataFrame(df_data)
    
    # Apply styling based on severity
    def color_severity(val):
        if val == 'CRITICAL':
            return 'background-color: #ff4444; color: white'
        elif val == 'HIGH':
            return 'background-color: #ff8800; color: white'
        elif val == 'MEDIUM':
            return 'background-color: #ffdd00; color: black'
        elif val == 'LOW':
            return 'background-color: #44ff44; color: black'
        return ''
    
    styled_df = df.style.applymap(color_severity, subset=['Severity'])
    st.dataframe(styled_df, use_container_width=True)
    
    # Display detailed findings in expandable sections
    for i, finding in enumerate(findings_matrix):
        with st.expander(f"📋 {finding.get('finding_id', f'Finding {i+1}')} - {finding.get('component', 'Unknown Component')}"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Basic Information:**")
                st.write(f"• **Source:** {finding.get('source', 'N/A')}")
                st.write(f"• **Component:** {finding.get('component', 'N/A')}")
                st.write(f"• **Location:** {finding.get('location', 'N/A')}")
                st.write(f"• **Severity:** {finding.get('severity', 'N/A')}")
                st.write(f"• **Classification:** {finding.get('classification', 'N/A')}")
            
            with col2:
                st.write("**Technical Details:**")
                st.write(f"• **Damage Mechanism:** {finding.get('damage_mechanism', 'N/A')}")
                st.write(f"• **Confidence Score:** {finding.get('confidence_score', 0):.2f}" if finding.get('confidence_score') else "N/A")
                
                # Display measurements if available
                measurements = finding.get('measurements', {}) or finding.get('enhanced_measurements', {})
                if measurements:
                    st.write("**Measurements:**")
                    for key, value in measurements.items():
                        if value is not None:
                            st.write(f"• **{key.replace('_', ' ').title()}:** {value}")
            
            # Display rationale if available
            rationale = finding.get('rationale', '')
            if rationale and len(rationale) > 10:
                st.write("**Analysis Rationale:**")
                st.write(rationale[:500] + "..." if len(rationale) > 500 else rationale)
            
            # Display related images if available
            related_images = finding.get('related_images', [])
            if related_images:
                st.write(f"**Related Images:** {', '.join(related_images)}")

def display_image_first_findings(image_gallery: Dict[str, Any], findings_matrix: List[Dict[str, Any]]):
    """Display image-first findings with per-image cards, severity sorting, and highlights"""
    images = image_gallery.get('images', [])
    if not images:
        st.info("No images available for analysis")
        return
    
    # Severity order for sorting
    severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
    
    # Extract severity assessment for each image
    def get_image_severity(img_data):
        # Check if there's a matching finding with severity
        image_id = img_data.get('image_id', '')
        for finding in findings_matrix:
            if finding.get('related_images') and image_id in finding.get('related_images', []):
                return finding.get('severity', 'MEDIUM').upper()
        
        # Extract from vision analysis
        vision_analysis = img_data.get('vision_analysis', {})
        analysis_text = vision_analysis.get('analysis', '').lower()
        if any(word in analysis_text for word in ['critical', 'severe', 'immediate']):
            return 'CRITICAL'
        elif any(word in analysis_text for word in ['high', 'significant']):
            return 'HIGH'
        elif any(word in analysis_text for word in ['low', 'minor']):
            return 'LOW'
        return 'MEDIUM'
    
    # Group images by page and sort by severity
    images_by_page = {}
    for img in images:
        page_num = img.get('page_number', 1)
        if page_num not in images_by_page:
            images_by_page[page_num] = []
        images_by_page[page_num].append(img)
    
    # Sort images within each page by severity
    for page_num in images_by_page:
        images_by_page[page_num].sort(key=lambda img: (
            severity_order.get(get_image_severity(img), 4),
            img.get('image_id', '')
        ))
    
    # Show highlights section first (top 3 high-severity findings)
    all_images_with_severity = [(img, get_image_severity(img)) for img in images]
    high_severity_images = [
        (img, sev) for img, sev in all_images_with_severity 
        if sev in ['CRITICAL', 'HIGH']
    ]
    high_severity_images.sort(key=lambda x: severity_order.get(x[1], 4))
    
    if high_severity_images:
        st.markdown("##### 🚨 Critical Findings Highlights")
        for img, severity in high_severity_images[:3]:  # Top 3
            display_image_finding_card(img, severity, findings_matrix, is_highlight=True)
        st.markdown("---")
    
    # Display findings by page
    for page_num in sorted(images_by_page.keys()):
        page_images = images_by_page[page_num]
        if page_images:
            st.markdown(f"##### 📄 Page {page_num} Findings ({len(page_images)} images)")
            
            for img in page_images:
                severity = get_image_severity(img)
                display_image_finding_card(img, severity, findings_matrix, is_highlight=False)

def display_image_finding_card(img_data: Dict[str, Any], severity: str, findings_matrix: List[Dict[str, Any]], is_highlight: bool = False):
    """Display individual image finding card with two-column layout"""
    image_id = img_data.get('image_id', 'Unknown')
    page_num = img_data.get('page_number', 1)
    
    # Find matching finding from bedrock analysis
    matching_finding = None
    for finding in findings_matrix:
        if finding.get('related_images') and image_id in finding.get('related_images', []):
            matching_finding = finding
            break
    
    # Severity styling
    severity_colors = {
        'CRITICAL': '🔴',
        'HIGH': '🟠', 
        'MEDIUM': '🟡',
        'LOW': '🟢'
    }
    severity_emoji = severity_colors.get(severity, '⚪')
    
    # Create anchor for jump-to functionality
    anchor_id = f"img_{image_id.replace('_', '-').lower()}"
    
    # Container with severity-based styling
    container_key = f"container_{image_id}_{is_highlight}"
    with st.container():
        if is_highlight:
            st.markdown(f'<div id="{anchor_id}" style="border-left: 4px solid red; padding-left: 10px; margin: 10px 0;">', unsafe_allow_html=True)
        
        # Header with image ID and severity
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(f"**{severity_emoji} Image {image_id}** (Page {page_num})")
        with col2:
            st.markdown(f"**{severity}**")
        
        # Two-column layout: image | details
        img_col, details_col = st.columns([1, 2])
        
        with img_col:
            # Display image if available
            if img_data.get('display_ready') and img_data.get('base64_data'):
                try:
                    import base64
                    from PIL import Image
                    import io
                    
                    img_bytes = base64.b64decode(img_data['base64_data'])
                    img = Image.open(io.BytesIO(img_bytes))
                    st.image(img, caption=f"{image_id}", use_container_width=True)
                except Exception as e:
                    st.write(f"📷 {img_data.get('size_note', 'Image not available')}")
            else:
                st.write(f"📷 {img_data.get('size_note', 'Image not available for display')}")
            
            # Image metadata
            dims = img_data.get('dimensions', {})
            if dims:
                st.caption(f"Size: {dims.get('width', 'N/A')} × {dims.get('height', 'N/A')}")
        
        with details_col:
            # Corrosion type
            vision_analysis = img_data.get('vision_analysis', {})
            analysis_text = vision_analysis.get('analysis', '')
            
            corrosion_type = 'General corrosion'  # default
            if 'pitting' in analysis_text.lower():
                corrosion_type = 'Pitting corrosion'
            elif 'uniform' in analysis_text.lower():
                corrosion_type = 'Uniform corrosion'
            elif 'crevice' in analysis_text.lower():
                corrosion_type = 'Crevice corrosion'
            
            st.write(f"**Corrosion Type:** {corrosion_type}")
            
            # Confidence score
            confidence = vision_analysis.get('confidence', 0)
            st.write(f"**Analysis Confidence:** {confidence}%" if confidence else "**Analysis Confidence:** N/A")
            
            # Location (from finding or image data)
            location = matching_finding.get('location') if matching_finding else img_data.get('location')
            if location:
                st.write(f"**Location:** {location}")
            
            # Key observations as bullets
            st.write("**Key Observations:**")
            sentences = [s.strip() for s in analysis_text.split('.') if s.strip()]
            for obs in sentences[:3]:  # Top 3 observations
                st.write(f"• {obs}")
            
            # Severity-based callout for critical/high findings
            if severity in ['CRITICAL', 'HIGH']:
                if matching_finding and matching_finding.get('recommendation'):
                    st.warning(f"⚠️ {severity} FINDING: {matching_finding['recommendation']}")
                else:
                    st.warning(f"⚠️ {severity} FINDING: Immediate attention required")
        
        # Related images expander
        related_images = []
        for other_img in img_data.get('related_images', []):
            if other_img != image_id:
                related_images.append(other_img)
        
        if related_images:
            with st.expander(f"🔗 Related Images ({len(related_images)})"):
                for related_id in related_images:
                    st.write(f"• [{related_id}](#{related_id.replace('_', '-').lower()})")
        
        if is_highlight:
            st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown("---")

def display_image_gallery(image_gallery: Dict[str, Any]):
    """Legacy image gallery display - kept for compatibility"""
    st.info("🔄 This view has been replaced by the new Image-First Findings Analysis above.")
    
    total_images = image_gallery.get('total_images', 0)
    corrosion_images = len(image_gallery.get('corrosion_images', []))
    st.write(f"**Summary:** {total_images} total images, {corrosion_images} with corrosion content detected")

if __name__ == "__main__":
    main()
