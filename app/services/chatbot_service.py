"""
Modern Chatbot Service for Corrosion Inspection Platform
Provides natural language interaction and intelligent summarization of inspection findings
"""

import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import boto3
from botocore.exceptions import ClientError

from app.config.aws_config import get_bedrock_runtime_client, aws_config

logger = logging.getLogger(__name__)

class IntelligentChatbot:
    """
    Advanced chatbot for natural language interaction with corrosion inspection data
    Provides conversational interface for report analysis and findings summarization
    """
    
    def __init__(self):
        self.bedrock_client = get_bedrock_runtime_client()
        self.model_id = "amazon.nova-micro-v1:0"  # Use Nova for consistent availability
        self.conversation_history = []
        
        # Corrosion expertise knowledge base
        self.expertise_context = self._load_expertise_context()
        
        logger.info("🤖 Intelligent Chatbot initialized with corrosion expertise")
    
    def _load_expertise_context(self) -> str:
        """Load corrosion engineering expertise context for the chatbot"""
        return """
        You are an expert corrosion engineer and inspection specialist with deep knowledge of:
        
        TECHNICAL EXPERTISE:
        - API 570, 571, 580 standards for piping and pressure vessel inspection
        - NACE corrosion control and prevention standards
        - ASME Boiler and Pressure Vessel Code
        - Damage mechanisms: uniform corrosion, pitting, crevice, SCC, erosion-corrosion, MIC
        - Inspection techniques: UT, RT, MT, PT, VT, IRIS, guided wave
        - Material degradation assessment and remaining life calculations
        - Risk-based inspection (RBI) methodologies
        
        COMMUNICATION STYLE:
        - Explain complex technical concepts in clear, accessible language
        - Provide specific, actionable recommendations
        - Use industry terminology appropriately but explain when necessary
        - Focus on safety implications and business impact
        - Structure responses with clear sections and bullet points
        - Provide quantitative assessments when data is available
        
        REPORT ANALYSIS CAPABILITIES:
        - Synthesize findings from multiple inspection sources
        - Identify critical issues requiring immediate attention
        - Explain the significance of measurements and defect characteristics
        - Recommend appropriate repair methods and inspection intervals
        - Assess overall asset integrity and operational risks
        """
    
    def chat(self, user_message: str, report_data: Optional[Dict[str, Any]] = None, 
             context_type: str = "general") -> Dict[str, Any]:
        """
        Process user message and provide intelligent response
        
        Args:
            user_message: User's question or request
            report_data: Optional inspection report data for context
            context_type: Type of context (general, report_summary, finding_detail)
            
        Returns:
            Structured chatbot response with natural language explanation
        """
        try:
            logger.info(f"🤖 Processing chat request: {context_type}")
            
            # Build conversation context
            system_prompt = self._build_system_prompt(context_type, report_data)
            
            # Add user message to history
            self.conversation_history.append({
                "role": "user",
                "content": user_message,
                "timestamp": datetime.now().isoformat(),
                "context_type": context_type
            })
            
            # Prepare conversation for Bedrock
            messages = self._prepare_conversation_messages(system_prompt, user_message, report_data)
            
            # Call Bedrock API
            response = self.bedrock_client.converse(
                modelId=self.model_id,
                messages=messages,
                inferenceConfig={
                    "maxTokens": 2000,
                    "temperature": 0.3,  # Balanced creativity and consistency
                    "topP": 0.9
                }
            )
            
            # Extract response
            assistant_message = ""
            for content in response['output']['message']['content']:
                if 'text' in content:
                    assistant_message += content['text']
            
            # Add to conversation history
            self.conversation_history.append({
                "role": "assistant", 
                "content": assistant_message,
                "timestamp": datetime.now().isoformat(),
                "context_type": context_type
            })
            
            # Structure the response
            structured_response = self._structure_response(assistant_message, context_type, report_data)
            
            logger.info("✅ Chatbot response generated successfully")
            return structured_response
            
        except ClientError as e:
            logger.error(f"❌ Bedrock API error: {e}")
            return self._create_error_response(f"AI service error: {str(e)}")
        except Exception as e:
            logger.error(f"❌ Chatbot error: {e}")
            return self._create_error_response(f"Chatbot error: {str(e)}")
    
    def summarize_findings(self, report_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create intelligent natural language summary of inspection findings
        
        Args:
            report_data: Complete inspection report data
            
        Returns:
            Comprehensive natural language summary with key insights
        """
        try:
            logger.info("📋 Generating intelligent findings summary")
            
            # Extract key information from report
            findings = report_data.get("findings", [])
            summary_data = report_data.get("summary", {})
            metadata = report_data.get("inspection_metadata", {})
            
            # Build comprehensive summary prompt
            summary_prompt = f"""
            INSPECTION REPORT SUMMARY REQUEST
            
            Please provide a comprehensive, natural language summary of this corrosion inspection report.
            Structure your response as a professional executive summary that would be presented to plant management.
            
            REPORT METADATA:
            - Report ID: {metadata.get('report_id', 'Unknown')}
            - Inspection Date: {metadata.get('inspection_date', 'Unknown')}
            - Asset Type: {metadata.get('asset_type', 'Unknown')}
            - Location: {metadata.get('location', 'Unknown')}
            
            FINDINGS DATA:
            {json.dumps(findings, indent=2)}
            
            SUMMARY STATISTICS:
            {json.dumps(summary_data, indent=2)}
            
            REQUIRED RESPONSE STRUCTURE:
            1. **Executive Summary**: Overall asset condition and key concerns
            2. **Critical Issues**: Immediate attention items with safety implications
            3. **Technical Findings**: Detailed analysis of damage mechanisms and measurements
            4. **Risk Assessment**: Operational and safety risks identified
            5. **Recommendations**: Prioritized action items with timelines
            6. **Next Steps**: Specific follow-up activities required
            
            Use clear, professional language that explains technical concepts for both engineering and management audiences.
            Include specific measurements, locations, and quantitative assessments where available.
            """
            
            # Generate summary using chatbot
            summary_response = self.chat(
                user_message=summary_prompt,
                report_data=report_data,
                context_type="report_summary"
            )
            
            # Enhance with structured insights
            enhanced_summary = self._enhance_summary_with_insights(summary_response, report_data)
            
            return enhanced_summary
            
        except Exception as e:
            logger.error(f"❌ Summary generation failed: {e}")
            return self._create_error_response(f"Summary generation error: {str(e)}")
    
    def explain_finding(self, finding: Dict[str, Any], context: str = "") -> Dict[str, Any]:
        """
        Provide detailed explanation of a specific finding
        
        Args:
            finding: Individual finding data
            context: Additional context about the asset or inspection
            
        Returns:
            Detailed natural language explanation of the finding
        """
        try:
            explanation_prompt = f"""
            Please explain this specific corrosion finding in detail, using natural language that would be 
            clear to both technical and non-technical stakeholders.
            
            FINDING DETAILS:
            {json.dumps(finding, indent=2)}
            
            ADDITIONAL CONTEXT:
            {context}
            
            Please cover:
            1. What was found (in plain English)
            2. Why this is significant from an engineering perspective
            3. Safety implications and operational risks
            4. Recommended actions and timeline
            5. How this affects overall asset integrity
            
            Use specific measurements and technical details but explain their significance.
            """
            
            return self.chat(
                user_message=explanation_prompt,
                context_type="finding_detail"
            )
            
        except Exception as e:
            logger.error(f"❌ Finding explanation failed: {e}")
            return self._create_error_response(f"Finding explanation error: {str(e)}")
    
    def _build_system_prompt(self, context_type: str, report_data: Optional[Dict[str, Any]]) -> str:
        """Build appropriate system prompt based on context"""
        base_prompt = self.expertise_context
        
        if context_type == "report_summary":
            base_prompt += """
            
            CURRENT TASK: INSPECTION REPORT SUMMARIZATION
            You are analyzing a complete corrosion inspection report and providing executive-level insights.
            Focus on business impact, safety implications, and actionable recommendations.
            
            IMPORTANT: Use ONLY the specific data provided in the report. Do NOT create hypothetical findings.
            Reference specific image IDs, measurements, and findings from the actual report data.
            """
            
            # Add actual report data to the prompt
            if report_data:
                base_prompt += "\n\n=== ACTUAL REPORT DATA ===\n"
                
                # Add executive summary
                if 'executive_summary' in report_data:
                    exec_summary = report_data['executive_summary']
                    base_prompt += f"\nEXECUTIVE SUMMARY:\n{json.dumps(exec_summary, indent=2)}\n"
                
                # Add findings matrix
                if 'detailed_findings' in report_data and 'comprehensive_findings_matrix' in report_data['detailed_findings']:
                    findings = report_data['detailed_findings']['comprehensive_findings_matrix']
                    base_prompt += f"\nACTUAL FINDINGS ({len(findings)} total):\n"
                    for i, finding in enumerate(findings[:5]):  # Show first 5 findings
                        base_prompt += f"{i+1}. {finding.get('component', 'Unknown')} - {finding.get('severity', 'Unknown')} - {finding.get('damage_mechanism', 'Unknown')}\n"
                
                # Add image analysis
                if 'image_analysis_section' in report_data and 'image_gallery' in report_data['image_analysis_section']:
                    image_gallery = report_data['image_analysis_section']['image_gallery']
                    base_prompt += f"\nIMAGE ANALYSIS:\n"
                    base_prompt += f"- Total images: {image_gallery.get('total_images', 0)}\n"
                    base_prompt += f"- Corrosion images: {len(image_gallery.get('corrosion_images', []))}\n"
                    
                    # Add specific image IDs
                    if 'images_by_page' in image_gallery:
                        base_prompt += "- Image IDs by page:\n"
                        for page, images in image_gallery['images_by_page'].items():
                            image_ids = [img.get('image_id', 'Unknown') for img in images[:3]]  # First 3 per page
                            base_prompt += f"  Page {page}: {', '.join(image_ids)}\n"
                
                base_prompt += "\n=== END REPORT DATA ===\n"
                base_prompt += "\nUSE THIS ACTUAL DATA to answer questions. Do not invent or hallucinate information."
        elif context_type == "finding_detail":
            base_prompt += """
            
            CURRENT TASK: DETAILED FINDING EXPLANATION
            You are explaining a specific corrosion finding to help stakeholders understand its significance.
            Provide technical depth while maintaining clarity for diverse audiences.
            """
        else:
            base_prompt += """
            
            CURRENT TASK: GENERAL CORROSION CONSULTATION
            You are providing expert corrosion engineering guidance and answering questions about 
            inspection data, damage mechanisms, and asset integrity management.
            """
        
        return base_prompt
    
    def _prepare_conversation_messages(self, system_prompt: str, user_message: str, 
                                     report_data: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Prepare conversation messages for Bedrock API"""
        messages = []
        
        # Add system context as first user message (Claude doesn't have system role)
        messages.append({
            "role": "user",
            "content": [{"text": f"SYSTEM CONTEXT: {system_prompt}"}]
        })
        
        messages.append({
            "role": "assistant",
            "content": [{"text": "I understand. I'm ready to provide expert corrosion engineering analysis and natural language explanations of inspection findings. How can I help you?"}]
        })
        
        # Add recent conversation history (last 4 exchanges to maintain context)
        recent_history = self.conversation_history[-4:] if len(self.conversation_history) > 4 else self.conversation_history
        
        for msg in recent_history:
            messages.append({
                "role": msg["role"],
                "content": [{"text": msg["content"]}]
            })
        
        # Add current user message
        messages.append({
            "role": "user",
            "content": [{"text": user_message}]
        })
        
        return messages
    
    def _structure_response(self, assistant_message: str, context_type: str, 
                          report_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Structure the chatbot response with metadata"""
        
        # Extract key insights from the response
        insights = self._extract_insights(assistant_message, context_type)
        
        return {
            "response": assistant_message,
            "context_type": context_type,
            "timestamp": datetime.now().isoformat(),
            "insights": insights,
            "conversation_length": len(self.conversation_history),
            "response_metadata": {
                "model_used": self.model_id,
                "response_length": len(assistant_message),
                "has_report_context": report_data is not None,
                "technical_level": self._assess_technical_level(assistant_message)
            }
        }
    
    def _extract_insights(self, response: str, context_type: str) -> Dict[str, Any]:
        """Extract key insights from the chatbot response"""
        insights = {
            "key_points": [],
            "action_items": [],
            "safety_concerns": [],
            "technical_terms": []
        }
        
        # Simple keyword-based extraction (could be enhanced with NLP)
        lines = response.split('\n')
        
        for line in lines:
            line_lower = line.lower().strip()
            
            # Extract action items
            if any(word in line_lower for word in ['recommend', 'should', 'must', 'need to', 'action']):
                insights["action_items"].append(line.strip())
            
            # Extract safety concerns
            if any(word in line_lower for word in ['safety', 'risk', 'critical', 'immediate', 'urgent']):
                insights["safety_concerns"].append(line.strip())
            
            # Extract technical terms
            technical_keywords = ['corrosion', 'pitting', 'thickness', 'defect', 'api', 'nace', 'inspection']
            if any(word in line_lower for word in technical_keywords):
                insights["technical_terms"].extend([word for word in technical_keywords if word in line_lower])
        
        # Remove duplicates and empty items
        for key in insights:
            if isinstance(insights[key], list):
                insights[key] = list(set([item for item in insights[key] if item.strip()]))
        
        return insights
    
    def _assess_technical_level(self, response: str) -> str:
        """Assess the technical level of the response"""
        technical_terms = ['api', 'nace', 'asme', 'ultrasonic', 'radiographic', 'pitting', 'crevice', 'scc']
        advanced_terms = ['fitness-for-service', 'remaining life', 'damage mechanism', 'corrosivity']
        
        response_lower = response.lower()
        
        tech_count = sum(1 for term in technical_terms if term in response_lower)
        advanced_count = sum(1 for term in advanced_terms if term in response_lower)
        
        if advanced_count > 2:
            return "expert"
        elif tech_count > 3:
            return "technical"
        else:
            return "general"
    
    def _enhance_summary_with_insights(self, summary_response: Dict[str, Any], 
                                     report_data: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance summary with additional structured insights"""
        
        findings = report_data.get("findings", [])
        
        # Calculate additional metrics
        total_findings = len(findings)
        critical_findings = [f for f in findings if f.get("severity", "").upper() == "CRITICAL"]
        high_findings = [f for f in findings if f.get("severity", "").upper() == "HIGH"]
        
        # Extract damage mechanisms
        damage_mechanisms = list(set([f.get("damage_mechanism", "unknown") for f in findings]))
        
        # Extract components affected
        components = list(set([f.get("component", "unknown") for f in findings]))
        
        enhanced_summary = {
            **summary_response,
            "executive_insights": {
                "total_findings": total_findings,
                "critical_count": len(critical_findings),
                "high_priority_count": len(high_findings),
                "damage_mechanisms_present": damage_mechanisms,
                "components_affected": components,
                "overall_risk_level": self._assess_overall_risk(findings),
                "immediate_actions_required": len(critical_findings) > 0 or len(high_findings) > 2,
                "estimated_repair_complexity": self._assess_repair_complexity(findings)
            },
            "business_impact": {
                "operational_risk": "HIGH" if len(critical_findings) > 0 else "MEDIUM" if len(high_findings) > 0 else "LOW",
                "safety_implications": len([f for f in findings if "safety" in str(f).lower()]) > 0,
                "estimated_downtime_risk": "HIGH" if len(critical_findings) > 2 else "MEDIUM" if len(critical_findings) > 0 else "LOW"
            }
        }
        
        return enhanced_summary
    
    def _assess_overall_risk(self, findings: List[Dict[str, Any]]) -> str:
        """Assess overall risk level based on findings"""
        if any(f.get("severity", "").upper() == "CRITICAL" for f in findings):
            return "CRITICAL"
        elif len([f for f in findings if f.get("severity", "").upper() == "HIGH"]) > 2:
            return "HIGH"
        elif len([f for f in findings if f.get("severity", "").upper() in ["HIGH", "MEDIUM"]]) > 5:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _assess_repair_complexity(self, findings: List[Dict[str, Any]]) -> str:
        """Assess repair complexity based on findings"""
        complex_mechanisms = ["scc", "stress_corrosion_cracking", "mic", "erosion_corrosion"]
        
        if any(f.get("damage_mechanism", "").lower() in complex_mechanisms for f in findings):
            return "COMPLEX"
        elif len(findings) > 10:
            return "EXTENSIVE"
        elif len([f for f in findings if f.get("severity", "").upper() in ["CRITICAL", "HIGH"]]) > 3:
            return "MODERATE"
        else:
            return "SIMPLE"
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create standardized error response"""
        return {
            "response": f"I apologize, but I encountered an issue while processing your request: {error_message}. Please try again or contact support if the issue persists.",
            "context_type": "error",
            "timestamp": datetime.now().isoformat(),
            "insights": {
                "key_points": ["System error occurred"],
                "action_items": ["Retry request", "Contact support if issue persists"],
                "safety_concerns": [],
                "technical_terms": []
            },
            "error": {
                "message": error_message,
                "timestamp": datetime.now().isoformat()
            }
        }
    
    def clear_conversation(self):
        """Clear conversation history"""
        self.conversation_history = []
        logger.info("🗑️ Conversation history cleared")
    
    def get_conversation_summary(self) -> Dict[str, Any]:
        """Get summary of current conversation"""
        return {
            "message_count": len(self.conversation_history),
            "conversation_start": self.conversation_history[0]["timestamp"] if self.conversation_history else None,
            "last_message": self.conversation_history[-1]["timestamp"] if self.conversation_history else None,
            "context_types_used": list(set([msg.get("context_type", "unknown") for msg in self.conversation_history]))
        }

# Factory function
def create_chatbot() -> IntelligentChatbot:
    """Create and return a configured chatbot instance"""
    return IntelligentChatbot()
