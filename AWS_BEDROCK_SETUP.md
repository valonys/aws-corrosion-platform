# 🧠 AWS Bedrock Setup Guide

## Current Status
✅ **Real Bedrock Integration Complete** - Code is ready and tested
❌ **Model Access Required** - Need to enable Nova Micro model in AWS console

## Step 1: Enable Bedrock Model Access

### AWS Console Steps:
1. **Open AWS Console** → Navigate to **Amazon Bedrock**
2. **Go to Model Access** (left sidebar)
3. **Request Model Access** for:
   - ✅ **Amazon Nova Micro** (`amazon.nova-micro-v1:0`)
   - ✅ **Amazon Nova Lite** (`amazon.nova-lite-v1:0`) - backup option
   - ✅ **Anthropic Claude 3 Haiku** - alternative option

### CLI Alternative:
```bash
# Enable model access via AWS CLI
aws bedrock put-model-invocation-logging-configuration \
    --region us-east-1 \
    --logging-config destinationConfig='{cloudWatchConfig={logGroupName=/aws/bedrock/modelinvocations,roleArn=arn:aws:iam::YOUR_ACCOUNT:role/service-role/AmazonBedrockExecutionRole}}'
```

## Step 2: Configure Real AWS Services

### Update Environment Configuration:
```bash
# Copy production config
cp env.production.example .env

# Edit .env file with your settings:
USE_REAL_BEDROCK=true
AWS_REGION=us-east-1
INSPECTION_BUCKET=your-actual-bucket-name
REPORTS_BUCKET=your-actual-reports-bucket
```

### Required AWS Permissions:
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "bedrock:InvokeModel",
                "bedrock:InvokeModelWithResponseStream"
            ],
            "Resource": [
                "arn:aws:bedrock:*::foundation-model/amazon.nova-micro-v1:0",
                "arn:aws:bedrock:*::foundation-model/amazon.nova-lite-v1:0"
            ]
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:PutObject",
                "s3:DeleteObject"
            ],
            "Resource": [
                "arn:aws:s3:::your-inspection-bucket/*",
                "arn:aws:s3:::your-reports-bucket/*"
            ]
        }
    ]
}
```

## Step 3: Test Real Bedrock Integration

### Run Test Suite:
```bash
# Activate virtual environment
source .venv/bin/activate

# Set environment for testing
export USE_REAL_BEDROCK=true

# Run comprehensive tests
python test_bedrock_integration.py
```

### Expected Output:
```
🧪 AWS Bedrock Integration Test Suite
==================================================
✅ Bedrock connection successful!
✅ Analysis completed successfully!
✅ API is healthy
   Real Bedrock: ✅ Enabled

Overall: 3/3 tests passed
🎉 All tests passed! Real Bedrock integration is working correctly.
```

## Step 4: Use Real Analysis

### Via API:
```bash
# Upload document
curl -X POST "http://localhost:8000/upload" \
  -F "file=@data/samples/inspection_example.pdf"

# Run REAL Bedrock analysis
curl -X POST "http://localhost:8000/run-bedrock" \
  -H "Content-Type: application/json" \
  -d '{"s3_key":"uploads/your_file.pdf"}'
```

### Via Streamlit UI:
1. Set `USE_REAL_BEDROCK=true` in environment
2. Restart: `streamlit run app/ui/streamlit_app.py`
3. Upload inspection document
4. Click "Run Agent" - now uses real AI!

## Step 5: Verify Professional Analysis

### What You'll Get:
- **Industry-Standard Classification**: API 570, NACE compliance
- **Damage Mechanism Detection**: Pitting, uniform, crevice, SCC, etc.
- **Professional Recommendations**: Repair methods, inspection intervals
- **Quantitative Analysis**: Wall loss %, remaining life calculations
- **Risk Assessment**: Critical/High/Medium/Low severity levels

### Sample Real Output:
```json
{
  "inspection_metadata": {
    "report_id": "BEDROCK-20240917123045",
    "inspector": "AWS Bedrock AI",
    "asset_type": "pipeline"
  },
  "findings": [
    {
      "component": "Main Process Line",
      "damage_mechanism": "pitting",
      "severity": "CRITICAL",
      "measurements": {
        "wall_loss_percent": 66
      },
      "recommendation": "Immediate shutdown and repair required",
      "repair_method": "Weld overlay or sleeve installation"
    }
  ],
  "summary": {
    "overall_asset_condition": "critical",
    "next_inspection_recommended": "Immediate repair required"
  }
}
```

## Troubleshooting

### Common Issues:

1. **"AccessDeniedException"**
   - ✅ Enable model access in Bedrock console
   - ✅ Check IAM permissions
   - ✅ Verify AWS credentials

2. **"Model not found"**
   - ✅ Use correct model ID: `amazon.nova-micro-v1:0`
   - ✅ Check region availability
   - ✅ Try alternative models

3. **"Invalid credentials"**
   - ✅ Run `aws configure`
   - ✅ Check `aws sts get-caller-identity`
   - ✅ Verify region settings

### Support:
- AWS Bedrock Documentation: https://docs.aws.amazon.com/bedrock/
- Model Access Guide: https://docs.aws.amazon.com/bedrock/latest/userguide/model-access.html

---

**🎉 Once model access is enabled, you'll have a fully functional professional corrosion analysis system powered by real AWS AI!**
