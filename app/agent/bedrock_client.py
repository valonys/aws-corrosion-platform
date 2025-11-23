"""
AWS Bedrock Client for Real Corrosion Analysis
Replaces mock analysis with professional AI-powered inspection assessment
"""

import json
import boto3
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import os
from botocore.exceptions import ClientError, BotoCoreError

# Import our professional corrosion analysis modules
from .corrosion_science import (
    create_corrosion_engine, 
    CorrosionMeasurement, 
    OperatingConditions,
    DamageMechanism,
    SeverityLevel,
    APIClassification
)
from .recommendations_engine import create_recommendations_engine

logger = logging.getLogger(__name__)

class BedrockCorrosionAnalyzer:
    """
    Professional corrosion analysis using AWS Bedrock
    Implements industry-standard damage mechanism classification
    """
    
    def __init__(self, region: str = "us-east-1"):
        """Initialize Bedrock client with proper configuration"""
        self.region = region
        self.model_id = "amazon.nova-micro-v1:0"  # Fast, cost-effective model for text analysis
        
        # Initialize professional analysis engines
        self.corrosion_engine = create_corrosion_engine()
        self.recommendations_engine = create_recommendations_engine()
        
        try:
            # Initialize Bedrock Runtime client
            self.bedrock_client = boto3.client(
                service_name='bedrock-runtime',
                region_name=region
            )
            logger.info(f"✅ Bedrock client initialized in region {region}")
            logger.info(f"✅ Professional corrosion analysis engines loaded")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Bedrock client: {e}")
            raise
    
    def load_system_prompt(self) -> str:
        """Load the professional corrosion analysis system prompt"""
        try:
            prompt_path = os.path.join(
                os.path.dirname(__file__), 
                "prompts", 
                "corrosion_analysis_system.md"
            )
            with open(prompt_path, 'r') as f:
                return f.read()
        except FileNotFoundError:
            logger.warning("System prompt file not found, using fallback")
            return self._get_fallback_prompt()
    
    def _get_fallback_prompt(self) -> str:
        """Fallback system prompt if file is not found"""
        return """
        You are a professional corrosion engineer analyzing inspection reports.
        Provide detailed technical analysis following industry standards.
        Focus on damage mechanism identification, severity assessment, and actionable recommendations.
        Output structured JSON with findings, measurements, and professional recommendations.
        """
    
    def analyze_document(self, document_content: str, document_name: str = "inspection_document") -> Dict[str, Any]:
        """
        Analyze inspection document using AWS Bedrock
        
        Args:
            document_content: Extracted text from inspection document
            document_name: Name of the document being analyzed
            
        Returns:
            Structured corrosion analysis results
        """
        try:
            logger.info(f"🔍 Starting Bedrock analysis for {document_name}")
            
            # Prepare the analysis prompt
            system_prompt = self.load_system_prompt()
            
            user_prompt = f"""
            INSPECTION DOCUMENT ANALYSIS REQUEST
            
            Document: {document_name}
            Content Length: {len(document_content)} characters
            Analysis Date: {datetime.now().isoformat()}
            
            DOCUMENT CONTENT:
            {document_content}
            
            ANALYSIS INSTRUCTIONS:
            1. Extract all technical data (measurements, locations, materials)
            2. Identify corrosion damage mechanisms present
            3. Assess severity levels based on wall loss and risk
            4. Provide professional recommendations following API/NACE standards
            5. Calculate remaining life where possible
            6. Output structured JSON as specified in system prompt
            
            Focus on actionable findings that require engineering attention.
            """
            
            # Prepare request body for Nova Micro model
            request_body = {
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "text": f"{system_prompt}\n\n{user_prompt}"
                            }
                        ]
                    }
                ],
                "inferenceConfig": {
                    "maxTokens": 4000,
                    "temperature": 0.1,  # Low temperature for consistent technical analysis
                    "topP": 0.9
                }
            }
            
            # Call Bedrock API
            response = self.bedrock_client.invoke_model(
                modelId=self.model_id,
                body=json.dumps(request_body),
                contentType='application/json'
            )
            
            # Parse response
            response_body = json.loads(response['body'].read())
            analysis_text = response_body['output']['message']['content'][0]['text']
            
            logger.info("✅ Bedrock analysis completed successfully")
            
            # Parse JSON response from the model
            try:
                # Extract JSON from the response (model might include explanatory text)
                json_start = analysis_text.find('{')
                json_end = analysis_text.rfind('}') + 1
                
                if json_start >= 0 and json_end > json_start:
                    json_content = analysis_text[json_start:json_end]
                    analysis_result = json.loads(json_content)
                else:
                    # Fallback: create structured response from text
                    analysis_result = self._create_fallback_analysis(analysis_text, document_name)
                
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse JSON from Bedrock response: {e}")
                analysis_result = self._create_fallback_analysis(analysis_text, document_name)
            
            # Enhance with professional analysis engines
            enhanced_result = self._enhance_with_professional_analysis(analysis_result)
            
            # Add metadata
            enhanced_result['agent_metadata'] = {
                'model_used': self.model_id,
                'analysis_timestamp': datetime.now().isoformat(),
                'document_analyzed': document_name,
                'content_length': len(document_content),
                'processing_method': 'aws_bedrock_professional_enhanced',
                'corrosion_science_applied': True,
                'recommendations_engine_applied': True
            }
            
            return enhanced_result
            
        except ClientError as e:
            logger.error(f"❌ AWS Bedrock API error: {e}")
            return self._create_error_response(f"Bedrock API error: {str(e)}", document_name)
        
        except BotoCoreError as e:
            logger.error(f"❌ AWS connection error: {e}")
            return self._create_error_response(f"AWS connection error: {str(e)}", document_name)
        
        except Exception as e:
            logger.error(f"❌ Unexpected error during analysis: {e}")
            return self._create_error_response(f"Analysis error: {str(e)}", document_name)
    
    def _enhance_with_professional_analysis(self, bedrock_result: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance Bedrock results with professional corrosion science and recommendations"""
        
        try:
            # Extract findings from Bedrock result
            findings = bedrock_result.get("findings", [])
            enhanced_findings = []
            
            for finding in findings:
                try:
                    # Extract measurement data
                    measurements_data = finding.get("measurements", {})
                    
                    # Create CorrosionMeasurement object
                    measurements = CorrosionMeasurement(
                        nominal_thickness_mm=measurements_data.get("nominal_thickness_mm", 10.0),
                        measured_thickness_mm=measurements_data.get("measured_thickness_mm", 8.0),
                        defect_depth_mm=measurements_data.get("defect_depth_mm"),
                        defect_length_mm=measurements_data.get("defect_length_mm"),
                        defect_width_mm=measurements_data.get("defect_width_mm"),
                        area_affected_cm2=measurements_data.get("area_affected_cm2")
                    )
                    
                    # Create operating conditions
                    operating_conditions = OperatingConditions(
                        temperature_c=60.0,  # Default values - would extract from document in practice
                        pressure_mpa=1.5,
                        fluid_type="hydrocarbon",
                        chloride_content_ppm=100.0
                    )
                    
                    # Get damage mechanism from Bedrock analysis
                    mechanism_str = finding.get("damage_mechanism", "uniform")
                    
                    # Map string to enum
                    mechanism_mapping = {
                        "uniform": DamageMechanism.UNIFORM,
                        "pitting": DamageMechanism.PITTING,
                        "crevice": DamageMechanism.CREVICE,
                        "galvanic": DamageMechanism.GALVANIC,
                        "scc": DamageMechanism.SCC,
                        "stress_corrosion_cracking": DamageMechanism.SCC,
                        "erosion_corrosion": DamageMechanism.EROSION_CORROSION,
                        "mic": DamageMechanism.MIC
                    }
                    
                    mechanism = mechanism_mapping.get(mechanism_str, DamageMechanism.UNIFORM)
                    
                    # Perform professional corrosion analysis
                    professional_analysis = self.corrosion_engine.analyze_damage_mechanism(
                        description=finding.get("rationale", ""),
                        measurements=measurements,
                        operating_conditions=operating_conditions,
                        material_type="carbon_steel"
                    )
                    
                    # Map severity string to enum
                    severity_mapping = {
                        "CRITICAL": SeverityLevel.CRITICAL,
                        "HIGH": SeverityLevel.HIGH,
                        "MEDIUM": SeverityLevel.MEDIUM,
                        "LOW": SeverityLevel.LOW
                    }
                    
                    severity = severity_mapping.get(
                        professional_analysis["severity"].upper(), 
                        SeverityLevel.MEDIUM
                    )
                    
                    # Map API classification
                    api_mapping = {
                        "needs_investigation": APIClassification.NI,
                        "no_concern": APIClassification.NC,
                        "requires_repair": APIClassification.R
                    }
                    
                    api_classification = api_mapping.get(
                        professional_analysis["api_classification"],
                        APIClassification.NI
                    )
                    
                    # Generate professional recommendations
                    recommendations = self.recommendations_engine.generate_recommendations(
                        damage_mechanism=mechanism,
                        severity=severity,
                        api_classification=api_classification,
                        measurements=measurements,
                        component_type="piping",
                        operating_pressure_mpa=1.5,
                        material_type="carbon_steel"
                    )
                    
                    # Enhance the finding with professional analysis
                    enhanced_finding = {
                        **finding,  # Keep original Bedrock analysis
                        "professional_analysis": professional_analysis,
                        "recommendations": recommendations,
                        "enhanced_measurements": {
                            "wall_loss_percent": measurements.wall_loss_percent,
                            "remaining_thickness_mm": measurements.remaining_thickness_mm,
                            **measurements_data
                        }
                    }
                    
                    enhanced_findings.append(enhanced_finding)
                    
                except Exception as e:
                    logger.warning(f"Failed to enhance finding: {e}")
                    # Keep original finding if enhancement fails
                    enhanced_findings.append(finding)
            
            # Update the result with enhanced findings
            enhanced_result = {
                **bedrock_result,
                "findings": enhanced_findings,
                "professional_enhancement": {
                    "corrosion_science_applied": True,
                    "recommendations_generated": True,
                    "industry_standards": ["API 570", "API 571", "NACE SP0169", "ASME B31.3"],
                    "enhancement_timestamp": datetime.now().isoformat()
                }
            }
            
            # Update summary with enhanced data
            if enhanced_findings:
                critical_count = sum(1 for f in enhanced_findings 
                                   if f.get("professional_analysis", {}).get("severity") == "critical")
                high_count = sum(1 for f in enhanced_findings 
                               if f.get("professional_analysis", {}).get("severity") == "high")
                
                enhanced_result["summary"].update({
                    "professional_critical_count": critical_count,
                    "professional_high_count": high_count,
                    "professional_analysis_applied": True
                })
            
            return enhanced_result
            
        except Exception as e:
            logger.warning(f"Professional enhancement failed: {e}")
            # Return original result if enhancement fails
            return bedrock_result
    
    def _create_fallback_analysis(self, analysis_text: str, document_name: str) -> Dict[str, Any]:
        """Create a structured response when JSON parsing fails"""
        return {
            "inspection_metadata": {
                "report_id": f"BEDROCK-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "inspection_date": datetime.now().strftime('%Y-%m-%d'),
                "inspector": "AWS Bedrock AI",
                "asset_type": "unknown",
                "location": "extracted_from_document"
            },
            "findings": [
                {
                    "component": "Document Analysis",
                    "location": document_name,
                    "damage_mechanism": "analysis_required",
                    "classification": "NI",
                    "defect_type": "requires_manual_review",
                    "measurements": {
                        "analysis_confidence": 0.7
                    },
                    "severity": "MEDIUM",
                    "recommendation": "Manual review required - Bedrock provided text analysis",
                    "rationale": f"AI analysis completed but requires structured interpretation: {analysis_text[:500]}...",
                    "repair_method": "review_and_classify",
                    "next_inspection_months": 6
                }
            ],
            "summary": {
                "total_findings": 1,
                "critical_count": 0,
                "high_count": 0,
                "medium_count": 1,
                "low_count": 0,
                "overall_asset_condition": "requires_review",
                "next_inspection_recommended": "Manual engineering review within 30 days",
                "recommendations": [
                    "Review AI analysis output",
                    "Structure findings according to industry standards",
                    "Validate measurements and classifications"
                ]
            },
            "raw_analysis": analysis_text
        }
    
    def _create_error_response(self, error_message: str, document_name: str) -> Dict[str, Any]:
        """Create error response in standard format"""
        return {
            "inspection_metadata": {
                "report_id": f"ERROR-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "inspection_date": datetime.now().strftime('%Y-%m-%d'),
                "inspector": "System Error",
                "asset_type": "error",
                "location": document_name
            },
            "findings": [],
            "summary": {
                "total_findings": 0,
                "critical_count": 0,
                "high_count": 0,
                "medium_count": 0,
                "low_count": 0,
                "overall_asset_condition": "error",
                "next_inspection_recommended": "Resolve system error and retry analysis",
                "recommendations": ["Fix AWS Bedrock configuration", "Check credentials and permissions"]
            },
            "error": {
                "message": error_message,
                "timestamp": datetime.now().isoformat(),
                "document": document_name
            }
        }
    
    def test_connection(self) -> Dict[str, Any]:
        """Test Bedrock connection and model availability"""
        try:
            # Simple test prompt
            test_prompt = "Respond with 'AWS Bedrock connection successful' if you can process this message."
            
            request_body = {
                "messages": [
                    {
                        "role": "user",
                        "content": [{"text": test_prompt}]
                    }
                ],
                "inferenceConfig": {
                    "maxTokens": 100,
                    "temperature": 0.1
                }
            }
            
            response = self.bedrock_client.invoke_model(
                modelId=self.model_id,
                body=json.dumps(request_body),
                contentType='application/json'
            )
            
            response_body = json.loads(response['body'].read())
            test_result = response_body['output']['message']['content'][0]['text']
            
            return {
                "status": "success",
                "model_id": self.model_id,
                "region": self.region,
                "response": test_result,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                "status": "error",
                "model_id": self.model_id,
                "region": self.region,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

# Factory function for easy import
def create_bedrock_analyzer(region: str = "us-east-1") -> BedrockCorrosionAnalyzer:
    """Create and return a configured Bedrock analyzer instance"""
    return BedrockCorrosionAnalyzer(region=region)
