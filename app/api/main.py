# Real AWS services configuration - no more demo mode
import os
print("🚀 Starting Corrosion Inspection Agent with REAL AWS SERVICES")
os.environ.setdefault('USE_REAL_AWS', 'true')
os.environ.setdefault('USE_VISION_PROCESSING', 'true')
os.environ.setdefault('USE_RAG_ANALYSIS', 'true')

import json
import boto3
import logging
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import real AWS services and processors
from app.config.aws_config import aws_config, get_aws_health_check
from app.services.vision_document_processor import create_vision_processor
from app.services.chatbot_service import create_chatbot
from app.services.enhanced_report_generator import create_enhanced_report_generator
from app.agent.run_agent import run_agent_for_pdf, run_agent_with_real_bedrock
from app.agent.bedrock_client import create_bedrock_analyzer

# Initialize FastAPI app
app = FastAPI(
    title="Corrosion Inspection Agent API",
    description="Autonomous corrosion inspection analysis using AWS Bedrock and AgentCore",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Real AWS Configuration and Clients
AWS_REGION = aws_config.region
INSPECTION_BUCKET = aws_config.inspection_bucket
REPORTS_BUCKET = aws_config.reports_bucket

# Initialize real AWS clients and processors
s3_client = aws_config.s3_client
vision_processor = create_vision_processor()
bedrock_analyzer = create_bedrock_analyzer()
chatbot = create_chatbot()
report_generator = create_enhanced_report_generator()

# Pydantic models
class UploadResponse(BaseModel):
    bucket: str
    key: str
    file_size: int
    upload_timestamp: str
    message: str

class AgentRunRequest(BaseModel):
    s3_key: str
    session_id: Optional[str] = None

class AgentRunResponse(BaseModel):
    report_key: str
    summary: str
    tool_calls_executed: int
    status: str
    processing_time_seconds: Optional[float] = None

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    aws_region: str
    buckets: Dict[str, bool]

class ChatRequest(BaseModel):
    message: str
    report_key: Optional[str] = None
    context_type: str = "general"

class ChatResponse(BaseModel):
    response: str
    context_type: str
    timestamp: str
    insights: Dict[str, Any]
    conversation_length: int

class SummarizeRequest(BaseModel):
    report_key: str

class SummarizeResponse(BaseModel):
    summary: Dict[str, Any]
    executive_insights: Dict[str, Any]
    business_impact: Dict[str, Any]

class EnhancedReportRequest(BaseModel):
    s3_key: str
    include_chatbot_summary: bool = True

class EnhancedReportResponse(BaseModel):
    report_key: str
    report_statistics: Dict[str, Any]
    processing_summary: Dict[str, Any]

# In-memory storage for demo (use Redis/DynamoDB in production)
processing_jobs = {}

def run_vision_rag_analysis(s3_key: str) -> Dict[str, Any]:
    """
    Run comprehensive vision + RAG analysis on uploaded document
    Uses real AWS services: Textract, Bedrock Vision, and professional analysis engines
    """
    try:
        logger.info(f"🔍 Starting Vision+RAG analysis for {s3_key}")
        
        # Process document with vision capabilities
        document_analysis = vision_processor.process_document(INSPECTION_BUCKET, s3_key)
        
        if "error" in document_analysis:
            return {
                "error": f"Document processing failed: {document_analysis['error']}",
                "status": "failed"
            }
        
        # Create structured report from vision analysis
        structured_report = vision_processor.create_structured_report(document_analysis)
        
        # Enhance with professional corrosion analysis using Bedrock
        professional_analysis = bedrock_analyzer.analyze_document(
            document_content=document_analysis.get("text_content", {}).get("full_text", ""),
            document_name=os.path.basename(s3_key)
        )
        
        # Generate comprehensive report using enhanced generator
        comprehensive_report = report_generator.generate_comprehensive_report(
            vision_analysis=document_analysis.get("image_analysis", {}),
            bedrock_analysis=professional_analysis,
            document_metadata=document_analysis.get("document_metadata", {}),
            chatbot_summary=None  # Will be added in separate endpoint
        )
        
        # Generate report key
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_filename = os.path.splitext(os.path.basename(s3_key))[0]
        report_key = f"reports/{timestamp}_{base_filename}.json"
        
        # Save comprehensive report to S3
        try:
            s3_client.put_object(
                Bucket=REPORTS_BUCKET,
                Key=report_key,
                Body=json.dumps(comprehensive_report, indent=2, default=str).encode('utf-8'),
                ContentType='application/json'
            )
            logger.info(f"✅ Report saved: s3://{REPORTS_BUCKET}/{report_key}")
        except Exception as e:
            logger.error(f"Failed to save report: {e}")
            return {
                "error": f"Failed to save report: {str(e)}",
                "status": "failed"
            }
        
        # Extract summary for API response from comprehensive report
        report_stats = comprehensive_report.get("report_statistics", {})
        findings_matrix = comprehensive_report.get("detailed_findings", {}).get("comprehensive_findings_matrix", [])
        
        total_findings = report_stats.get("total_findings", 0)
        critical_count = report_stats.get("critical_findings", 0)
        images_processed = report_stats.get("images_processed", 0)
        
        summary_text = f"Enhanced multi-agent analysis completed: {total_findings} findings, {images_processed} images processed, {critical_count} critical issues identified"
        
        return {
            "report_key": report_key,
            "summary": summary_text,
            "tool_calls_executed": 3,  # Textract + Vision + Bedrock
            "status": "completed",
            "findings_summary": {
                "total": total_findings,
                "critical": critical_count,
                "images_processed": images_processed,
                "corrosion_images": comprehensive_report.get("image_analysis_section", {}).get("image_gallery", {}).get("total_images", 0),
                "analysis_completeness": comprehensive_report.get("quality_metrics", {}).get("analysis_completeness", {}).get("overall_completeness", "COMPLETE")
            },
            "analysis_method": "enhanced_multi_agent_platform",
            "aws_services_used": ["textract", "bedrock_vision", "bedrock_runtime", "s3"],
            "report_statistics": report_stats
        }
        
    except Exception as e:
        error_msg = f"Vision+RAG analysis failed: {str(e)}"
        logger.error(error_msg)
        return {
            "error": error_msg,
            "status": "failed"
        }

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Corrosion Inspection Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/debug-analysis-path")
async def debug_analysis_path():
    """Debug endpoint to check which analysis path will be used"""
    use_real_aws = os.getenv("USE_REAL_AWS", "true").lower() == "true"
    use_vision_processing = os.getenv("USE_VISION_PROCESSING", "true").lower() == "true"
    use_real_bedrock = os.getenv("USE_REAL_BEDROCK", "false").lower() == "true"
    
    if use_real_aws and use_vision_processing:
        analysis_path = "vision_rag_bedrock"
    elif use_real_bedrock:
        analysis_path = "real_bedrock_only"
    else:
        analysis_path = "fallback_basic"
    
    return {
        "USE_REAL_AWS_env": os.getenv("USE_REAL_AWS", "not_set"),
        "USE_VISION_PROCESSING_env": os.getenv("USE_VISION_PROCESSING", "not_set"),
        "USE_REAL_BEDROCK_env": os.getenv("USE_REAL_BEDROCK", "not_set"),
        "use_real_aws_parsed": use_real_aws,
        "use_vision_processing_parsed": use_vision_processing,
        "use_real_bedrock_parsed": use_real_bedrock,
        "selected_analysis_path": analysis_path,
        "aws_services_enabled": ["textract", "bedrock_vision", "bedrock_runtime", "s3"] if use_real_aws else []
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Comprehensive health check for real AWS services"""
    
    # Get comprehensive AWS health check
    aws_health = get_aws_health_check()
    
    # Extract bucket status
    s3_services = aws_health.get('services', {}).get('s3', {})
    bucket_status = {}
    
    for bucket_var, bucket_info in s3_services.items():
        bucket_status[bucket_var] = bucket_info.get('status') in ['accessible', 'created']
    
    # Overall health status
    overall_status = aws_health.get('status', 'unknown')
    
    return HealthResponse(
        status=overall_status,
        timestamp=datetime.now().isoformat(),
        version="2.0.0-real-aws",
        aws_region=AWS_REGION,
        buckets=bucket_status
    )

@app.post("/upload", response_model=UploadResponse)
async def upload_inspection_file(file: UploadFile = File(...)):
    """
    Upload inspection PDF to S3
    
    - **file**: PDF file containing inspection report
    
    Returns S3 location information for processing
    """
    
    # Validate file type
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )
    
    # Validate file size (50MB limit)
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    file_content = await file.read()
    
    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File too large. Maximum size is 50MB"
        )
    
    try:
        # Generate unique key
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_id = str(uuid.uuid4())[:8]
        key = f"uploads/{timestamp}_{unique_id}_{file.filename}"
        
        # Upload to S3
        s3_client.put_object(
            Bucket=INSPECTION_BUCKET,
            Key=key,
            Body=file_content,
            ContentType="application/pdf",
            Metadata={
                "original_filename": file.filename,
                "upload_timestamp": datetime.now().isoformat(),
                "file_size": str(len(file_content))
            }
        )
        
        return UploadResponse(
            bucket=INSPECTION_BUCKET,
            key=key,
            file_size=len(file_content),
            upload_timestamp=datetime.now().isoformat(),
            message=f"File uploaded successfully as {key}"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Upload failed: {str(e)}"
        )

@app.post("/run", response_model=AgentRunResponse)
async def run_agent(request: AgentRunRequest, background_tasks: BackgroundTasks):
    """
    Run corrosion inspection agent on uploaded PDF
    
    - **s3_key**: S3 key of the uploaded PDF file
    - **session_id**: Optional session ID for tracking
    
    Returns analysis results and report location
    """
    
    try:
        # Validate S3 key exists
        try:
            s3_client.head_object(Bucket=INSPECTION_BUCKET, Key=request.s3_key)
        except Exception:
            raise HTTPException(
                status_code=404,
                detail=f"File not found: s3://{INSPECTION_BUCKET}/{request.s3_key}"
            )
        
        # Record start time
        start_time = datetime.now()
        
        # Generate job ID for tracking
        job_id = str(uuid.uuid4())
        processing_jobs[job_id] = {
            "status": "processing",
            "start_time": start_time.isoformat(),
            "s3_key": request.s3_key,
            "session_id": request.session_id
        }
        
        print(f"Starting agent processing for {request.s3_key} (job: {job_id})")
        
        # Choose analysis method - prioritize vision+RAG for comprehensive analysis
        use_real_aws = os.getenv("USE_REAL_AWS", "true").lower() == "true"
        use_vision_processing = os.getenv("USE_VISION_PROCESSING", "true").lower() == "true"
        use_real_bedrock = os.getenv("USE_REAL_BEDROCK", "false").lower() == "true"
        
        if use_real_aws and use_vision_processing:
            logger.info(f"🔍 Using Vision+RAG analysis with real AWS services")
            result = run_vision_rag_analysis(request.s3_key)
        elif use_real_bedrock:
            logger.info(f"🧠 Using real AWS Bedrock for analysis")
            result = run_agent_with_real_bedrock(request.s3_key)
        else:
            logger.info(f"🎭 Fallback to basic analysis")
            result = run_agent_for_pdf(request.s3_key)
        
        # Calculate processing time
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        # Update job status
        processing_jobs[job_id].update({
            "status": "completed",
            "end_time": end_time.isoformat(),
            "processing_time": processing_time,
            "result": result
        })
        
        if "error" in result:
            raise HTTPException(
                status_code=500,
                detail=result["error"]
            )
        
        return AgentRunResponse(
            report_key=result["report_key"],
            summary=result["summary"],
            tool_calls_executed=result.get("tool_calls_executed", 0),
            status=result["status"],
            processing_time_seconds=processing_time
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        # Handle unexpected errors
        raise HTTPException(
            status_code=500,
            detail=f"Agent execution failed: {str(e)}"
        )

@app.get("/jobs/{job_id}")
async def get_job_status(job_id: str):
    """Get status of a processing job"""
    
    if job_id not in processing_jobs:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )
    
    return processing_jobs[job_id]

@app.post("/run-bedrock", response_model=AgentRunResponse)
async def run_agent_bedrock(request: AgentRunRequest, background_tasks: BackgroundTasks):
    """
    Run corrosion inspection agent using REAL AWS Bedrock (Professional Analysis)
    
    - **s3_key**: S3 key of the uploaded PDF file
    - **session_id**: Optional session ID for tracking
    
    Returns professional corrosion analysis using industry-standard AI models
    """
    
    try:
        # Validate S3 key exists
        try:
            s3_client.head_object(Bucket=INSPECTION_BUCKET, Key=request.s3_key)
        except Exception:
            raise HTTPException(
                status_code=404,
                detail=f"File not found: s3://{INSPECTION_BUCKET}/{request.s3_key}"
            )
        
        # Record start time
        start_time = datetime.now()
        
        # Generate job ID for tracking
        job_id = str(uuid.uuid4())
        processing_jobs[job_id] = {
            "status": "processing",
            "start_time": start_time.isoformat(),
            "s3_key": request.s3_key,
            "session_id": request.session_id,
            "analysis_type": "real_bedrock"
        }
        
        print(f"🧠 Starting REAL Bedrock analysis for {request.s3_key} (job: {job_id})")
        
        # Run the agent with real Bedrock
        result = run_agent_with_real_bedrock(request.s3_key)
        
        # Calculate processing time
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        # Update job status
        processing_jobs[job_id].update({
            "status": "completed",
            "end_time": end_time.isoformat(),
            "processing_time": processing_time,
            "result": result
        })
        
        # Add processing time to result
        result["processing_time_seconds"] = processing_time
        
        return AgentRunResponse(**result)
        
    except Exception as e:
        # Update job status on error
        if 'job_id' in locals() and job_id in processing_jobs:
            processing_jobs[job_id].update({
                "status": "failed",
                "error": str(e),
                "end_time": datetime.now().isoformat()
            })
        
        raise HTTPException(
            status_code=500,
            detail=f"Bedrock analysis failed: {str(e)}"
        )

@app.get("/reports/{report_key:path}")
async def get_report(report_key: str):
    """Retrieve a generated report from S3"""
    
    try:
        # Ensure the key starts with 'reports/' for S3 storage
        s3_key = report_key if report_key.startswith('reports/') else f"reports/{report_key}"
        
        response = s3_client.get_object(
            Bucket=REPORTS_BUCKET,
            Key=s3_key
        )
        
        report_data = json.loads(response['Body'].read().decode('utf-8'))
        
        return JSONResponse(content=report_data)
        
    except Exception as e:
        raise HTTPException(
            status_code=404,
            detail=f"Report not found: {str(e)}"
        )

@app.get("/reports")
async def list_reports(limit: int = 10, prefix: str = "reports/"):
    """List available reports"""
    
    try:
        response = s3_client.list_objects_v2(
            Bucket=REPORTS_BUCKET,
            Prefix=prefix,
            MaxKeys=limit
        )
        
        reports = []
        for obj in response.get('Contents', []):
            reports.append({
                "key": obj['Key'],
                "last_modified": obj['LastModified'].isoformat(),
                "size": obj['Size']
            })
        
        return {
            "reports": reports,
            "total": len(reports),
            "bucket": REPORTS_BUCKET
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list reports: {str(e)}"
        )

@app.delete("/reports/{report_key}")
async def delete_report(report_key: str):
    """Delete a report from S3"""
    
    try:
        s3_client.delete_object(
            Bucket=REPORTS_BUCKET,
            Key=report_key
        )
        
        return {"message": f"Report {report_key} deleted successfully"}
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete report: {str(e)}"
        )

@app.post("/chat", response_model=ChatResponse)
async def chat_with_agent(request: ChatRequest):
    """
    Chat with the intelligent corrosion inspection agent
    
    - **message**: User's question or request
    - **report_key**: Optional report to provide context
    - **context_type**: Type of conversation (general, report_summary, finding_detail)
    
    Returns natural language response with insights
    """
    
    try:
        # Load report data if provided
        report_data = None
        if request.report_key:
            try:
                s3_key = request.report_key if request.report_key.startswith('reports/') else f"reports/{request.report_key}"
                response = s3_client.get_object(Bucket=REPORTS_BUCKET, Key=s3_key)
                report_data = json.loads(response['Body'].read().decode('utf-8'))
            except Exception as e:
                logger.warning(f"Could not load report {request.report_key}: {e}")
        
        # Generate chatbot response
        chat_response = chatbot.chat(
            user_message=request.message,
            report_data=report_data,
            context_type=request.context_type
        )
        
        return ChatResponse(
            response=chat_response.get("response", ""),
            context_type=chat_response.get("context_type", "general"),
            timestamp=chat_response.get("timestamp", datetime.now().isoformat()),
            insights=chat_response.get("insights", {}),
            conversation_length=chat_response.get("conversation_length", 0)
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Chat service error: {str(e)}"
        )

@app.post("/summarize", response_model=SummarizeResponse)
async def summarize_findings(request: SummarizeRequest):
    """
    Generate intelligent natural language summary of inspection findings
    
    - **report_key**: Key of the report to summarize
    
    Returns comprehensive natural language summary with executive insights
    """
    
    try:
        # Load report data
        s3_key = request.report_key if request.report_key.startswith('reports/') else f"reports/{request.report_key}"
        response = s3_client.get_object(Bucket=REPORTS_BUCKET, Key=s3_key)
        report_data = json.loads(response['Body'].read().decode('utf-8'))
        
        # Generate intelligent summary
        summary_response = chatbot.summarize_findings(report_data)
        
        return SummarizeResponse(
            summary=summary_response,
            executive_insights=summary_response.get('executive_insights', {}),
            business_impact=summary_response.get('business_impact', {})
        )
        
    except Exception as e:
        if "NoSuchKey" in str(e):
            raise HTTPException(
                status_code=404,
                detail=f"Report not found: {request.report_key}"
            )
        raise HTTPException(
            status_code=500,
            detail=f"Summarization failed: {str(e)}"
        )

@app.post("/enhanced-report", response_model=EnhancedReportResponse)
async def generate_enhanced_report(request: EnhancedReportRequest):
    """
    Generate enhanced comprehensive report with full multi-agent analysis
    
    - **s3_key**: S3 key of the uploaded document
    - **include_chatbot_summary**: Whether to include natural language summary
    
    Returns comprehensive structured report with full content preservation
    """
    
    try:
        # Validate S3 key exists
        try:
            s3_client.head_object(Bucket=INSPECTION_BUCKET, Key=request.s3_key)
        except Exception:
            raise HTTPException(
                status_code=404,
                detail=f"File not found: s3://{INSPECTION_BUCKET}/{request.s3_key}"
            )
        
        logger.info(f"🚀 Starting enhanced report generation for {request.s3_key}")
        
        # Run comprehensive analysis
        document_analysis = vision_processor.process_document(INSPECTION_BUCKET, request.s3_key)
        
        if "error" in document_analysis:
            raise HTTPException(
                status_code=500,
                detail=f"Document processing failed: {document_analysis['error']}"
            )
        
        # Professional analysis
        professional_analysis = bedrock_analyzer.analyze_document(
            document_content=document_analysis.get("text_content", {}).get("full_text", ""),
            document_name=os.path.basename(request.s3_key)
        )
        
        # Generate chatbot summary if requested
        chatbot_summary = None
        if request.include_chatbot_summary:
            try:
                temp_report = {
                    "findings": professional_analysis.get("findings", []),
                    "summary": professional_analysis.get("summary", {}),
                    "inspection_metadata": professional_analysis.get("inspection_metadata", {})
                }
                chatbot_summary = chatbot.summarize_findings(temp_report)
            except Exception as e:
                logger.warning(f"Chatbot summary failed: {e}")
        
        # Generate comprehensive report
        comprehensive_report = report_generator.generate_comprehensive_report(
            vision_analysis=document_analysis.get("image_analysis", {}),
            bedrock_analysis=professional_analysis,
            document_metadata=document_analysis.get("document_metadata", {}),
            chatbot_summary=chatbot_summary
        )
        
        # Save enhanced report
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_filename = os.path.splitext(os.path.basename(request.s3_key))[0]
        report_key = f"reports/enhanced_{timestamp}_{base_filename}.json"
        
        s3_client.put_object(
            Bucket=REPORTS_BUCKET,
            Key=report_key,
            Body=json.dumps(comprehensive_report, indent=2, default=str).encode('utf-8'),
            ContentType='application/json'
        )
        
        logger.info(f"✅ Enhanced report generated: {report_key}")
        
        return EnhancedReportResponse(
            report_key=report_key,
            report_statistics=comprehensive_report.get("report_statistics", {}),
            processing_summary={
                "analysis_method": "enhanced_multi_agent_platform",
                "chatbot_summary_included": chatbot_summary is not None,
                "total_sections": len(comprehensive_report.get("structured_sections", {})),
                "quality_score": comprehensive_report.get("quality_metrics", {}).get("analysis_completeness", {}).get("overall_completeness", "COMPLETE")
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Enhanced report generation failed: {str(e)}"
        )

@app.get("/chat/conversation-summary")
async def get_conversation_summary():
    """Get summary of current chatbot conversation"""
    return chatbot.get_conversation_summary()

@app.delete("/chat/clear")
async def clear_conversation():
    """Clear chatbot conversation history"""
    chatbot.clear_conversation()
    return {"message": "Conversation history cleared"}

# Optional: Add authentication middleware for production
# @app.middleware("http")
# async def authenticate_request(request: Request, call_next):
#     # Add JWT/Cognito authentication logic here
#     response = await call_next(request)
#     return response

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
