#!/usr/bin/env bash
set -euo pipefail

# Create S3 buckets for corrosion inspection agent
# This script creates the required S3 buckets with proper configuration

echo "🪣 Creating S3 buckets for Corrosion Inspection Agent..."

# Check required environment variables
: "${AWS_REGION:?Environment variable AWS_REGION is required}"
: "${INSPECTION_BUCKET:?Environment variable INSPECTION_BUCKET is required}"
: "${REPORTS_BUCKET:?Environment variable REPORTS_BUCKET is required}"

echo "Region: $AWS_REGION"
echo "Inspection bucket: $INSPECTION_BUCKET"
echo "Reports bucket: $REPORTS_BUCKET"

# Function to create bucket with proper configuration
create_bucket() {
    local bucket_name=$1
    local purpose=$2
    
    echo "Creating bucket: $bucket_name ($purpose)"
    
    # Create bucket (handle us-east-1 special case)
    if [ "$AWS_REGION" = "us-east-1" ]; then
        aws s3 mb "s3://${bucket_name}" || echo "Bucket $bucket_name may already exist"
    else
        aws s3 mb "s3://${bucket_name}" --region "$AWS_REGION" || echo "Bucket $bucket_name may already exist"
    fi
    
    # Enable versioning
    echo "  Enabling versioning..."
    aws s3api put-bucket-versioning \
        --bucket "$bucket_name" \
        --versioning-configuration Status=Enabled
    
    # Block public access
    echo "  Blocking public access..."
    aws s3api put-public-access-block \
        --bucket "$bucket_name" \
        --public-access-block-configuration \
        "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
    
    # Add lifecycle policy for cost optimization
    echo "  Setting lifecycle policy..."
    cat > /tmp/lifecycle-policy.json << EOF
{
    "Rules": [
        {
            "ID": "TransitionToIA",
            "Status": "Enabled",
            "Filter": {"Prefix": ""},
            "Transitions": [
                {
                    "Days": 30,
                    "StorageClass": "STANDARD_IA"
                },
                {
                    "Days": 90,
                    "StorageClass": "GLACIER"
                }
            ]
        }
    ]
}
EOF
    
    aws s3api put-bucket-lifecycle-configuration \
        --bucket "$bucket_name" \
        --lifecycle-configuration file:///tmp/lifecycle-policy.json
    
    # Add bucket tags
    aws s3api put-bucket-tagging \
        --bucket "$bucket_name" \
        --tagging "TagSet=[
            {Key=Project,Value=CorrosionInspectionAgent},
            {Key=Purpose,Value=$purpose},
            {Key=Environment,Value=dev}
        ]"
    
    echo "  ✅ Bucket $bucket_name configured successfully"
}

# Create SNS topic for alerts if it doesn't exist
create_sns_topic() {
    echo "📢 Creating SNS topic for alerts..."
    
    local topic_name="corrosion-alerts"
    local topic_arn
    
    # Create topic
    topic_arn=$(aws sns create-topic --name "$topic_name" --query 'TopicArn' --output text)
    echo "  Topic ARN: $topic_arn"
    
    # Add email subscription (optional - user can add manually)
    if [ -n "${ALERT_EMAIL:-}" ]; then
        echo "  Adding email subscription: $ALERT_EMAIL"
        aws sns subscribe \
            --topic-arn "$topic_arn" \
            --protocol email \
            --notification-endpoint "$ALERT_EMAIL"
        echo "  📧 Please check your email and confirm the subscription"
    fi
    
    # Update .env with the topic ARN
    if [ -f .env ]; then
        if grep -q "ALERT_SNS_TOPIC_ARN" .env; then
            sed -i.bak "s|ALERT_SNS_TOPIC_ARN=.*|ALERT_SNS_TOPIC_ARN=$topic_arn|" .env
        else
            echo "ALERT_SNS_TOPIC_ARN=$topic_arn" >> .env
        fi
        echo "  Updated .env with SNS topic ARN"
    fi
    
    echo "  ✅ SNS topic created successfully"
}

# Main execution
main() {
    echo "🚀 Starting bucket creation process..."
    
    # Verify AWS CLI is configured
    if ! aws sts get-caller-identity > /dev/null 2>&1; then
        echo "❌ AWS CLI is not configured or credentials are invalid"
        echo "Please run: aws configure"
        exit 1
    fi
    
    # Create buckets
    create_bucket "$INSPECTION_BUCKET" "inspection-uploads"
    create_bucket "$REPORTS_BUCKET" "analysis-reports"
    
    # Create SNS topic
    create_sns_topic
    
    # Cleanup temp files
    rm -f /tmp/lifecycle-policy.json
    
    echo ""
    echo "🎉 All resources created successfully!"
    echo ""
    echo "📋 Summary:"
    echo "  Inspection bucket: s3://$INSPECTION_BUCKET"
    echo "  Reports bucket: s3://$REPORTS_BUCKET"
    echo "  Region: $AWS_REGION"
    echo ""
    echo "Next steps:"
    echo "  1. Run 'make deploy-tools' to deploy Lambda functions"
    echo "  2. Run 'make seed' to add sample data"
    echo "  3. Run 'make run-api' to start the local API server"
}

# Run main function
main "$@"
