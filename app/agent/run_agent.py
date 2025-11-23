import os
import json
import boto3
from typing import Dict, Any, List, Optional
from datetime import datetime

# Import AgentCore SDK when available
# from bedrock_agentcore_sdk.runtime import AgentRuntime

# Import our real Bedrock client
from .bedrock_client import create_bedrock_analyzer

# Fallback to direct Bedrock Converse API for tool calling
bedrock = boto3.client("bedrock-runtime", region_name=os.getenv("AWS_REGION"))
lambda_client = boto3.client("lambda", region_name=os.getenv("AWS_REGION"))
s3_client = boto3.client("s3", region_name=os.getenv("AWS_REGION"))

MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "amazon.nova-micro-v1:0")
INSPECTION_BUCKET = os.getenv("INSPECTION_BUCKET")
REPORTS_BUCKET = os.getenv("REPORTS_BUCKET")

# Load configuration files
def load_system_prompt() -> str:
    """Load the system prompt from file"""
    prompt_path = os.path.join(os.path.dirname(__file__), "prompts", "system_corrosion.md")
    with open(prompt_path, 'r') as f:
        return f.read()

def load_classification_schema() -> dict:
    """Load the classification schema from file"""
    schema_path = os.path.join(os.path.dirname(__file__), "prompts", "classification_schema.json")
    with open(schema_path, 'r') as f:
        return json.load(f)

def load_tools_manifest() -> List[Dict[str, Any]]:
    """Load the tools manifest from file"""
    manifest_path = os.path.join(os.path.dirname(__file__), "tools_manifest.json")
    with open(manifest_path, 'r') as f:
        manifest = json.load(f)
        return manifest.get("tools", [])

# Load configuration
SYSTEM_PROMPT = load_system_prompt()
CLASSIFICATION_SCHEMA = load_classification_schema()
TOOLS = load_tools_manifest()

def _converse_with_tools(messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Call Bedrock Converse API with tool-use enabled.
    See: https://docs.aws.amazon.com/bedrock/latest/userguide/tool-use-examples.html
    """
    try:
        # Convert tools to Bedrock format
        tool_config = {
            "tools": [
                {
                    "toolSpec": {
                        "name": tool["name"],
                        "description": tool["description"],
                        "inputSchema": {"json": tool["input_schema"]}
                    }
                } for tool in tools
            ]
        }
        
        response = bedrock.converse(
            modelId=MODEL_ID,
            messages=messages,
            toolConfig=tool_config,
            inferenceConfig={
                "maxTokens": 2048,
                "temperature": 0.2,
                "topP": 0.9
            },
            system=[{"text": SYSTEM_PROMPT}]
        )
        return response
    except Exception as e:
        print(f"Error in Bedrock converse: {str(e)}")
        raise

def _invoke_lambda_tool(function_name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Invoke a Lambda function tool and return the result"""
    try:
        response = lambda_client.invoke(
            FunctionName=function_name,
            InvocationType="RequestResponse",
            Payload=json.dumps(payload).encode("utf-8")
        )
        
        result = json.loads(response['Payload'].read().decode('utf-8'))
        
        # Handle Lambda errors
        if 'errorMessage' in result:
            return {"error": result['errorMessage']}
            
        return result
    except Exception as e:
        return {"error": f"Lambda invocation failed: {str(e)}"}

def _execute_tool_calls(tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Execute tool calls and return results in Bedrock format"""
    tool_results = []
    
    for call in tool_calls:
        tool_name = call["name"]
        tool_use_id = call["toolUseId"]
        args = call.get("input", {})
        
        if tool_name == "parse_pdf_tool":
            # Get the actual Lambda function name from CloudFormation stack
            function_name = f"corrosion-agent-tools-ParsePdfToolFn"
            payload = {
                "s3_bucket": INSPECTION_BUCKET,
                "s3_key": args["s3_key"]
            }
            result = _invoke_lambda_tool(function_name, payload)
            
        elif tool_name == "ticketing_tool":
            function_name = f"corrosion-agent-tools-TicketingToolFn"
            result = _invoke_lambda_tool(function_name, args)
            
        else:
            result = {"error": f"Unknown tool: {tool_name}"}
        
        # Format result for Bedrock
        tool_results.append({
            "toolResult": {
                "toolUseId": tool_use_id,
                "content": [{"json": result}]
            }
        })
    
    return tool_results

def run_agent_with_real_bedrock(s3_key: str) -> Dict[str, Any]:
    """
    Enhanced agent using real AWS Bedrock for professional corrosion analysis
    """
    try:
        # Initialize real Bedrock analyzer
        analyzer = create_bedrock_analyzer(region=os.getenv("AWS_REGION", "us-east-1"))
        
        # Test Bedrock connection
        connection_test = analyzer.test_connection()
        if connection_test["status"] != "success":
            return {
                "error": f"Bedrock connection failed: {connection_test.get('error')}",
                "status": "failed"
            }
        
        # First, extract document content using PDF parser tool
        pdf_content = ""
        tool_calls_executed = 0
        
        # Try to parse PDF using Lambda tool
        try:
            function_name = f"corrosion-agent-tools-ParsePdfToolFn"
            payload = {
                "s3_bucket": INSPECTION_BUCKET,
                "s3_key": s3_key
            }
            
            pdf_result = _invoke_lambda_tool(function_name, payload)
            if "error" not in pdf_result:
                pdf_content = pdf_result.get("extracted_text", "")
                tool_calls_executed += 1
            else:
                # Fallback: try to read document directly from S3
                try:
                    obj = s3_client.get_object(Bucket=INSPECTION_BUCKET, Key=s3_key)
                    pdf_content = f"Document: {s3_key}\nNote: PDF parsing tool unavailable, using document metadata for analysis."
                except Exception as e:
                    pdf_content = f"Document: {s3_key}\nNote: Could not extract content. Error: {str(e)}"
        
        except Exception as e:
            pdf_content = f"Document: {s3_key}\nNote: PDF extraction failed: {str(e)}"
        
        # Perform real Bedrock analysis
        analysis_result = analyzer.analyze_document(pdf_content, s3_key)
        
        # Generate report key
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_filename = os.path.splitext(os.path.basename(s3_key))[0]
        report_key = f"reports/{timestamp}_{base_filename}.json"
        
        # Enhanced report data with real analysis
        report_data = {
            **analysis_result,  # Include all Bedrock analysis results
            "source_document": s3_key,
            "processing_timestamp": datetime.now().isoformat(),
            "model_id": analyzer.model_id,
            "tool_calls_executed": tool_calls_executed,
            "analysis_method": "aws_bedrock_professional"
        }
        
        # Save comprehensive report to S3
        s3_client.put_object(
            Bucket=REPORTS_BUCKET,
            Key=report_key,
            Body=json.dumps(report_data, indent=2).encode("utf-8"),
            ContentType="application/json"
        )
        
        # Create summary for API response
        summary = analysis_result.get("summary", {})
        findings_count = summary.get("total_findings", 0)
        critical_count = summary.get("critical_count", 0)
        
        summary_text = f"Analysis completed: {findings_count} findings identified"
        if critical_count > 0:
            summary_text += f" ({critical_count} critical)"
        
        return {
            "report_key": report_key,
            "summary": summary_text,
            "tool_calls_executed": tool_calls_executed,
            "status": "completed",
            "findings_summary": {
                "total": findings_count,
                "critical": critical_count,
                "high": summary.get("high_count", 0),
                "medium": summary.get("medium_count", 0),
                "low": summary.get("low_count", 0)
            },
            "processing_time_seconds": 0.0  # Will be calculated by API
        }
        
    except Exception as e:
        error_msg = f"Real Bedrock analysis failed: {str(e)}"
        print(error_msg)
        return {
            "error": error_msg,
            "status": "failed"
        }

def run_agent_for_pdf(s3_key: str) -> Dict[str, Any]:
    """
    High-level orchestration: parse PDF → classify findings → create tickets → generate report
    """
    try:
        # Initial user message requesting processing
        schema_text = json.dumps(CLASSIFICATION_SCHEMA, indent=2)
        
        messages = [
            {
                "role": "user", 
                "content": [{
                    "text": f"""Process the inspection report at s3://{INSPECTION_BUCKET}/{s3_key}.
                    
                    Please:
                    1. Parse the PDF to extract structured findings
                    2. Classify each finding as NI or NC with severity scoring
                    3. For HIGH/CRITICAL findings, create maintenance tickets
                    4. Return results according to this JSON schema:
                    
                    {schema_text}"""
                }]
            }
        ]
        
        # First call to model
        response = _converse_with_tools(messages, TOOLS)
        
        # Extract tool calls from response
        tool_calls = []
        assistant_content = []
        
        for output in response.get("output", {}).get("message", {}).get("content", []):
            if "toolUse" in output:
                tool_calls.append(output["toolUse"])
            elif "text" in output:
                assistant_content.append(output)
        
        # Add assistant response to conversation
        if assistant_content or tool_calls:
            messages.append({
                "role": "assistant",
                "content": assistant_content + [{"toolUse": call} for call in tool_calls]
            })
        
        # Execute tool calls if any
        if tool_calls:
            tool_results = _execute_tool_calls(tool_calls)
            
            # Add tool results to conversation
            messages.append({
                "role": "user",
                "content": tool_results
            })
            
            # Get final response from model
            final_response = _converse_with_tools(messages, TOOLS)
            final_content = final_response.get("output", {}).get("message", {}).get("content", [])
            final_text = "".join(item.get("text", "") for item in final_content if "text" in item)
        else:
            final_text = "".join(item.get("text", "") for item in assistant_content if "text" in item)
        
        # Save final report to S3
        report_key = f"reports/{datetime.now().strftime('%Y%m%d_%H%M%S')}_{os.path.basename(s3_key)}.json"
        report_data = {
            "source_document": s3_key,
            "processing_timestamp": datetime.now().isoformat(),
            "model_id": MODEL_ID,
            "report_text": final_text,
            "tool_calls_executed": len(tool_calls),
            "conversation_messages": len(messages)
        }
        
        s3_client.put_object(
            Bucket=REPORTS_BUCKET,
            Key=report_key,
            Body=json.dumps(report_data, indent=2).encode("utf-8"),
            ContentType="application/json"
        )
        
        return {
            "report_key": report_key,
            "summary": final_text,
            "tool_calls_executed": len(tool_calls),
            "status": "completed"
        }
        
    except Exception as e:
        error_msg = f"Agent execution failed: {str(e)}"
        print(error_msg)
        return {
            "error": error_msg,
            "status": "failed"
        }

def run_agent_with_agentcore(s3_key: str) -> Dict[str, Any]:
    """
    Alternative implementation using AgentCore SDK when available
    This is a placeholder for when the SDK is fully integrated
    """
    # TODO: Implement AgentCore Runtime integration
    # runtime = AgentRuntime(
    #     model_id=MODEL_ID,
    #     system_prompt=SYSTEM_PROMPT,
    #     tools=TOOLS
    # )
    # return runtime.execute(f"Process {s3_key}")
    
    # Fallback to direct implementation
    return run_agent_for_pdf(s3_key)

# Memory store placeholder for AgentCore integration
class MemoryStore:
    """Placeholder for AgentCore memory integration"""
    
    def __init__(self):
        self.conversations = {}
    
    def store_conversation(self, session_id: str, messages: List[Dict[str, Any]]):
        """Store conversation history"""
        self.conversations[session_id] = messages
    
    def retrieve_conversation(self, session_id: str) -> List[Dict[str, Any]]:
        """Retrieve conversation history"""
        return self.conversations.get(session_id, [])

# Export main functions
__all__ = ["run_agent_for_pdf", "run_agent_with_agentcore", "run_agent_with_real_bedrock", "MemoryStore"]
