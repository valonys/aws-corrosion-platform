"""
Real AWS Configuration for Corrosion Inspection Agent
Replaces demo mode with actual AWS services
"""

import os
import boto3
import logging
from typing import Dict, Any, Optional
from botocore.exceptions import ClientError, NoCredentialsError

logger = logging.getLogger(__name__)

class AWSConfig:
    """Real AWS configuration and client management"""
    
    def __init__(self):
        self.region = os.getenv('AWS_REGION', 'us-east-1')
        self.inspection_bucket = os.getenv('INSPECTION_BUCKET', 'corrosion-inspections-prod')
        self.reports_bucket = os.getenv('REPORTS_BUCKET', 'corrosion-reports-prod')
        self.bedrock_model_id = os.getenv('BEDROCK_MODEL_ID', 'amazon.nova-micro-v1:0')
        self.bedrock_vision_model = os.getenv('BEDROCK_VISION_MODEL', 'anthropic.claude-3-haiku-20240307-v1:0')
        
        # Initialize clients
        self._s3_client = None
        self._bedrock_client = None
        self._bedrock_runtime_client = None
        self._lambda_client = None
        self._textract_client = None
        
        logger.info(f"🚀 Initializing Real AWS Services in {self.region}")
    
    @property
    def s3_client(self):
        """Get S3 client with error handling"""
        if self._s3_client is None:
            try:
                self._s3_client = boto3.client('s3', region_name=self.region)
                logger.info("✅ S3 client initialized")
            except Exception as e:
                logger.error(f"❌ Failed to initialize S3 client: {e}")
                raise
        return self._s3_client
    
    @property
    def bedrock_client(self):
        """Get Bedrock client for model management"""
        if self._bedrock_client is None:
            try:
                self._bedrock_client = boto3.client('bedrock', region_name=self.region)
                logger.info("✅ Bedrock client initialized")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Bedrock client: {e}")
                raise
        return self._bedrock_client
    
    @property
    def bedrock_runtime_client(self):
        """Get Bedrock Runtime client for inference"""
        if self._bedrock_runtime_client is None:
            try:
                self._bedrock_runtime_client = boto3.client('bedrock-runtime', region_name=self.region)
                logger.info("✅ Bedrock Runtime client initialized")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Bedrock Runtime client: {e}")
                raise
        return self._bedrock_runtime_client
    
    @property
    def lambda_client(self):
        """Get Lambda client for tool invocation"""
        if self._lambda_client is None:
            try:
                self._lambda_client = boto3.client('lambda', region_name=self.region)
                logger.info("✅ Lambda client initialized")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Lambda client: {e}")
                raise
        return self._lambda_client
    
    @property
    def textract_client(self):
        """Get Textract client for document parsing"""
        if self._textract_client is None:
            try:
                self._textract_client = boto3.client('textract', region_name=self.region)
                logger.info("✅ Textract client initialized")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Textract client: {e}")
                raise
        return self._textract_client
    
    def verify_aws_credentials(self) -> Dict[str, Any]:
        """Verify AWS credentials and permissions"""
        try:
            sts_client = boto3.client('sts', region_name=self.region)
            identity = sts_client.get_caller_identity()
            
            return {
                'status': 'success',
                'account': identity.get('Account'),
                'arn': identity.get('Arn'),
                'user_id': identity.get('UserId')
            }
        except NoCredentialsError:
            return {
                'status': 'error',
                'error': 'No AWS credentials configured'
            }
        except ClientError as e:
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def verify_s3_access(self) -> Dict[str, Any]:
        """Verify S3 bucket access"""
        results = {}
        
        for bucket_name, bucket_var in [
            (self.inspection_bucket, 'INSPECTION_BUCKET'),
            (self.reports_bucket, 'REPORTS_BUCKET')
        ]:
            try:
                self.s3_client.head_bucket(Bucket=bucket_name)
                results[bucket_var] = {
                    'status': 'accessible',
                    'bucket': bucket_name
                }
            except ClientError as e:
                error_code = e.response['Error']['Code']
                if error_code == '404':
                    results[bucket_var] = {
                        'status': 'not_found',
                        'bucket': bucket_name,
                        'error': 'Bucket does not exist'
                    }
                elif error_code == '403':
                    results[bucket_var] = {
                        'status': 'no_access',
                        'bucket': bucket_name,
                        'error': 'Access denied'
                    }
                else:
                    results[bucket_var] = {
                        'status': 'error',
                        'bucket': bucket_name,
                        'error': str(e)
                    }
        
        return results
    
    def verify_bedrock_access(self) -> Dict[str, Any]:
        """Verify Bedrock model access"""
        try:
            # Test model access
            response = self.bedrock_runtime_client.converse(
                modelId=self.bedrock_model_id,
                messages=[{
                    'role': 'user',
                    'content': [{'text': 'Test connection'}]
                }],
                inferenceConfig={'maxTokens': 10}
            )
            
            return {
                'status': 'success',
                'model_id': self.bedrock_model_id,
                'vision_model': self.bedrock_vision_model
            }
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'AccessDeniedException':
                return {
                    'status': 'no_access',
                    'error': f'No access to model {self.bedrock_model_id}',
                    'solution': 'Enable model access in AWS Bedrock console'
                }
            else:
                return {
                    'status': 'error',
                    'error': str(e)
                }
    
    def create_buckets_if_needed(self) -> Dict[str, Any]:
        """Create S3 buckets if they don't exist"""
        results = {}
        
        for bucket_name, bucket_var in [
            (self.inspection_bucket, 'INSPECTION_BUCKET'),
            (self.reports_bucket, 'REPORTS_BUCKET')
        ]:
            try:
                # Check if bucket exists
                self.s3_client.head_bucket(Bucket=bucket_name)
                results[bucket_var] = {
                    'status': 'exists',
                    'bucket': bucket_name
                }
            except ClientError as e:
                if e.response['Error']['Code'] == '404':
                    # Bucket doesn't exist, create it
                    try:
                        if self.region == 'us-east-1':
                            self.s3_client.create_bucket(Bucket=bucket_name)
                        else:
                            self.s3_client.create_bucket(
                                Bucket=bucket_name,
                                CreateBucketConfiguration={'LocationConstraint': self.region}
                            )
                        
                        results[bucket_var] = {
                            'status': 'created',
                            'bucket': bucket_name
                        }
                        logger.info(f"✅ Created S3 bucket: {bucket_name}")
                    except ClientError as create_error:
                        results[bucket_var] = {
                            'status': 'creation_failed',
                            'bucket': bucket_name,
                            'error': str(create_error)
                        }
                else:
                    results[bucket_var] = {
                        'status': 'error',
                        'bucket': bucket_name,
                        'error': str(e)
                    }
        
        return results
    
    def health_check(self) -> Dict[str, Any]:
        """Comprehensive AWS services health check"""
        health_status = {
            'timestamp': os.environ.get('TIMESTAMP', 'unknown'),
            'region': self.region,
            'services': {}
        }
        
        # Check AWS credentials
        creds_check = self.verify_aws_credentials()
        health_status['services']['credentials'] = creds_check
        
        if creds_check['status'] == 'success':
            # Check S3 access
            s3_check = self.verify_s3_access()
            health_status['services']['s3'] = s3_check
            
            # Check Bedrock access
            bedrock_check = self.verify_bedrock_access()
            health_status['services']['bedrock'] = bedrock_check
            
            # Overall status
            all_success = (
                creds_check['status'] == 'success' and
                all(bucket['status'] in ['accessible', 'created'] for bucket in s3_check.values()) and
                bedrock_check['status'] == 'success'
            )
            
            health_status['status'] = 'healthy' if all_success else 'degraded'
        else:
            health_status['status'] = 'unhealthy'
        
        return health_status

# Global AWS configuration instance
aws_config = AWSConfig()

# Export clients for easy access
def get_s3_client():
    return aws_config.s3_client

def get_bedrock_runtime_client():
    return aws_config.bedrock_runtime_client

def get_lambda_client():
    return aws_config.lambda_client

def get_textract_client():
    return aws_config.textract_client

def get_aws_health_check():
    return aws_config.health_check()
