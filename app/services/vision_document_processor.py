"""
Vision-Enabled Document Processor
Handles PDF documents with images using AWS Textract and Bedrock Vision
"""

import json
import base64
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import boto3
from botocore.exceptions import ClientError
import io
import fitz  # PyMuPDF for PDF processing
from PIL import Image

from app.config.aws_config import get_s3_client, get_textract_client, get_bedrock_runtime_client, aws_config

logger = logging.getLogger(__name__)

class VisionDocumentProcessor:
    """Process documents with text and image analysis capabilities"""
    
    def __init__(self):
        self.s3_client = get_s3_client()
        self.textract_client = get_textract_client()
        self.bedrock_runtime = get_bedrock_runtime_client()
        
        # Vision model for image analysis (from config)
        self.vision_model_id = aws_config.bedrock_vision_model
        
        logger.info("🔍 Vision Document Processor initialized")
    
    def process_document(self, bucket: str, s3_key: str) -> Dict[str, Any]:
        """
        Process a document with both text extraction and image analysis
        
        Args:
            bucket: S3 bucket name
            s3_key: S3 key of the document
            
        Returns:
            Comprehensive document analysis results
        """
        try:
            logger.info(f"📄 Processing document: s3://{bucket}/{s3_key}")
            
            # Download document from S3
            document_content = self._download_document(bucket, s3_key)
            
            # Extract text using Textract
            text_content = self._extract_text_with_textract(bucket, s3_key)
            
            # Extract and analyze images
            image_analysis = self._extract_and_analyze_images(document_content)
            
            # Combine results
            analysis_result = {
                "document_metadata": {
                    "s3_bucket": bucket,
                    "s3_key": s3_key,
                    "processed_at": datetime.now().isoformat(),
                    "processor": "vision_document_processor"
                },
                "text_content": text_content,
                "image_analysis": image_analysis,
                "processing_summary": {
                    "text_pages": len(text_content.get("pages", [])),
                    "images_found": len(image_analysis.get("images", [])),
                    "total_text_length": len(text_content.get("full_text", "")),
                    "vision_analysis_applied": len(image_analysis.get("images", [])) > 0
                }
            }
            
            logger.info(f"✅ Document processing completed: {analysis_result['processing_summary']}")
            return analysis_result
            
        except Exception as e:
            logger.error(f"❌ Document processing failed: {e}")
            return {
                "error": str(e),
                "document_metadata": {
                    "s3_bucket": bucket,
                    "s3_key": s3_key,
                    "processed_at": datetime.now().isoformat(),
                    "status": "failed"
                }
            }
    
    def _clean_extracted_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        if not text:
            return ""
        
        # Remove excessive whitespace while preserving structure
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            cleaned_line = ' '.join(line.split())  # Remove extra spaces
            if cleaned_line.strip():  # Only keep non-empty lines
                cleaned_lines.append(cleaned_line)
        
        return '\n'.join(cleaned_lines)
    
    def _download_document(self, bucket: str, s3_key: str) -> bytes:
        """Download document content from S3"""
        try:
            response = self.s3_client.get_object(Bucket=bucket, Key=s3_key)
            return response['Body'].read()
        except ClientError as e:
            logger.error(f"Failed to download document: {e}")
            raise
    
    def _extract_text_with_textract(self, bucket: str, s3_key: str) -> Dict[str, Any]:
        """Extract text from document using AWS Textract"""
        try:
            logger.info("🔍 Extracting text with Textract...")
            
            # Start document text detection
            response = self.textract_client.detect_document_text(
                Document={
                    'S3Object': {
                        'Bucket': bucket,
                        'Name': s3_key
                    }
                }
            )
            
            # Process Textract results
            text_blocks = response.get('Blocks', [])
            
            # Extract text by page and type
            pages = []
            full_text = []
            tables = []
            
            current_page_text = []
            
            for block in text_blocks:
                if block['BlockType'] == 'PAGE':
                    if current_page_text:
                        pages.append(' '.join(current_page_text))
                        current_page_text = []
                
                elif block['BlockType'] == 'LINE':
                    text = block.get('Text', '').strip()
                    if text:
                        current_page_text.append(text)
                        full_text.append(text)
                
                elif block['BlockType'] == 'TABLE':
                    # Extract table information
                    tables.append({
                        'confidence': block.get('Confidence', 0),
                        'geometry': block.get('Geometry', {}),
                        'id': block.get('Id', '')
                    })
            
            # Add last page
            if current_page_text:
                pages.append(' '.join(current_page_text))
            
            return {
                'full_text': ' '.join(full_text),
                'pages': pages,
                'tables': tables,
                'extraction_method': 'aws_textract',
                'confidence': response.get('DocumentMetadata', {}).get('Pages', 0)
            }
            
        except ClientError as e:
            logger.warning(f"Textract failed, falling back to basic extraction: {e}")
            return self._fallback_text_extraction(bucket, s3_key)
    
    def _fallback_text_extraction(self, bucket: str, s3_key: str) -> Dict[str, Any]:
        """Fallback text extraction using PyMuPDF"""
        try:
            # Download and process with PyMuPDF
            document_content = self._download_document(bucket, s3_key)
            
            pdf_document = fitz.open(stream=document_content, filetype="pdf")
            
            pages = []
            full_text = []
            
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                # Use "text" mode for better formatting and structure
                page_text = page.get_text("text")
                
                # Clean up the text
                cleaned_text = self._clean_extracted_text(page_text)
                pages.append(cleaned_text)
                full_text.append(cleaned_text)
            
            pdf_document.close()
            
            full_text_combined = ' '.join(full_text)
            logger.info(f"✅ PyMuPDF extraction complete: {len(full_text_combined)} characters, {len(pages)} pages")
            logger.info(f"📄 First 200 characters: {full_text_combined[:200]}...")
            
            return {
                'full_text': full_text_combined,
                'pages': pages,
                'tables': [],
                'extraction_method': 'pymupdf_fallback',
                'confidence': 0.8
            }
            
        except Exception as e:
            logger.error(f"Fallback text extraction failed: {e}")
            return {
                'full_text': f'Text extraction failed for {s3_key}',
                'pages': [],
                'tables': [],
                'extraction_method': 'failed',
                'confidence': 0.0
            }
    
    def _extract_and_analyze_images(self, document_content: bytes) -> Dict[str, Any]:
        """Enhanced image extraction with proper ID assignment and comprehensive analysis"""
        try:
            logger.info("🖼️ Enhanced image extraction and analysis starting...")
            
            # Open PDF with PyMuPDF
            pdf_document = fitz.open(stream=document_content, filetype="pdf")
            
            image_analysis = {
                'images': [],
                'total_images': 0,
                'analysis_method': 'enhanced_bedrock_vision',
                'extraction_summary': {
                    'pages_processed': 0,
                    'images_found': 0,
                    'images_analyzed': 0,
                    'analysis_failures': 0
                },
                'image_catalog': {}  # Organized catalog of all images
            }
            
            global_image_id = 1  # Global image counter across all pages
            
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                image_list = page.get_images()
                
                page_images = []
                image_analysis['extraction_summary']['pages_processed'] += 1
                
                logger.info(f"📄 Processing page {page_num + 1}: found {len(image_list)} images")
                
                for img_index, img in enumerate(image_list):
                    try:
                        # Extract detailed image metadata
                        xref = img[0]
                        pix = fitz.Pixmap(pdf_document, xref)
                        
                        # Generate unique image ID
                        image_id = f"IMG_{global_image_id:03d}_P{page_num + 1:02d}_{img_index + 1:02d}"
                        
                        if pix.n - pix.alpha < 4:  # GRAY or RGB
                            # Convert to PIL Image for analysis
                            img_data = pix.tobytes("png")
                            pil_image = Image.open(io.BytesIO(img_data))
                            
                            # Enhanced image metadata
                            image_metadata = {
                                'image_id': image_id,
                                'global_index': global_image_id,
                                'page_number': page_num + 1,
                                'page_index': img_index + 1,
                                'dimensions': {
                                    'width': pix.width,
                                    'height': pix.height,
                                    'aspect_ratio': round(pix.width / pix.height, 2) if pix.height > 0 else 0
                                },
                                'technical_properties': {
                                    'color_space': pix.colorspace.name if pix.colorspace else 'unknown',
                                    'has_alpha': pix.alpha > 0,
                                    'bits_per_pixel': pix.n,
                                    'size_bytes': len(img_data)
                                },
                                'extraction_metadata': {
                                    'xref': xref,
                                    'bbox': img[1:5] if len(img) > 4 else None,  # Bounding box
                                    'transform_matrix': img[5:11] if len(img) > 10 else None
                                }
                            }
                            
                            # Analyze image with enhanced Bedrock Vision
                            vision_analysis = self._analyze_image_with_bedrock(
                                pil_image, 
                                page_num + 1, 
                                img_index + 1,
                                image_id=image_id
                            )
                            
                            # Store base64 encoded image for display (optional, for smaller images)
                            if len(img_data) < 500000:  # Only store images < 500KB as base64
                                import base64
                                image_metadata['base64_data'] = base64.b64encode(img_data).decode('utf-8')
                                image_metadata['display_ready'] = True
                            else:
                                image_metadata['display_ready'] = False
                                image_metadata['size_note'] = 'Image too large for inline display'
                            
                            # Combine metadata with analysis
                            complete_image_data = {
                                **image_metadata,
                                'vision_analysis': vision_analysis
                            }
                            
                            # Add to main images list
                            image_analysis['images'].append(complete_image_data)
                            page_images.append(complete_image_data)
                            
                            # Update catalog
                            image_analysis['image_catalog'][image_id] = {
                                'page': page_num + 1,
                                'index_on_page': img_index + 1,
                                'global_index': global_image_id,
                                'analysis_status': vision_analysis.get('status', 'unknown'),
                                'has_corrosion_content': self._check_corrosion_content(vision_analysis)
                            }
                            
                            image_analysis['extraction_summary']['images_analyzed'] += 1
                            
                        else:
                            logger.warning(f"Skipping image {image_id}: unsupported color space (n={pix.n})")
                        
                        pix = None  # Clean up memory
                        global_image_id += 1
                        image_analysis['extraction_summary']['images_found'] += 1
                        
                    except Exception as e:
                        logger.warning(f"Failed to process image {global_image_id} on page {page_num + 1}: {e}")
                        image_analysis['extraction_summary']['analysis_failures'] += 1
                        global_image_id += 1
                        continue
                
                logger.info(f"✅ Page {page_num + 1} complete: {len(page_images)} images processed")
            
            pdf_document.close()
            image_analysis['total_images'] = len(image_analysis['images'])
            
            # Generate comprehensive summary
            image_analysis['processing_summary'] = {
                'total_pages': image_analysis['extraction_summary']['pages_processed'],
                'total_images_found': image_analysis['extraction_summary']['images_found'],
                'successfully_analyzed': image_analysis['extraction_summary']['images_analyzed'],
                'analysis_success_rate': round(
                    image_analysis['extraction_summary']['images_analyzed'] / 
                    max(image_analysis['extraction_summary']['images_found'], 1) * 100, 1
                ),
                'images_with_corrosion_content': len([
                    img for img in image_analysis['images'] 
                    if self._check_corrosion_content(img.get('vision_analysis', {}))
                ]),
                'average_image_size': round(
                    sum([img['technical_properties']['size_bytes'] for img in image_analysis['images']]) / 
                    max(len(image_analysis['images']), 1) / 1024, 1
                ) if image_analysis['images'] else 0
            }
            
            logger.info(f"🎯 Enhanced image extraction complete: {image_analysis['processing_summary']}")
            return image_analysis
            
        except Exception as e:
            logger.error(f"Enhanced image extraction failed: {e}")
            return {
                'images': [],
                'total_images': 0,
                'error': str(e),
                'analysis_method': 'failed',
                'extraction_summary': {
                    'error': str(e),
                    'pages_processed': 0,
                    'images_found': 0,
                    'images_analyzed': 0
                }
            }
    
    def _analyze_image_with_bedrock(self, image: Image.Image, page_num: int, img_index: int, image_id: str = None) -> Dict[str, Any]:
        """Analyze a single image using Bedrock Vision"""
        try:
            # Convert image to base64
            buffer = io.BytesIO()
            image.save(buffer, format='PNG')
            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            # Enhanced vision prompt with image ID
            image_identifier = image_id if image_id else f"Page{page_num}_Img{img_index}"
            
            vision_prompt = f"""
            CORROSION INSPECTION IMAGE ANALYSIS
            
            Image ID: {image_identifier}
            Location: Page {page_num}, Image {img_index}
            
            Analyze this inspection image for corrosion and equipment condition. Provide comprehensive technical assessment:

            1. **Equipment Identification**: 
               - Type of equipment or component shown
               - Material type (if visible)
               - Operating environment indicators

            2. **Corrosion Assessment**: 
               - Type of corrosion visible (pitting, uniform, crevice, galvanic, SCC, etc.)
               - Severity level (Low/Medium/High/Critical) with justification
               - Affected area percentage estimate
               - Corrosion rate indicators

            3. **Damage Characterization**: 
               - Detailed description of all visible damage
               - Damage patterns and distribution
               - Depth and extent of corrosion
               - Associated defects (cracking, erosion, etc.)

            4. **Measurements and Data**: 
               - Any visible measurements, thickness readings, or dimensions
               - Scale references or measurement tools visible
               - Quantitative assessments where possible

            5. **Technical Assessment**:
               - Damage mechanism analysis
               - Remaining life implications
               - Structural integrity concerns
               - Fitness-for-service considerations

            6. **Immediate Recommendations**: 
               - Urgent actions required
               - Additional inspection needs
               - Repair/replacement recommendations
               - Monitoring requirements

            7. **Safety and Risk Assessment**: 
               - Immediate safety concerns
               - Operational risk level
               - Environmental considerations
               - Regulatory compliance issues

            Focus on technical accuracy, quantitative assessments, and actionable engineering insights.
            Use industry-standard terminology and reference applicable codes/standards where relevant.
            """
            
            # Call Bedrock Vision API
            response = self.bedrock_runtime.converse(
                modelId=self.vision_model_id,
                messages=[{
                    'role': 'user',
                    'content': [
                        {
                            'text': vision_prompt
                        },
                        {
                            'image': {
                                'format': 'png',
                                'source': {
                                    'bytes': base64.b64decode(image_base64)
                                }
                            }
                        }
                    ]
                }],
                inferenceConfig={
                    'maxTokens': 1000,
                    'temperature': 0.1
                }
            )
            
            # Extract analysis text
            analysis_text = ""
            for content in response['output']['message']['content']:
                if 'text' in content:
                    analysis_text += content['text']
            
            return {
                'status': 'success',
                'analysis': analysis_text,
                'model_used': self.vision_model_id,
                'confidence': 0.85,
                'processing_time': response['metrics']['latencyMs'] / 1000.0
            }
            
        except ClientError as e:
            logger.error(f"Bedrock vision analysis failed: {e}")
            return {
                'status': 'failed',
                'error': str(e),
                'fallback_analysis': 'Image contains equipment inspection data - manual review required'
            }
        except Exception as e:
            logger.error(f"Image analysis error: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def create_structured_report(self, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """Create a structured corrosion inspection report from analysis results"""
        try:
            # Extract key information
            text_content = analysis_result.get('text_content', {})
            image_analysis = analysis_result.get('image_analysis', {})
            
            # Generate structured report
            structured_report = {
                'report_metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'document_source': analysis_result.get('document_metadata', {}),
                    'analysis_method': 'vision_rag_processing'
                },
                'inspection_summary': {
                    'text_pages_analyzed': len(text_content.get('pages', [])),
                    'images_analyzed': len(image_analysis.get('images', [])),
                    'vision_analysis_applied': image_analysis.get('total_images', 0) > 0
                },
                'findings': self._extract_findings_from_analysis(text_content, image_analysis),
                'recommendations': self._generate_recommendations_from_analysis(text_content, image_analysis),
                'technical_data': {
                    'text_extraction_confidence': text_content.get('confidence', 0),
                    'vision_analysis_count': image_analysis.get('total_images', 0),
                    'processing_methods': [
                        text_content.get('extraction_method', 'unknown'),
                        image_analysis.get('analysis_method', 'unknown')
                    ]
                }
            }
            
            return structured_report
            
        except Exception as e:
            logger.error(f"Failed to create structured report: {e}")
            return {
                'error': str(e),
                'report_metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'status': 'failed'
                }
            }
    
    def _extract_findings_from_analysis(self, text_content: Dict[str, Any], image_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract corrosion findings from text and image analysis"""
        findings = []
        
        # Extract findings from image analysis
        for img_data in image_analysis.get('images', []):
            analysis = img_data.get('analysis', {})
            if analysis.get('status') == 'success':
                findings.append({
                    'source': 'image_analysis',
                    'page': img_data.get('page', 0),
                    'type': 'visual_inspection',
                    'description': analysis.get('analysis', ''),
                    'confidence': analysis.get('confidence', 0),
                    'dimensions': img_data.get('dimensions', {}),
                    'processing_method': 'bedrock_vision'
                })
        
        # Extract findings from text (basic keyword extraction)
        full_text = text_content.get('full_text', '').lower()
        
        # Look for corrosion-related keywords
        corrosion_keywords = [
            'corrosion', 'pitting', 'rust', 'oxidation', 'erosion',
            'wall loss', 'thickness', 'defect', 'damage', 'crack'
        ]
        
        for keyword in corrosion_keywords:
            if keyword in full_text:
                # Find context around keyword
                text_lines = text_content.get('full_text', '').split('\n')
                for i, line in enumerate(text_lines):
                    if keyword.lower() in line.lower():
                        findings.append({
                            'source': 'text_analysis',
                            'type': 'textual_reference',
                            'keyword': keyword,
                            'context': line.strip(),
                            'line_number': i + 1,
                            'processing_method': text_content.get('extraction_method', 'unknown')
                        })
        
        return findings
    
    def _generate_recommendations_from_analysis(self, text_content: Dict[str, Any], image_analysis: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis results"""
        recommendations = []
        
        # Check if vision analysis found critical issues
        critical_found = False
        for img_data in image_analysis.get('images', []):
            analysis_text = img_data.get('analysis', {}).get('analysis', '').lower()
            if any(word in analysis_text for word in ['critical', 'severe', 'immediate', 'urgent']):
                critical_found = True
                break
        
        if critical_found:
            recommendations.append("IMMEDIATE ACTION REQUIRED: Critical corrosion damage identified in visual inspection")
        
        # Standard recommendations based on processing results
        if image_analysis.get('total_images', 0) > 0:
            recommendations.append("Professional visual inspection analysis completed with AI vision capabilities")
            recommendations.append("Review detailed image analysis for specific equipment conditions")
        
        if text_content.get('tables'):
            recommendations.append("Tabular data detected - review measurement tables for quantitative assessment")
        
        recommendations.append("Implement comprehensive corrosion monitoring program based on findings")
        recommendations.append("Schedule follow-up inspections based on identified risk levels")
        
        return recommendations
    
    def _check_corrosion_content(self, vision_analysis: Dict[str, Any]) -> bool:
        """Check if vision analysis indicates corrosion-related content"""
        if not vision_analysis or vision_analysis.get('status') != 'success':
            return False
        
        analysis_text = vision_analysis.get('analysis', '').lower()
        
        # Keywords indicating corrosion content
        corrosion_keywords = [
            'corrosion', 'rust', 'pitting', 'oxidation', 'erosion',
            'wall loss', 'thickness', 'defect', 'damage', 'crack',
            'deterioration', 'degradation', 'coating failure',
            'metal loss', 'surface damage'
        ]
        
        return any(keyword in analysis_text for keyword in corrosion_keywords)

# Factory function
def create_vision_processor() -> VisionDocumentProcessor:
    """Create and return a vision document processor instance"""
    return VisionDocumentProcessor()
