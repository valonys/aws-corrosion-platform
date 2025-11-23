#!/usr/bin/env bash
set -euo pipefail

# Deploy Lambda tools using AWS SAM
# This script builds and deploys the Lambda functions for the corrosion inspection agent

echo "🚀 Deploying Lambda tools for Corrosion Inspection Agent..."

# Check required environment variables
: "${AWS_REGION:?Environment variable AWS_REGION is required}"
: "${INSPECTION_BUCKET:?Environment variable INSPECTION_BUCKET is required}"
: "${REPORTS_BUCKET:?Environment variable REPORTS_BUCKET is required}"
: "${ALERT_SNS_TOPIC_ARN:?Environment variable ALERT_SNS_TOPIC_ARN is required}"

echo "Region: $AWS_REGION"
echo "Inspection bucket: $INSPECTION_BUCKET"
echo "Reports bucket: $REPORTS_BUCKET"
echo "SNS topic: $ALERT_SNS_TOPIC_ARN"

# Check if SAM CLI is installed
if ! command -v sam &> /dev/null; then
    echo "❌ AWS SAM CLI is not installed"
    echo "Please install it from: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html"
    exit 1
fi

# Check if AWS CLI is configured
if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo "❌ AWS CLI is not configured or credentials are invalid"
    echo "Please run: aws configure"
    exit 1
fi

# Function to validate bucket exists
validate_bucket() {
    local bucket_name=$1
    local purpose=$2
    
    echo "Validating bucket: $bucket_name ($purpose)"
    
    if aws s3api head-bucket --bucket "$bucket_name" 2>/dev/null; then
        echo "  ✅ Bucket $bucket_name exists and is accessible"
    else
        echo "  ❌ Bucket $bucket_name does not exist or is not accessible"
        echo "  Please run 'make create-buckets' first"
        exit 1
    fi
}

# Function to validate SNS topic exists
validate_sns_topic() {
    local topic_arn=$1
    
    echo "Validating SNS topic: $topic_arn"
    
    if aws sns get-topic-attributes --topic-arn "$topic_arn" > /dev/null 2>&1; then
        echo "  ✅ SNS topic exists and is accessible"
    else
        echo "  ❌ SNS topic does not exist or is not accessible"
        echo "  Please run 'make create-buckets' to create the SNS topic"
        exit 1
    fi
}

# Function to build and deploy SAM application
deploy_sam_app() {
    echo "📦 Building SAM application..."
    
    pushd infra > /dev/null
    
    # Build the application
    echo "  Building Lambda functions..."
    sam build --use-container
    
    if [ $? -ne 0 ]; then
        echo "❌ SAM build failed"
        exit 1
    fi
    
    echo "  ✅ Build completed successfully"
    
    # Deploy the application
    echo "🚀 Deploying SAM application..."
    
    sam deploy \
        --stack-name corrosion-agent-tools \
        --resolve-s3 \
        --capabilities CAPABILITY_NAMED_IAM \
        --parameter-overrides \
            InspectionBucketName="${INSPECTION_BUCKET}" \
            ReportsBucketName="${REPORTS_BUCKET}" \
            AlertTopicArn="${ALERT_SNS_TOPIC_ARN}" \
        --region "${AWS_REGION}" \
        --no-confirm-changeset \
        --no-fail-on-empty-changeset
    
    if [ $? -ne 0 ]; then
        echo "❌ SAM deployment failed"
        exit 1
    fi
    
    echo "  ✅ Deployment completed successfully"
    
    popd > /dev/null
}

# Function to get stack outputs
get_stack_outputs() {
    echo "📋 Retrieving stack outputs..."
    
    local stack_name="corrosion-agent-tools"
    
    # Get Lambda function ARNs
    local parse_pdf_arn
    local ticketing_arn
    local api_url
    
    parse_pdf_arn=$(aws cloudformation describe-stacks \
        --stack-name "$stack_name" \
        --query 'Stacks[0].Outputs[?OutputKey==`ParsePdfToolFnArn`].OutputValue' \
        --output text \
        --region "$AWS_REGION" 2>/dev/null || echo "")
    
    ticketing_arn=$(aws cloudformation describe-stacks \
        --stack-name "$stack_name" \
        --query 'Stacks[0].Outputs[?OutputKey==`TicketingToolFnArn`].OutputValue' \
        --output text \
        --region "$AWS_REGION" 2>/dev/null || echo "")
    
    api_url=$(aws cloudformation describe-stacks \
        --stack-name "$stack_name" \
        --query 'Stacks[0].Outputs[?OutputKey==`ApiUrl`].OutputValue' \
        --output text \
        --region "$AWS_REGION" 2>/dev/null || echo "")
    
    # Update .env file with function ARNs
    if [ -f ../.env ]; then
        echo "  Updating .env with Lambda function ARNs..."
        
        if [ -n "$parse_pdf_arn" ]; then
            if grep -q "PARSE_PDF_FUNCTION_ARN" ../.env; then
                sed -i.bak "s|PARSE_PDF_FUNCTION_ARN=.*|PARSE_PDF_FUNCTION_ARN=$parse_pdf_arn|" ../.env
            else
                echo "PARSE_PDF_FUNCTION_ARN=$parse_pdf_arn" >> ../.env
            fi
        fi
        
        if [ -n "$ticketing_arn" ]; then
            if grep -q "TICKETING_FUNCTION_ARN" ../.env; then
                sed -i.bak "s|TICKETING_FUNCTION_ARN=.*|TICKETING_FUNCTION_ARN=$ticketing_arn|" ../.env
            else
                echo "TICKETING_FUNCTION_ARN=$ticketing_arn" >> ../.env
            fi
        fi
        
        if [ -n "$api_url" ]; then
            if grep -q "API_GATEWAY_URL" ../.env; then
                sed -i.bak "s|API_GATEWAY_URL=.*|API_GATEWAY_URL=$api_url|" ../.env
            else
                echo "API_GATEWAY_URL=$api_url" >> ../.env
            fi
        fi
        
        # Clean up backup files
        rm -f ../.env.bak
        
        echo "  ✅ Environment variables updated"
    fi
    
    # Display summary
    echo ""
    echo "📋 Deployment Summary:"
    echo "  Stack Name: $stack_name"
    echo "  Parse PDF Function: ${parse_pdf_arn:-'Not found'}"
    echo "  Ticketing Function: ${ticketing_arn:-'Not found'}"
    echo "  API Gateway URL: ${api_url:-'Not deployed'}"
    echo "  Region: $AWS_REGION"
}

# Function to test Lambda functions
test_lambda_functions() {
    echo "🧪 Testing Lambda functions..."
    
    local stack_name="corrosion-agent-tools"
    
    # Get function names from CloudFormation
    local parse_pdf_function
    local ticketing_function
    
    parse_pdf_function=$(aws cloudformation describe-stack-resources \
        --stack-name "$stack_name" \
        --query 'StackResources[?ResourceType==`AWS::Lambda::Function` && LogicalResourceId==`ParsePdfToolFn`].PhysicalResourceId' \
        --output text \
        --region "$AWS_REGION" 2>/dev/null || echo "")
    
    ticketing_function=$(aws cloudformation describe-stack-resources \
        --stack-name "$stack_name" \
        --query 'StackResources[?ResourceType==`AWS::Lambda::Function` && LogicalResourceId==`TicketingToolFn`].PhysicalResourceId' \
        --output text \
        --region "$AWS_REGION" 2>/dev/null || echo "")
    
    # Test parse PDF function
    if [ -n "$parse_pdf_function" ]; then
        echo "  Testing Parse PDF function..."
        
        local test_payload='{"s3_bucket":"'$INSPECTION_BUCKET'","s3_key":"test/sample.pdf"}'
        
        # This will fail if no test file exists, but validates function deployment
        aws lambda invoke \
            --function-name "$parse_pdf_function" \
            --payload "$test_payload" \
            --region "$AWS_REGION" \
            /tmp/parse_pdf_test_result.json > /dev/null 2>&1 || true
        
        if [ -f /tmp/parse_pdf_test_result.json ]; then
            echo "    ✅ Parse PDF function is deployed and callable"
            rm -f /tmp/parse_pdf_test_result.json
        fi
    fi
    
    # Test ticketing function
    if [ -n "$ticketing_function" ]; then
        echo "  Testing Ticketing function..."
        
        local test_payload='{"component":"Test Component","severity":"LOW","recommendation":"Test recommendation"}'
        
        aws lambda invoke \
            --function-name "$ticketing_function" \
            --payload "$test_payload" \
            --region "$AWS_REGION" \
            /tmp/ticketing_test_result.json > /dev/null 2>&1 || true
        
        if [ -f /tmp/ticketing_test_result.json ]; then
            echo "    ✅ Ticketing function is deployed and callable"
            rm -f /tmp/ticketing_test_result.json
        fi
    fi
}

# Main execution
main() {
    echo "🚀 Starting Lambda deployment process..."
    
    # Validate prerequisites
    validate_bucket "$INSPECTION_BUCKET" "inspections"
    validate_bucket "$REPORTS_BUCKET" "reports"
    validate_sns_topic "$ALERT_SNS_TOPIC_ARN"
    
    # Deploy SAM application
    deploy_sam_app
    
    # Get and display outputs
    get_stack_outputs
    
    # Test functions
    test_lambda_functions
    
    echo ""
    echo "🎉 Lambda deployment completed successfully!"
    echo ""
    echo "Next steps:"
    echo "  1. Run 'make seed' to add sample data"
    echo "  2. Run 'make run-api' to start the local API server"
    echo "  3. Run 'make run-ui' to start the Streamlit demo"
}

# Run main function
main "$@"
