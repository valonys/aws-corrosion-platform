"""
Demo mode runner for Corrosion Inspection Agent
Runs without AWS dependencies for local demonstration
"""

import os
import json
import time
from datetime import datetime
from typing import Dict, Any

# Mock AWS services for demo
class MockS3:
    def __init__(self):
        self.objects = {}
        self.buckets = set()
    
    def head_bucket(self, Bucket, **kwargs):
        """Mock head_bucket for health checks"""
        self.buckets.add(Bucket)
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}
    
    def head_object(self, Bucket, Key, **kwargs):
        """Mock head_object to check if object exists"""
        key_path = f"{Bucket}/{Key}"
        if key_path in self.objects:
            return {"ResponseMetadata": {"HTTPStatusCode": 200}}
        else:
            # Create a mock object for demo
            self.objects[key_path] = b"Mock PDF content"
            return {"ResponseMetadata": {"HTTPStatusCode": 200}}
    
    def put_object(self, Bucket, Key, Body, **kwargs):
        self.objects[f"{Bucket}/{Key}"] = Body
        self.buckets.add(Bucket)
        return {"ETag": "mock-etag"}
    
    def get_object(self, Bucket, Key):
        key_path = f"{Bucket}/{Key}"
        
        # Check if we have a real stored object first
        if key_path in self.objects:
            return {"Body": MockBody(self.objects[key_path])}
        
        # If it's a report request and we don't have a stored report, generate a mock report
        if Key.startswith('reports/') and Key.endswith('.json'):
            # Generate mock corrosion inspection report
            mock_report = {
                "report_id": Key.split('/')[-1].replace('.json', ''),
                "generated_at": datetime.now().isoformat(),
                "inspection_metadata": {
                    "report_id": "DEMO-001",
                    "inspection_date": datetime.now().strftime("%Y-%m-%d"),
                    "inspector": "Demo Agent",
                    "asset_type": "pipeline",
                    "location": "Demo Facility"
                },
                "findings": [
                    {
                        "component": "Pump A12",
                        "location": "Deck 3, Port Side",
                        "classification": "NI",
                        "defect_type": "pitting",
                        "measurements": {
                            "depth_mm": 6.2,
                            "wall_thickness_mm": 8.5,
                            "area_cm2": 15.3
                        },
                        "severity": "CRITICAL",
                        "recommendation": "Immediate shutdown and patch repair required",
                        "rationale": "Severe pitting with >50% wall loss poses safety risk"
                    },
                    {
                        "component": "Valve B7",
                        "location": "Main Line, Station 2",
                        "classification": "NC",
                        "defect_type": "surface_corrosion",
                        "measurements": {
                            "depth_mm": 0.8,
                            "wall_thickness_mm": 12.0,
                            "area_cm2": 3.2
                        },
                        "severity": "LOW",
                        "recommendation": "Monitor during next scheduled inspection",
                        "rationale": "Minimal surface corrosion within acceptable limits"
                    }
                ],
                "summary": {
                    "total_findings": 2,
                    "ni_count": 1,
                    "nc_count": 1,
                    "critical_count": 1,
                    "high_count": 0,
                    "medium_count": 0,
                    "low_count": 1,
                    "overall_asset_condition": "critical",
                    "next_inspection_recommended": "Immediate repair required for critical findings",
                    "recommendations": [
                        "Immediate attention required for Pump A12",
                        "Continue routine monitoring for Valve B7",
                        "Schedule follow-up inspection after repairs"
                    ]
                },
                "agent_metadata": {
                    "processing_time_seconds": 0.001,
                    "model_used": "amazon.nova-micro-v1:0",
                    "tool_calls": 2,
                    "confidence_score": 0.95
                }
            }
            content = json.dumps(mock_report, indent=2).encode()
            return {"Body": MockBody(content)}
        
        # For other objects, return mock content
        content = self.objects.get(key_path, b"Mock PDF content")
        return {"Body": MockBody(content)}
    
    def list_objects_v2(self, Bucket, **kwargs):
        """Mock list_objects_v2 for listing reports"""
        prefix = kwargs.get('Prefix', '')
        max_keys = kwargs.get('MaxKeys', 1000)
        
        # Create some mock objects
        contents = []
        for i in range(min(3, max_keys)):  # Mock 3 reports
            key = f"{prefix}demo_report_{i+1}.json"
            contents.append({
                'Key': key,
                'LastModified': datetime.now(),
                'Size': 1024
            })
        
        return {
            'Contents': contents,
            'KeyCount': len(contents),
            'IsTruncated': False
        }
    
    def delete_object(self, Bucket, Key, **kwargs):
        """Mock delete_object"""
        key_path = f"{Bucket}/{Key}"
        self.objects.pop(key_path, None)
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

class MockBody:
    def __init__(self, content):
        self.content = content if isinstance(content, bytes) else content.encode()
    
    def read(self):
        return self.content

class MockBedrockRuntime:
    def converse(self, **kwargs):
        # Mock Bedrock response with tool calls
        return {
            "output": {
                "message": {
                    "content": [
                        {
                            "toolUse": {
                                "toolUseId": "mock-tool-use-1",
                                "name": "parse_pdf_tool",
                                "input": {"s3_key": "test.pdf"}
                            }
                        }
                    ]
                }
            }
        }

class MockLambdaClient:
    def invoke(self, **kwargs):
        function_name = kwargs.get("FunctionName", "")
        payload = json.loads(kwargs.get("Payload", "{}"))
        
        if "ParsePdfTool" in function_name:
            # Mock PDF parsing result
            result = {
                "statusCode": 200,
                "findings": {
                    "inspection_metadata": {
                        "report_id": "DEMO-001",
                        "inspection_date": datetime.now().strftime("%Y-%m-%d"),
                        "inspector": "Demo Agent",
                        "asset_type": "pipeline"
                    },
                    "findings": [
                        {
                            "component": "Pump A12",
                            "location": "Deck 3, Port Side",
                            "classification": "NI",
                            "defect_type": "pitting",
                            "measurements": {
                                "depth_mm": 6.2,
                                "wall_thickness_mm": 8.5,
                                "area_cm2": 15.3
                            },
                            "severity": "CRITICAL",
                            "recommendation": "Immediate shutdown and patch repair required",
                            "rationale": "Severe pitting with >50% wall loss poses safety risk"
                        }
                    ],
                    "summary": {
                        "total_findings": 1,
                        "ni_count": 1,
                        "nc_count": 0,
                        "critical_count": 1,
                        "high_count": 0,
                        "overall_asset_condition": "critical",
                        "next_inspection_recommended": "Immediate repair required"
                    }
                }
            }
        elif "TicketingTool" in function_name:
            # Mock ticketing result
            result = {
                "statusCode": 200,
                "ticket_id": f"COR-{datetime.now().strftime('%Y%m%d%H%M%S')}-DEMO",
                "status": "created",
                "message": f"Demo ticket created for {payload.get('component', 'Unknown Component')}"
            }
        else:
            result = {"statusCode": 200, "message": "Mock function executed"}
        
        return {"Payload": MockBody(json.dumps(result))}

# Patch boto3 clients for demo mode
def setup_demo_mode():
    """Setup mock AWS clients for demo mode"""
    import boto3
    
    # Replace boto3 clients with mocks
    original_client = boto3.client
    
    def mock_client(service_name, **kwargs):
        if service_name == "s3":
            return MockS3()
        elif service_name == "bedrock-runtime":
            return MockBedrockRuntime()
        elif service_name == "lambda":
            return MockLambdaClient()
        else:
            # Return original client for other services
            return original_client(service_name, **kwargs)
    
    boto3.client = mock_client
    print("🎭 Demo mode activated - using mock AWS services")

# Always run setup when module is imported
setup_demo_mode()

# Set demo environment variables
os.environ.update({
    "AWS_REGION": "us-east-1",
    "INSPECTION_BUCKET": "demo-inspections",
    "REPORTS_BUCKET": "demo-reports",
    "BEDROCK_MODEL_ID": "amazon.nova-micro-v1:0",
    "ALERT_SNS_TOPIC_ARN": "arn:aws:sns:us-east-1:123456789012:demo-alerts",
    "USE_HYBRID_ANALYSIS": "true",  # Enable professional analysis for uploaded documents
    "USE_REAL_BEDROCK": "false"
})

if __name__ == "__main__":
    
    print("🚀 Starting Corrosion Inspection Agent in Demo Mode")
    print("📋 Demo Configuration:")
    print(f"  Region: {os.environ['AWS_REGION']}")
    print(f"  Model: {os.environ['BEDROCK_MODEL_ID']}")
    print(f"  Mode: DEMO (Mock AWS Services)")
    print()
    
    # Import and run the app after setting up demo mode
    try:
        from app.agent.run_agent import run_agent_for_pdf
        
        # Test the agent with a demo file
        print("🧪 Testing agent with demo PDF...")
        result = run_agent_for_pdf("demo/test.pdf")
        print("✅ Agent test successful!")
        print(f"📄 Result: {json.dumps(result, indent=2)}")
        
    except Exception as e:
        print(f"⚠️  Agent test failed: {e}")
        print("This is expected without full AWS setup")
    
    print("\n🌐 Starting web services...")
    print("  FastAPI will be available at: http://localhost:8000")
    print("  Streamlit will be available at: http://localhost:8501")
    print("\n💡 Note: This is a demo mode with mock AWS services")
    print("   For full functionality, configure AWS credentials and resources")
