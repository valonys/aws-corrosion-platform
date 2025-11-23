"""
Production API Lambda handler
Serverless FastAPI implementation for corrosion analysis API
"""

import json
import os
import base64
from typing import Dict, Any, Optional

# Import FastAPI and related modules
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum

# Import our existing API
from app.api.main import app as fastapi_app

# Configure FastAPI for Lambda
fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create Lambda handler
handler = Mangum(fastapi_app, lifespan="off")

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler for API Gateway events
    
    Args:
        event: API Gateway event
        context: Lambda context
        
    Returns:
        API Gateway response
    """
    
    try:
        # Set environment variables for production
        os.environ.setdefault('USE_REAL_BEDROCK', 'true')
        os.environ.setdefault('AWS_REGION', os.getenv('AWS_REGION', 'us-east-1'))
        
        # Handle the request through Mangum
        response = handler(event, context)
        
        return response
        
    except Exception as e:
        # Return error response
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "*",
                "Access-Control-Allow-Headers": "*"
            },
            "body": json.dumps({
                "error": "Internal server error",
                "message": str(e)
            })
        }

# Export the handler
__all__ = ['lambda_handler', 'handler']
