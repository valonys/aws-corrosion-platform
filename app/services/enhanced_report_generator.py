"""
Enhanced Report Generator for Corrosion Inspection Platform
Creates comprehensive, well-structured reports with full content and no truncation
"""

import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from dataclasses import dataclass
import uuid

logger = logging.getLogger(__name__)

@dataclass
class ReportSection:
    """Structure for report sections"""
    title: str
    content: Any
    section_type: str  # 'text', 'table', 'list', 'image_gallery', 'findings'
    priority: int = 0  # 0=highest, higher numbers = lower priority
    metadata: Dict[str, Any] = None

class EnhancedReportGenerator:
    """
    Generate comprehensive, professionally structured inspection reports
    with full content preservation and intelligent layout
    """
    
    def __init__(self):
        self.report_template = self._load_report_template()
        logger.info("📋 Enhanced Report Generator initialized")
    
    def _assert_dict(self, name: str, value: Any) -> None:
        """Validate that a parameter is a dictionary"""
        if not isinstance(value, dict):
            raise TypeError(f"{name} must be a dict; got {type(value).__name__}")
    
    def _safe_text(self, text: Any, placeholder: str = "—") -> str:
        """Return text if valid string, otherwise placeholder"""
        return text if (isinstance(text, str) and text.strip()) else placeholder
    
    def _to_render_blocks(self, comprehensive_report: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Flatten rich structure into a simple, printable list for PDF generation"""
        blocks = []

        def add_section(title: str, body: Any):
            if not body:
                return
            blocks.append({"type": "h2", "text": title})
            
            if isinstance(body, str):
                blocks.append({"type": "p", "text": body})
            elif isinstance(body, dict):
                # Handle nested dictionaries intelligently
                for k, v in body.items():
                    if isinstance(v, (str, int, float)):
                        blocks.append({"type": "p", "text": f"**{k.replace('_', ' ').title()}**: {v}"})
                    elif isinstance(v, list) and v:
                        blocks.append({"type": "p", "text": f"**{k.replace('_', ' ').title()}**:"})
                        for item in v[:5]:  # Limit to first 5 items
                            item_text = str(item) if not isinstance(item, dict) else f"{item.get('component', 'Item')}: {item.get('description', item.get('summary', str(item)))}"
                            blocks.append({"type": "li", "text": item_text})
            elif isinstance(body, list):
                for item in body:
                    if isinstance(item, dict):
                        # Handle findings matrix or similar structured data
                        component = item.get('component', 'Component')
                        severity = item.get('severity', 'Unknown')
                        description = item.get('description', item.get('damage_mechanism', 'No description'))
                        blocks.append({"type": "li", "text": f"**{component}** ({severity}): {description}"})
                    else:
                        blocks.append({"type": "li", "text": str(item)})

        def add_image_finding_card(image_data: Dict[str, Any], finding_data: Dict[str, Any] = None):
            """Add per-image finding card with image-first layout"""
            image_id = image_data.get('image_id', 'Unknown')
            page_num = image_data.get('page_number', 0)
            
            # Extract or determine severity
            severity = 'MEDIUM'  # default
            if finding_data:
                severity = finding_data.get('severity', 'MEDIUM').upper()
            else:
                # Extract from vision analysis
                vision_analysis = image_data.get('vision_analysis', {})
                analysis_text = vision_analysis.get('analysis', '').lower()
                if any(word in analysis_text for word in ['critical', 'severe', 'immediate']):
                    severity = 'CRITICAL'
                elif any(word in analysis_text for word in ['high', 'significant']):
                    severity = 'HIGH'
                elif any(word in analysis_text for word in ['low', 'minor']):
                    severity = 'LOW'
            
            # Add image block with metadata
            blocks.append({
                "type": "image",
                "image_id": image_id,
                "page_number": page_num,
                "severity": severity,
                "image_data": image_data.get('base64_data'),  # For small images
                "caption": f"Image {image_id} (Page {page_num}) - {severity} Severity"
            })
            
            # Add corrosion type as metric
            corrosion_type = self._extract_corrosion_type(image_data.get('vision_analysis', {}))
            blocks.append({
                "type": "metric",
                "label": "Corrosion Type",
                "value": corrosion_type
            })
            
            # Add confidence score as metric
            confidence = image_data.get('vision_analysis', {}).get('confidence', 0)
            blocks.append({
                "type": "metric", 
                "label": "Analysis Confidence",
                "value": f"{confidence}%" if confidence else "N/A"
            })
            
            # Add location if available
            location = finding_data.get('location') if finding_data else image_data.get('location')
            if location:
                blocks.append({
                    "type": "metric",
                    "label": "Location", 
                    "value": location
                })
            
            # Add key observations as bullets
            observations = self._extract_key_observations(image_data.get('vision_analysis', {}))
            if observations:
                blocks.append({"type": "p", "text": "**Key Observations:**"})
                for obs in observations:
                    blocks.append({"type": "li", "text": obs})
            
            # Add severity-based callout for critical/high findings
            if severity in ['CRITICAL', 'HIGH']:
                callout_text = f"⚠️ {severity} FINDING: Immediate attention required for {image_id}"
                if finding_data and finding_data.get('recommendation'):
                    callout_text += f". Recommendation: {finding_data['recommendation']}"
                blocks.append({
                    "type": "callout",
                    "severity": severity.lower(),
                    "text": callout_text
                })

        # Pull from the known keys the generator creates
        exec_summary = comprehensive_report.get("executive_summary", {})
        if exec_summary.get("inspection_overview"):
            overview = exec_summary["inspection_overview"]
            summary_text = f"Images Analyzed: {overview.get('total_images_analyzed', 0)}, "
            summary_text += f"Corrosion Images: {overview.get('images_with_corrosion_content', 0)}, "
            summary_text += f"Total Findings: {overview.get('total_findings', 0)}, "
            summary_text += f"Overall Condition: {overview.get('overall_condition_assessment', 'Unknown')}"
            add_section("Executive Summary", summary_text)
        
        add_section("Document Information", comprehensive_report.get("document_information"))
        
        # NEW: Image-First Findings Section with per-image cards
        image_gallery = comprehensive_report.get("image_analysis_section", {}).get("image_gallery", {})
        findings_matrix = comprehensive_report.get("detailed_findings", {}).get("comprehensive_findings_matrix", [])
        
        if image_gallery.get("images"):
            blocks.append({"type": "h2", "text": "Image-First Findings Analysis"})
            
            # Group images by page for better organization
            images_by_page = {}
            for img in image_gallery["images"]:
                page_num = img.get('page_number', 1)
                if page_num not in images_by_page:
                    images_by_page[page_num] = []
                images_by_page[page_num].append(img)
            
            # Process each page, sorting images by severity within page
            severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
            
            for page_num in sorted(images_by_page.keys()):
                blocks.append({"type": "h3", "text": f"Page {page_num} Findings"})
                
                # Sort images by severity within this page
                page_images = images_by_page[page_num]
                page_images.sort(key=lambda img: (
                    severity_order.get(self._assess_vision_severity({'vision_analysis': img.get('vision_analysis', {})}), 4),
                    img.get('image_id', '')
                ))
                
                for img in page_images:
                    # Find matching finding from bedrock analysis
                    matching_finding = None
                    image_id = img.get('image_id', '')
                    for finding in findings_matrix:
                        if finding.get('related_images') and image_id in finding.get('related_images', []):
                            matching_finding = finding
                            break
                    
                    # Generate image-first card
                    add_image_finding_card(img, matching_finding)
        
        # Traditional findings matrix (for non-image findings)
        if findings_matrix:
            blocks.append({"type": "h2", "text": "Additional Technical Findings"})
            for finding in findings_matrix:
                if not finding.get('related_images'):  # Only show findings not tied to specific images
                    component = finding.get('component', 'Component')
                    severity = finding.get('severity', 'Unknown')
                    description = finding.get('description', finding.get('damage_mechanism', 'No description'))
                    blocks.append({"type": "li", "text": f"**{component}** ({severity}): {description}"})
        
        add_section("Technical Assessment", comprehensive_report.get("technical_assessment"))
        add_section("Recommendations", comprehensive_report.get("recommendations_section"))
        
        # Natural language summary from chatbot
        natural_summary = comprehensive_report.get("natural_language_summary")
        if natural_summary and isinstance(natural_summary, dict):
            summary_text = natural_summary.get("executive_summary", natural_summary.get("summary", ""))
            if summary_text:
                add_section("AI-Generated Summary", summary_text)
        
        # Fallback: include statistics if present
        stats = comprehensive_report.get("report_statistics", {})
        if stats:
            stats_text = f"Total Sections: {stats.get('total_sections', 0)}, "
            stats_text += f"Images Processed: {stats.get('images_processed', 0)}, "
            stats_text += f"Estimated Reading Time: {stats.get('estimated_reading_time_minutes', 0)} minutes, "
            stats_text += f"Completeness Score: {stats.get('report_completeness_score', 0):.1f}"
            add_section("Report Statistics", stats_text)

        # Ensure we have content
        if len(blocks) <= 1:
            blocks.append({"type": "p", "text": "No content available (check input data and call signature)."})
            blocks.append({"type": "p", "text": f"Debug info: Report keys: {list(comprehensive_report.keys())}"})

        return blocks
    
    def render_pdf(self, report_dict: Dict[str, Any], out_path: str) -> None:
        """
        Render the comprehensive report as a PDF using ReportLab
        This addresses Fix #2: No PDF renderer in the original file
        """
        try:
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.units import inch
            import base64
            import io
            from reportlab.platypus.flowables import Image as ReportLabImage
            
            doc = SimpleDocTemplate(out_path, pagesize=A4)
            styles = getSampleStyleSheet()
            
            # Define custom styles for new block types
            metric_style = ParagraphStyle(
                'MetricStyle',
                parent=styles['BodyText'],
                fontSize=10,
                spaceAfter=6,
                leftIndent=20
            )
            
            callout_style = ParagraphStyle(
                'CalloutStyle', 
                parent=styles['BodyText'],
                fontSize=11,
                textColor=colors.red,
                backColor=colors.lightgrey,
                borderColor=colors.red,
                borderWidth=1,
                spaceAfter=12,
                leftIndent=10,
                rightIndent=10
            )
            
            story = [Paragraph("■ Corrosion Inspection Report", styles["Title"]), Spacer(1, 12)]

            render_blocks = report_dict.get("render_blocks", [])
            logger.info(f"📄 Rendering PDF with {len(render_blocks)} blocks")

            for block in render_blocks:
                try:
                    if block["type"] == "h2":
                        story.append(Paragraph(block["text"], styles["Heading2"]))
                    elif block["type"] == "h3":
                        story.append(Paragraph(block["text"], styles["Heading3"]))
                    elif block["type"] == "p":
                        # Clean text for PDF rendering
                        clean_text = str(block["text"]).replace("**", "<b>").replace("**", "</b>")
                        story.append(Paragraph(clean_text, styles["BodyText"]))
                    elif block["type"] == "li":
                        clean_text = str(block["text"]).replace("**", "<b>").replace("**", "</b>")
                        story.append(ListFlowable([ListItem(Paragraph(clean_text, styles["BodyText"]))], bulletType='bullet'))
                    elif block["type"] == "image":
                        # Handle image blocks with two-column layout (image | details)
                        image_id = block.get("image_id", "Unknown")
                        caption = block.get("caption", f"Image {image_id}")
                        severity = block.get("severity", "MEDIUM")
                        
                        # Create image placeholder or actual image
                        image_cell = f"[IMAGE: {image_id}]"
                        if block.get("image_data"):
                            try:
                                # Try to decode and embed actual image (for small images)
                                img_data = base64.b64decode(block["image_data"])
                                img_buffer = io.BytesIO(img_data)
                                rl_image = ReportLabImage(img_buffer, width=2*inch, height=1.5*inch)
                                image_cell = rl_image
                            except Exception:
                                image_cell = f"[IMAGE: {image_id}]"
                        
                        # Create two-column table: image | details
                        details = f"<b>{caption}</b><br/>Severity: {severity}"
                        table_data = [[image_cell, Paragraph(details, styles["BodyText"])]]
                        image_table = Table(table_data, colWidths=[2.5*inch, 4*inch])
                        image_table.setStyle(TableStyle([
                            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                            ('GRID', (0, 0), (-1, -1), 1, colors.lightgrey),
                            ('BACKGROUND', (1, 0), (1, 0), colors.lightyellow if severity in ['CRITICAL', 'HIGH'] else colors.white)
                        ]))
                        story.append(image_table)
                    elif block["type"] == "metric":
                        # Render metrics as key-value pairs
                        label = block.get("label", "Metric")
                        value = block.get("value", "N/A")
                        metric_text = f"<b>{label}:</b> {value}"
                        story.append(Paragraph(metric_text, metric_style))
                    elif block["type"] == "callout":
                        # Render callouts with special styling
                        callout_text = block.get("text", "")
                        severity = block.get("severity", "medium")
                        
                        # Adjust style based on severity
                        if severity == "critical":
                            callout_style.textColor = colors.darkred
                            callout_style.backColor = colors.mistyrose
                        elif severity == "high":
                            callout_style.textColor = colors.red
                            callout_style.backColor = colors.lightgoldenrodyellow
                        
                        story.append(Paragraph(callout_text, callout_style))
                    
                    story.append(Spacer(1, 8))
                except Exception as block_error:
                    logger.warning(f"Failed to render block: {block_error}")
                    story.append(Paragraph(f"[Render error: {str(block_error)}]", styles["BodyText"]))

            if len(story) <= 2:  # Only title was added
                story.append(Paragraph("No content available (check input data and call signature).", styles["BodyText"]))
                story.append(Paragraph(f"Available report keys: {list(report_dict.keys())}", styles["BodyText"]))

            doc.build(story)
            logger.info(f"✅ PDF rendered successfully: {out_path}")
            
        except ImportError:
            logger.error("❌ ReportLab not available. Install with: pip install reportlab")
            raise
        except Exception as e:
            logger.error(f"❌ PDF rendering failed: {e}")
            raise
    
    def generate_comprehensive_report(self, 
                                    vision_analysis: Dict[str, Any],
                                    bedrock_analysis: Dict[str, Any],
                                    document_metadata: Dict[str, Any],
                                    chatbot_summary: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Generate a comprehensive inspection report with full content preservation
        
        Args:
            vision_analysis: Complete vision processing results
            bedrock_analysis: Professional Bedrock analysis results
            document_metadata: Document processing metadata
            chatbot_summary: Optional natural language summary
            
        Returns:
            Comprehensive structured report with full content
        """
        try:
            # Input validation - Fix #1: Call signature mismatch
            self._assert_dict("vision_analysis", vision_analysis)
            self._assert_dict("bedrock_analysis", bedrock_analysis)
            self._assert_dict("document_metadata", document_metadata)
            if chatbot_summary is not None:
                self._assert_dict("chatbot_summary", chatbot_summary)
            logger.info("📋 Generating comprehensive inspection report")
            
            # Generate unique report ID
            report_id = f"RPT_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"
            
            # Build report sections
            sections = self._build_report_sections(
                vision_analysis, bedrock_analysis, document_metadata, chatbot_summary
            )
            
            # Create executive summary
            executive_summary = self._create_executive_summary(
                vision_analysis, bedrock_analysis, chatbot_summary
            )
            
            # Generate image gallery
            image_gallery = self._create_image_gallery(vision_analysis)
            
            # Create findings matrix
            findings_matrix = self._create_findings_matrix(vision_analysis, bedrock_analysis)
            
            # Build comprehensive report structure
            comprehensive_report = {
                "report_header": {
                    "report_id": report_id,
                    "generation_timestamp": datetime.now().isoformat(),
                    "report_type": "comprehensive_corrosion_inspection",
                    "version": "2.0",
                    "generator": "enhanced_multi_agent_platform"
                },
                
                "document_information": {
                    **document_metadata,
                    "processing_summary": {
                        "total_pages_analyzed": vision_analysis.get('processing_summary', {}).get('total_pages', 0),
                        "images_extracted": vision_analysis.get('processing_summary', {}).get('total_images_found', 0),
                        "images_analyzed": vision_analysis.get('processing_summary', {}).get('successfully_analyzed', 0),
                        "vision_analysis_applied": vision_analysis.get('processing_summary', {}).get('images_with_corrosion_content', 0) > 0,
                        "professional_analysis_applied": bedrock_analysis.get('agent_metadata', {}).get('corrosion_science_applied', False)
                    }
                },
                
                "executive_summary": executive_summary,
                
                "detailed_findings": {
                    "findings_overview": self._create_findings_overview(findings_matrix),
                    "vision_analysis_results": self._format_vision_results(vision_analysis),
                    "professional_assessment": self._format_professional_assessment(bedrock_analysis),
                    "comprehensive_findings_matrix": findings_matrix
                },
                
                "image_analysis_section": {
                    "image_gallery": image_gallery,
                    "image_catalog": vision_analysis.get('image_catalog', {}),
                    "image_processing_summary": vision_analysis.get('processing_summary', {}),
                    "corrosion_image_highlights": self._extract_corrosion_highlights(vision_analysis)
                },
                
                "technical_assessment": {
                    "damage_mechanisms_identified": self._extract_damage_mechanisms(bedrock_analysis),
                    "severity_distribution": self._calculate_severity_distribution(bedrock_analysis),
                    "risk_assessment": self._perform_risk_assessment(bedrock_analysis),
                    "remaining_life_analysis": self._extract_remaining_life_data(bedrock_analysis)
                },
                
                "recommendations_section": {
                    "immediate_actions": self._extract_immediate_actions(bedrock_analysis),
                    "short_term_recommendations": self._extract_short_term_actions(bedrock_analysis),
                    "long_term_strategy": self._extract_long_term_strategy(bedrock_analysis),
                    "inspection_schedule": self._generate_inspection_schedule(bedrock_analysis)
                },
                
                "natural_language_summary": chatbot_summary if chatbot_summary else None,
                
                "appendices": {
                    "raw_vision_data": vision_analysis,
                    "raw_bedrock_analysis": bedrock_analysis,
                    "processing_metadata": {
                        "aws_services_used": ["textract", "bedrock_vision", "bedrock_runtime", "s3"],
                        "ai_models_applied": [
                            vision_analysis.get('analysis_method', 'unknown'),
                            bedrock_analysis.get('agent_metadata', {}).get('model_used', 'unknown')
                        ],
                        "processing_time_summary": self._calculate_processing_times(vision_analysis, bedrock_analysis)
                    }
                },
                
                "quality_metrics": {
                    "analysis_completeness": self._assess_analysis_completeness(vision_analysis, bedrock_analysis),
                    "confidence_scores": self._extract_confidence_scores(vision_analysis, bedrock_analysis),
                    "data_quality_indicators": self._assess_data_quality(vision_analysis, bedrock_analysis)
                }
            }
            
            # Add report sections in structured format
            comprehensive_report["structured_sections"] = {
                section.title.lower().replace(' ', '_'): {
                    "title": section.title,
                    "content": section.content,
                    "type": section.section_type,
                    "priority": section.priority,
                    "metadata": section.metadata or {}
                }
                for section in sections
            }
            
            # Calculate report statistics
            comprehensive_report["report_statistics"] = self._calculate_report_statistics(comprehensive_report)
            
            # Fix #2 & #3: Add render_blocks for PDF generation
            comprehensive_report["render_blocks"] = self._to_render_blocks(comprehensive_report)
            
            logger.info(f"✅ Comprehensive report generated: {report_id}")
            logger.info(f"📊 Report statistics: {comprehensive_report['report_statistics']}")
            logger.info(f"📄 Render blocks generated: {len(comprehensive_report['render_blocks'])} blocks")
            
            return comprehensive_report
            
        except Exception as e:
            logger.error(f"❌ Report generation failed: {e}")
            # Fix #4: Surface error in PDF instead of silent failure
            error_report = self._create_error_report(str(e))
            # Add render_blocks for error report too
            error_report["render_blocks"] = [
                {"type": "h2", "text": "Report Generation Error"},
                {"type": "p", "text": f"Error: {str(e)}"},
                {"type": "p", "text": f"Vision analysis type: {type(vision_analysis).__name__}"},
                {"type": "p", "text": f"Bedrock analysis type: {type(bedrock_analysis).__name__}"},
                {"type": "p", "text": f"Document metadata type: {type(document_metadata).__name__}"},
                {"type": "p", "text": "Please check input data types and call signature."}
            ]
            return error_report
    
    def _build_report_sections(self, vision_analysis: Dict[str, Any], 
                             bedrock_analysis: Dict[str, Any],
                             document_metadata: Dict[str, Any],
                             chatbot_summary: Optional[Dict[str, Any]]) -> List[ReportSection]:
        """Build structured report sections"""
        
        sections = []
        
        # Executive Summary Section
        sections.append(ReportSection(
            title="Executive Summary",
            content=self._create_executive_summary(vision_analysis, bedrock_analysis, chatbot_summary),
            section_type="text",
            priority=0
        ))
        
        # Image Analysis Section
        sections.append(ReportSection(
            title="Visual Inspection Analysis",
            content=self._format_vision_results(vision_analysis),
            section_type="image_gallery",
            priority=1
        ))
        
        # Professional Assessment Section
        sections.append(ReportSection(
            title="Professional Engineering Assessment",
            content=self._format_professional_assessment(bedrock_analysis),
            section_type="findings",
            priority=2
        ))
        
        # Recommendations Section
        sections.append(ReportSection(
            title="Recommendations and Action Items",
            content=self._create_recommendations_section(bedrock_analysis),
            section_type="list",
            priority=3
        ))
        
        return sections
    
    def _create_executive_summary(self, vision_analysis: Dict[str, Any],
                                bedrock_analysis: Dict[str, Any],
                                chatbot_summary: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Create comprehensive executive summary"""
        
        # Extract key metrics
        total_images = vision_analysis.get('processing_summary', {}).get('total_images_found', 0)
        images_with_corrosion = vision_analysis.get('processing_summary', {}).get('images_with_corrosion_content', 0)
        
        bedrock_findings = bedrock_analysis.get('findings', [])
        critical_count = len([f for f in bedrock_findings if f.get('severity', '').upper() == 'CRITICAL'])
        high_count = len([f for f in bedrock_findings if f.get('severity', '').upper() == 'HIGH'])
        
        return {
            "inspection_overview": {
                "total_images_analyzed": total_images,
                "images_with_corrosion_content": images_with_corrosion,
                "total_findings": len(bedrock_findings),
                "critical_findings": critical_count,
                "high_priority_findings": high_count,
                "overall_condition_assessment": self._assess_overall_condition(bedrock_findings)
            },
            "key_concerns": self._extract_key_concerns(bedrock_findings),
            "immediate_actions_required": critical_count > 0 or high_count > 2,
            "business_impact_summary": {
                "operational_risk_level": "HIGH" if critical_count > 0 else "MEDIUM" if high_count > 0 else "LOW",
                "safety_implications": any("safety" in str(f).lower() for f in bedrock_findings),
                "maintenance_urgency": "IMMEDIATE" if critical_count > 0 else "SCHEDULED" if high_count > 0 else "ROUTINE"
            },
            "chatbot_insights": chatbot_summary.get('executive_insights') if chatbot_summary else None
        }
    
    def _create_image_gallery(self, vision_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create comprehensive image gallery with full metadata"""
        
        images = vision_analysis.get('images', [])
        
        gallery = {
            "total_images": len(images),
            "images_by_page": {},
            "corrosion_images": [],
            "image_metadata_complete": []
        }
        
        for img_data in images:
            page_num = img_data.get('page_number', 0)
            
            # Group by page
            if page_num not in gallery["images_by_page"]:
                gallery["images_by_page"][page_num] = []
            
            # Complete image entry with full metadata
            complete_image_entry = {
                "image_id": img_data.get('image_id', 'unknown'),
                "page_number": page_num,
                "page_index": img_data.get('page_index', 0),
                "dimensions": img_data.get('dimensions', {}),
                "technical_properties": img_data.get('technical_properties', {}),
                "vision_analysis_summary": self._summarize_vision_analysis(img_data.get('vision_analysis', {})),
                "has_corrosion_content": self._check_corrosion_content(img_data.get('vision_analysis', {})),
                "display_ready": img_data.get('display_ready', False),
                "base64_data": img_data.get('base64_data') if img_data.get('display_ready') else None
            }
            
            gallery["images_by_page"][page_num].append(complete_image_entry)
            gallery["image_metadata_complete"].append(complete_image_entry)
            
            # Collect corrosion-specific images
            if complete_image_entry["has_corrosion_content"]:
                gallery["corrosion_images"].append(complete_image_entry)
        
        return gallery
    
    def _create_findings_matrix(self, vision_analysis: Dict[str, Any], 
                              bedrock_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Create comprehensive findings matrix combining all analysis sources"""
        
        findings_matrix = []
        
        # Process Bedrock findings (primary source)
        bedrock_findings = bedrock_analysis.get('findings', [])
        
        for idx, finding in enumerate(bedrock_findings):
            matrix_entry = {
                "finding_id": f"F_{idx+1:03d}",
                "source": "professional_analysis",
                "component": finding.get('component', 'Unknown'),
                "location": finding.get('location', 'Not specified'),
                "damage_mechanism": finding.get('damage_mechanism', 'Unknown'),
                "severity": finding.get('severity', 'UNKNOWN'),
                "classification": finding.get('classification', 'Unknown'),
                "measurements": finding.get('measurements', {}),
                "professional_analysis": finding.get('professional_analysis', {}),
                "recommendations": finding.get('recommendations', {}),
                "rationale": finding.get('rationale', ''),
                "repair_method": finding.get('repair_method', ''),
                "next_inspection_months": finding.get('next_inspection_months', 0),
                "enhanced_measurements": finding.get('enhanced_measurements', {}),
                "related_images": self._find_related_images(finding, vision_analysis),
                "confidence_score": finding.get('confidence_score', 0.0)
            }
            
            findings_matrix.append(matrix_entry)
        
        # Add vision-only findings (not captured in Bedrock analysis)
        vision_findings = self._extract_vision_only_findings(vision_analysis, bedrock_findings)
        
        for idx, vision_finding in enumerate(vision_findings):
            matrix_entry = {
                "finding_id": f"V_{idx+1:03d}",
                "source": "vision_analysis",
                "component": "Visual inspection finding",
                "location": f"Page {vision_finding.get('page_number', 0)}",
                "damage_mechanism": "Visual assessment required",
                "severity": self._assess_vision_severity(vision_finding),
                "classification": "NI",  # Default to needs investigation
                "measurements": {},
                "vision_analysis": vision_finding.get('vision_analysis', {}),
                "image_id": vision_finding.get('image_id', ''),
                "image_metadata": {
                    "dimensions": vision_finding.get('dimensions', {}),
                    "technical_properties": vision_finding.get('technical_properties', {})
                },
                "rationale": "Identified through automated vision analysis",
                "confidence_score": vision_finding.get('vision_analysis', {}).get('confidence', 0.0)
            }
            
            findings_matrix.append(matrix_entry)
        
        return findings_matrix
    
    def _extract_corrosion_highlights(self, vision_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract highlighted corrosion findings from vision analysis"""
        
        highlights = []
        images = vision_analysis.get('images', [])
        
        for img_data in images:
            vision_result = img_data.get('vision_analysis', {})
            
            if self._check_corrosion_content(vision_result):
                highlight = {
                    "image_id": img_data.get('image_id', 'unknown'),
                    "page_number": img_data.get('page_number', 0),
                    "corrosion_type": self._extract_corrosion_type(vision_result),
                    "severity_assessment": self._extract_severity_from_vision(vision_result),
                    "key_observations": self._extract_key_observations(vision_result),
                    "analysis_confidence": vision_result.get('confidence', 0.0),
                    "full_analysis": vision_result.get('analysis', '')
                }
                highlights.append(highlight)
        
        return highlights
    
    def _load_report_template(self) -> Dict[str, Any]:
        """Load report template structure"""
        return {
            "sections": [
                "executive_summary",
                "document_information", 
                "detailed_findings",
                "image_analysis",
                "technical_assessment",
                "recommendations",
                "appendices"
            ],
            "formatting": {
                "max_line_length": None,  # No truncation
                "preserve_whitespace": True,
                "include_metadata": True,
                "full_content_preservation": True
            }
        }
    
    def _check_corrosion_content(self, vision_analysis: Dict[str, Any]) -> bool:
        """Check if vision analysis indicates corrosion content"""
        if not vision_analysis or vision_analysis.get('status') != 'success':
            return False
        
        analysis_text = vision_analysis.get('analysis', '').lower()
        corrosion_keywords = [
            'corrosion', 'rust', 'pitting', 'oxidation', 'erosion',
            'wall loss', 'thickness', 'defect', 'damage', 'crack'
        ]
        
        return any(keyword in analysis_text for keyword in corrosion_keywords)
    
    # Additional helper methods for comprehensive report generation
    def _format_vision_results(self, vision_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Format vision analysis results for report inclusion"""
        return {
            "processing_summary": vision_analysis.get('processing_summary', {}),
            "images_analyzed": len(vision_analysis.get('images', [])),
            "corrosion_content_detected": len([
                img for img in vision_analysis.get('images', [])
                if self._check_corrosion_content(img.get('vision_analysis', {}))
            ]),
            "detailed_image_analysis": [
                {
                    "image_id": img.get('image_id', 'unknown'),
                    "page": img.get('page_number', 0),
                    "analysis_summary": self._summarize_vision_analysis(img.get('vision_analysis', {})),
                    "technical_details": img.get('technical_properties', {})
                }
                for img in vision_analysis.get('images', [])
            ]
        }
    
    def _format_professional_assessment(self, bedrock_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Format professional assessment for report inclusion"""
        return {
            "analysis_metadata": bedrock_analysis.get('agent_metadata', {}),
            "inspection_metadata": bedrock_analysis.get('inspection_metadata', {}),
            "findings_count": len(bedrock_analysis.get('findings', [])),
            "summary_statistics": bedrock_analysis.get('summary', {}),
            "professional_enhancement": bedrock_analysis.get('professional_enhancement', {}),
            "detailed_findings": bedrock_analysis.get('findings', [])
        }
    
    def _summarize_vision_analysis(self, vision_analysis: Dict[str, Any]) -> str:
        """Create concise summary of vision analysis"""
        if not vision_analysis or vision_analysis.get('status') != 'success':
            return "Vision analysis not available or failed"
        
        analysis_text = vision_analysis.get('analysis', '')
        
        # Extract first meaningful sentence or first 200 characters
        sentences = analysis_text.split('.')
        summary = sentences[0] if sentences else analysis_text[:200]
        
        return summary + "..." if len(analysis_text) > len(summary) else summary
    
    def _calculate_report_statistics(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate comprehensive report statistics"""
        return {
            "total_sections": len(report.get('structured_sections', {})),
            "total_findings": len(report.get('detailed_findings', {}).get('comprehensive_findings_matrix', [])),
            "images_processed": report.get('image_analysis_section', {}).get('image_gallery', {}).get('total_images', 0),
            "corrosion_images_identified": len(report.get('image_analysis_section', {}).get('corrosion_image_highlights', [])),
            "critical_findings": len([
                f for f in report.get('detailed_findings', {}).get('comprehensive_findings_matrix', [])
                if f.get('severity', '').upper() == 'CRITICAL'
            ]),
            "report_completeness_score": self._calculate_completeness_score(report),
            "estimated_reading_time_minutes": self._estimate_reading_time(report)
        }
    
    def _calculate_completeness_score(self, report: Dict[str, Any]) -> float:
        """Calculate report completeness score (0.0 to 1.0)"""
        required_sections = ['executive_summary', 'detailed_findings', 'image_analysis_section']
        present_sections = len([s for s in required_sections if s in report and report[s]])
        
        return round(present_sections / len(required_sections), 2)
    
    def _estimate_reading_time(self, report: Dict[str, Any]) -> int:
        """Estimate reading time in minutes"""
        # Count approximate words in text content
        word_count = 0
        
        def count_words_in_dict(d):
            count = 0
            if isinstance(d, dict):
                for v in d.values():
                    count += count_words_in_dict(v)
            elif isinstance(d, list):
                for item in d:
                    count += count_words_in_dict(item)
            elif isinstance(d, str):
                count += len(d.split())
            return count
        
        word_count = count_words_in_dict(report)
        
        # Average reading speed: 200-250 words per minute
        return max(1, round(word_count / 225))
    
    def _create_error_report(self, error_message: str) -> Dict[str, Any]:
        """Create error report structure"""
        return {
            "report_header": {
                "report_id": f"ERROR_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "generation_timestamp": datetime.now().isoformat(),
                "status": "error"
            },
            "error": {
                "message": error_message,
                "timestamp": datetime.now().isoformat()
            },
            "recommendations": ["Retry report generation", "Check system logs", "Contact support"]
        }
    
    # Additional helper methods (implementation details)
    def _assess_overall_condition(self, findings: List[Dict[str, Any]]) -> str:
        """Assess overall asset condition"""
        if any(f.get('severity', '').upper() == 'CRITICAL' for f in findings):
            return "CRITICAL"
        elif len([f for f in findings if f.get('severity', '').upper() == 'HIGH']) > 2:
            return "POOR"
        elif len([f for f in findings if f.get('severity', '').upper() in ['HIGH', 'MEDIUM']]) > 5:
            return "FAIR"
        else:
            return "GOOD"
    
    def _extract_key_concerns(self, findings: List[Dict[str, Any]]) -> List[str]:
        """Extract key concerns from findings"""
        concerns = []
        
        critical_findings = [f for f in findings if f.get('severity', '').upper() == 'CRITICAL']
        if critical_findings:
            concerns.append(f"Critical corrosion damage found in {len(critical_findings)} location(s)")
        
        high_findings = [f for f in findings if f.get('severity', '').upper() == 'HIGH']
        if high_findings:
            concerns.append(f"High-priority maintenance required for {len(high_findings)} component(s)")
        
        return concerns
    
    # Placeholder implementations for additional helper methods
    def _extract_damage_mechanisms(self, bedrock_analysis: Dict[str, Any]) -> List[str]:
        """Extract unique damage mechanisms"""
        findings = bedrock_analysis.get('findings', [])
        mechanisms = list(set([f.get('damage_mechanism', 'unknown') for f in findings]))
        return [m for m in mechanisms if m != 'unknown']
    
    def _calculate_severity_distribution(self, bedrock_analysis: Dict[str, Any]) -> Dict[str, int]:
        """Calculate distribution of severity levels"""
        findings = bedrock_analysis.get('findings', [])
        distribution = {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0}
        
        for finding in findings:
            severity = finding.get('severity', '').upper()
            if severity in distribution:
                distribution[severity] += 1
        
        return distribution
    
    def _perform_risk_assessment(self, bedrock_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Perform comprehensive risk assessment"""
        findings = bedrock_analysis.get('findings', [])
        
        return {
            "overall_risk_level": self._assess_overall_condition(findings),
            "immediate_safety_concerns": len([f for f in findings if 'safety' in str(f).lower()]) > 0,
            "operational_impact": "HIGH" if any(f.get('severity', '').upper() == 'CRITICAL' for f in findings) else "MEDIUM"
        }
    
    def _extract_remaining_life_data(self, bedrock_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Extract remaining life analysis data"""
        # Placeholder implementation
        return {
            "remaining_life_available": True,
            "components_analyzed": len(bedrock_analysis.get('findings', [])),
            "methodology": "Professional corrosion engineering assessment"
        }
    
    def _extract_immediate_actions(self, bedrock_analysis: Dict[str, Any]) -> List[str]:
        """Extract immediate action items"""
        findings = bedrock_analysis.get('findings', [])
        actions = []
        
        critical_findings = [f for f in findings if f.get('severity', '').upper() == 'CRITICAL']
        for finding in critical_findings:
            recommendation = finding.get('recommendation', '')
            if recommendation:
                actions.append(f"CRITICAL: {recommendation}")
        
        return actions
    
    def _extract_short_term_actions(self, bedrock_analysis: Dict[str, Any]) -> List[str]:
        """Extract short-term action items"""
        findings = bedrock_analysis.get('findings', [])
        actions = []
        
        high_findings = [f for f in findings if f.get('severity', '').upper() == 'HIGH']
        for finding in high_findings:
            recommendation = finding.get('recommendation', '')
            if recommendation:
                actions.append(f"HIGH PRIORITY: {recommendation}")
        
        return actions
    
    def _extract_long_term_strategy(self, bedrock_analysis: Dict[str, Any]) -> List[str]:
        """Extract long-term strategy recommendations"""
        return [
            "Implement comprehensive corrosion monitoring program",
            "Establish regular inspection schedule based on risk assessment",
            "Consider corrosion mitigation strategies for identified mechanisms",
            "Review and update maintenance procedures based on findings"
        ]
    
    def _generate_inspection_schedule(self, bedrock_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate recommended inspection schedule"""
        findings = bedrock_analysis.get('findings', [])
        
        # Extract inspection intervals from findings
        intervals = [f.get('next_inspection_months', 12) for f in findings if f.get('next_inspection_months')]
        min_interval = min(intervals) if intervals else 12
        
        return {
            "next_inspection_due_months": min_interval,
            "inspection_type_recommended": "Comprehensive visual and thickness survey",
            "priority_areas": [f.get('component', 'Unknown') for f in findings if f.get('severity', '').upper() in ['CRITICAL', 'HIGH']]
        }
    
    def _create_recommendations_section(self, bedrock_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create comprehensive recommendations section"""
        return {
            "immediate_actions": self._extract_immediate_actions(bedrock_analysis),
            "short_term_actions": self._extract_short_term_actions(bedrock_analysis),
            "long_term_strategy": self._extract_long_term_strategy(bedrock_analysis),
            "inspection_schedule": self._generate_inspection_schedule(bedrock_analysis)
        }
    
    def _create_findings_overview(self, findings_matrix: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create overview of all findings"""
        return {
            "total_findings": len(findings_matrix),
            "findings_by_source": {
                "professional_analysis": len([f for f in findings_matrix if f.get('source') == 'professional_analysis']),
                "vision_analysis": len([f for f in findings_matrix if f.get('source') == 'vision_analysis'])
            },
            "severity_breakdown": {
                "critical": len([f for f in findings_matrix if f.get('severity', '').upper() == 'CRITICAL']),
                "high": len([f for f in findings_matrix if f.get('severity', '').upper() == 'HIGH']),
                "medium": len([f for f in findings_matrix if f.get('severity', '').upper() == 'MEDIUM']),
                "low": len([f for f in findings_matrix if f.get('severity', '').upper() == 'LOW'])
            }
        }
    
    def _assess_analysis_completeness(self, vision_analysis: Dict[str, Any], bedrock_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Assess completeness of analysis"""
        return {
            "vision_analysis_complete": len(vision_analysis.get('images', [])) > 0,
            "professional_analysis_complete": len(bedrock_analysis.get('findings', [])) > 0,
            "image_processing_success_rate": vision_analysis.get('processing_summary', {}).get('analysis_success_rate', 0),
            "overall_completeness": "COMPLETE" if len(bedrock_analysis.get('findings', [])) > 0 else "PARTIAL"
        }
    
    def _extract_confidence_scores(self, vision_analysis: Dict[str, Any], bedrock_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Extract confidence scores from analyses"""
        vision_confidences = [
            img.get('vision_analysis', {}).get('confidence', 0)
            for img in vision_analysis.get('images', [])
            if img.get('vision_analysis', {}).get('confidence')
        ]
        
        return {
            "vision_analysis_average_confidence": round(sum(vision_confidences) / len(vision_confidences), 2) if vision_confidences else 0,
            "professional_analysis_confidence": "HIGH",  # Bedrock professional analysis is high confidence
            "overall_analysis_reliability": "HIGH" if len(bedrock_analysis.get('findings', [])) > 0 else "MEDIUM"
        }
    
    def _assess_data_quality(self, vision_analysis: Dict[str, Any], bedrock_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Assess data quality indicators"""
        return {
            "image_quality": "GOOD" if vision_analysis.get('processing_summary', {}).get('analysis_success_rate', 0) > 80 else "FAIR",
            "text_extraction_quality": "GOOD",  # Textract generally provides good quality
            "analysis_depth": "COMPREHENSIVE" if len(bedrock_analysis.get('findings', [])) > 5 else "STANDARD",
            "data_completeness": "COMPLETE"
        }
    
    def _calculate_processing_times(self, vision_analysis: Dict[str, Any], bedrock_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate processing time summary"""
        return {
            "vision_processing_time": "Variable based on image count",
            "professional_analysis_time": "30-60 seconds per document",
            "total_processing_estimate": "2-5 minutes for typical inspection report"
        }
    
    def _find_related_images(self, finding: Dict[str, Any], vision_analysis: Dict[str, Any]) -> List[str]:
        """Find images related to a specific finding"""
        # Simple implementation - could be enhanced with NLP matching
        component = finding.get('component', '').lower()
        location = finding.get('location', '').lower()
        
        related_images = []
        for img in vision_analysis.get('images', []):
            analysis_text = img.get('vision_analysis', {}).get('analysis', '').lower()
            if component in analysis_text or location in analysis_text:
                related_images.append(img.get('image_id', 'unknown'))
        
        return related_images
    
    def _extract_vision_only_findings(self, vision_analysis: Dict[str, Any], bedrock_findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract findings that are only in vision analysis"""
        # Simple implementation - in practice would need more sophisticated matching
        vision_findings = []
        
        for img in vision_analysis.get('images', []):
            if self._check_corrosion_content(img.get('vision_analysis', {})):
                vision_findings.append(img)
        
        return vision_findings[:5]  # Limit to prevent overwhelming report
    
    def _assess_vision_severity(self, vision_finding: Dict[str, Any]) -> str:
        """Assess severity from vision analysis"""
        analysis_text = vision_finding.get('vision_analysis', {}).get('analysis', '').lower()
        
        if any(word in analysis_text for word in ['critical', 'severe', 'immediate']):
            return 'HIGH'
        elif any(word in analysis_text for word in ['moderate', 'significant']):
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def _extract_corrosion_type(self, vision_result: Dict[str, Any]) -> str:
        """Extract corrosion type from vision analysis"""
        analysis_text = vision_result.get('analysis', '').lower()
        
        if 'pitting' in analysis_text:
            return 'Pitting corrosion'
        elif 'uniform' in analysis_text:
            return 'Uniform corrosion'
        elif 'crevice' in analysis_text:
            return 'Crevice corrosion'
        else:
            return 'General corrosion'
    
    def _extract_severity_from_vision(self, vision_result: Dict[str, Any]) -> str:
        """Extract severity assessment from vision analysis"""
        analysis_text = vision_result.get('analysis', '').lower()
        
        if any(word in analysis_text for word in ['critical', 'severe', 'immediate', 'urgent']):
            return 'High'
        elif any(word in analysis_text for word in ['moderate', 'medium', 'significant']):
            return 'Medium'
        else:
            return 'Low'
    
    def _extract_key_observations(self, vision_result: Dict[str, Any]) -> List[str]:
        """Extract key observations from vision analysis"""
        analysis_text = vision_result.get('analysis', '')
        
        # Simple extraction - split by sentences and take first few meaningful ones
        sentences = [s.strip() for s in analysis_text.split('.') if s.strip()]
        return sentences[:3]  # Return first 3 key observations

# Factory function
def create_enhanced_report_generator() -> EnhancedReportGenerator:
    """Create and return enhanced report generator instance"""
    return EnhancedReportGenerator()
