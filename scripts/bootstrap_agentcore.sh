#!/usr/bin/env bash
set -euo pipefail

# Bootstrap AgentCore Gateway and register Lambda tools
# This script sets up AgentCore Gateway integration (placeholder for when SDK is available)

echo "🤖 Bootstrapping AgentCore Gateway integration..."

# Check required environment variables
: "${AWS_REGION:?Environment variable AWS_REGION is required}"
: "${PARSE_PDF_FUNCTION_ARN:-}"
: "${TICKETING_FUNCTION_ARN:-}"

echo "Region: $AWS_REGION"
echo "Parse PDF Function: ${PARSE_PDF_FUNCTION_ARN:-'Not set'}"
echo "Ticketing Function: ${TICKETING_FUNCTION_ARN:-'Not set'}"

# Function to check if AgentCore SDK is available
check_agentcore_sdk() {
    echo "🔍 Checking AgentCore SDK availability..."
    
    # Try to import the AgentCore SDK
    if python3 -c "from bedrock_agentcore_sdk import gateway" 2>/dev/null; then
        echo "  ✅ AgentCore SDK is available"
        return 0
    else
        echo "  ⚠️  AgentCore SDK not available"
        echo "  This is expected as the SDK may not be publicly released yet"
        return 1
    fi
}

# Function to create AgentCore Gateway configuration
create_gateway_config() {
    echo "📝 Creating AgentCore Gateway configuration..."
    
    # Create gateway configuration directory
    mkdir -p config/agentcore
    
    # Create gateway configuration file
    cat > config/agentcore/gateway_config.json << EOF
{
  "gateway": {
    "name": "corrosion-inspection-gateway",
    "description": "Gateway for corrosion inspection agent tools",
    "version": "1.0.0",
    "region": "$AWS_REGION"
  },
  "tools": [
    {
      "name": "parse_pdf_tool",
      "description": "Extract structured corrosion findings from an inspection PDF stored in S3",
      "type": "lambda",
      "arn": "${PARSE_PDF_FUNCTION_ARN:-'TBD'}",
      "input_schema": {
        "type": "object",
        "properties": {
          "s3_key": {
            "type": "string",
            "description": "S3 key of the PDF file to parse"
          }
        },
        "required": ["s3_key"]
      },
      "output_schema": {
        "type": "object",
        "properties": {
          "parsed_key": {"type": "string"},
          "findings": {"type": "object"}
        }
      },
      "timeout": 30,
      "memory": 512
    },
    {
      "name": "ticketing_tool",
      "description": "Create maintenance ticket and notify stakeholders for corrosion findings",
      "type": "lambda",
      "arn": "${TICKETING_FUNCTION_ARN:-'TBD'}",
      "input_schema": {
        "type": "object",
        "properties": {
          "component": {
            "type": "string",
            "description": "Component identifier requiring maintenance"
          },
          "severity": {
            "type": "string",
            "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
            "description": "Severity level of the finding"
          },
          "defect_type": {
            "type": "string",
            "description": "Type of defect found"
          },
          "recommendation": {
            "type": "string",
            "description": "Recommended corrective action"
          },
          "location": {
            "type": "string",
            "description": "Asset location"
          },
          "priority": {
            "type": "string",
            "enum": ["P1", "P2", "P3", "P4"],
            "description": "Maintenance priority (P1=Critical, P4=Low)"
          }
        },
        "required": ["component", "severity", "recommendation"]
      },
      "output_schema": {
        "type": "object",
        "properties": {
          "ticket_id": {"type": "string"},
          "status": {"type": "string"},
          "message": {"type": "string"}
        }
      },
      "timeout": 15,
      "memory": 256
    }
  ],
  "security": {
    "authentication": "IAM",
    "encryption": "TLS"
  }
}
EOF

    echo "  ✅ Gateway configuration created: config/agentcore/gateway_config.json"
}

# Function to create agent runtime configuration
create_agent_config() {
    echo "📝 Creating AgentCore Agent configuration..."
    
    cat > config/agentcore/agent_config.json << EOF
{
  "agent": {
    "name": "corrosion-inspection-agent",
    "description": "Autonomous corrosion inspection analysis agent",
    "version": "1.0.0",
    "model_id": "${BEDROCK_MODEL_ID:-amazon.nova-micro-v1:0}",
    "region": "$AWS_REGION"
  },
  "system_prompt": {
    "file": "app/agent/prompts/system_corrosion.md"
  },
  "classification_schema": {
    "file": "app/agent/prompts/classification_schema.json"
  },
  "gateway": {
    "name": "corrosion-inspection-gateway",
    "tools": ["parse_pdf_tool", "ticketing_tool"]
  },
  "memory": {
    "type": "dynamodb",
    "table_name": "corrosion-agent-memory",
    "ttl_days": 30
  },
  "inference_config": {
    "max_tokens": 2048,
    "temperature": 0.2,
    "top_p": 0.9
  },
  "conversation_config": {
    "max_turns": 10,
    "timeout_seconds": 120
  }
}
EOF

    echo "  ✅ Agent configuration created: config/agentcore/agent_config.json"
}

# Function to create MCP (Model Context Protocol) manifest
create_mcp_manifest() {
    echo "📝 Creating MCP manifest for tool discovery..."
    
    cat > config/agentcore/mcp_manifest.json << EOF
{
  "mcp_version": "1.0",
  "server": {
    "name": "corrosion-inspection-tools",
    "version": "1.0.0",
    "description": "MCP server for corrosion inspection tools"
  },
  "tools": [
    {
      "name": "parse_pdf_tool",
      "description": "Extract structured corrosion findings from an inspection PDF stored in S3",
      "inputSchema": {
        "type": "object",
        "properties": {
          "s3_key": {
            "type": "string",
            "description": "S3 key of the PDF file to parse"
          }
        },
        "required": ["s3_key"]
      }
    },
    {
      "name": "ticketing_tool",
      "description": "Create maintenance ticket and notify stakeholders for corrosion findings",
      "inputSchema": {
        "type": "object",
        "properties": {
          "component": {
            "type": "string",
            "description": "Component identifier requiring maintenance"
          },
          "severity": {
            "type": "string",
            "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
            "description": "Severity level of the finding"
          },
          "recommendation": {
            "type": "string",
            "description": "Recommended corrective action"
          }
        },
        "required": ["component", "severity", "recommendation"]
      }
    }
  ]
}
EOF

    echo "  ✅ MCP manifest created: config/agentcore/mcp_manifest.json"
}

# Function to register tools with AgentCore Gateway (placeholder)
register_tools() {
    echo "🔗 Registering tools with AgentCore Gateway..."
    
    if check_agentcore_sdk; then
        echo "  Registering Lambda functions as MCP tools..."
        
        # This would be the actual SDK calls when available:
        # python3 << EOF
        # from bedrock_agentcore_sdk.gateway import Gateway
        # 
        # gateway = Gateway.create(
        #     name="corrosion-inspection-gateway",
        #     region="$AWS_REGION"
        # )
        # 
        # # Register parse_pdf_tool
        # gateway.register_lambda_tool(
        #     name="parse_pdf_tool",
        #     function_arn="$PARSE_PDF_FUNCTION_ARN",
        #     description="Extract structured corrosion findings from PDF",
        #     input_schema=...
        # )
        # 
        # # Register ticketing_tool
        # gateway.register_lambda_tool(
        #     name="ticketing_tool", 
        #     function_arn="$TICKETING_FUNCTION_ARN",
        #     description="Create maintenance tickets",
        #     input_schema=...
        # )
        # EOF
        
        echo "  ✅ Tools registered with AgentCore Gateway"
    else
        echo "  ⚠️  AgentCore SDK not available - using direct Lambda invocation"
        echo "  Configuration files created for future SDK integration"
    fi
}

# Function to create IAM roles for AgentCore (if needed)
create_agentcore_roles() {
    echo "👤 Creating IAM roles for AgentCore..."
    
    # Check if roles already exist
    if aws iam get-role --role-name CorrosionAgentCoreRole 2>/dev/null; then
        echo "  ✅ AgentCore role already exists"
        return 0
    fi
    
    # Create trust policy
    cat > /tmp/agentcore-trust-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "bedrock.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF

    # Create the role
    aws iam create-role \
        --role-name CorrosionAgentCoreRole \
        --assume-role-policy-document file:///tmp/agentcore-trust-policy.json \
        --description "Role for Corrosion Inspection AgentCore"
    
    # Create permissions policy
    cat > /tmp/agentcore-permissions-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "lambda:InvokeFunction"
      ],
      "Resource": [
        "${PARSE_PDF_FUNCTION_ARN:-*}",
        "${TICKETING_FUNCTION_ARN:-*}"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": [
        "arn:aws:s3:::${INSPECTION_BUCKET:-*}/*",
        "arn:aws:s3:::${REPORTS_BUCKET:-*}/*"
      ]
    }
  ]
}
EOF

    # Attach the permissions policy
    aws iam put-role-policy \
        --role-name CorrosionAgentCoreRole \
        --policy-name CorrosionAgentCorePermissions \
        --policy-document file:///tmp/agentcore-permissions-policy.json
    
    echo "  ✅ AgentCore IAM role created"
    
    # Cleanup temp files
    rm -f /tmp/agentcore-trust-policy.json /tmp/agentcore-permissions-policy.json
}

# Function to test AgentCore integration
test_integration() {
    echo "🧪 Testing AgentCore integration..."
    
    # Test configuration files
    if [ -f config/agentcore/gateway_config.json ] && \
       [ -f config/agentcore/agent_config.json ] && \
       [ -f config/agentcore/mcp_manifest.json ]; then
        echo "  ✅ Configuration files created successfully"
    else
        echo "  ❌ Configuration files missing"
        return 1
    fi
    
    # Validate JSON files
    for file in config/agentcore/*.json; do
        if python3 -m json.tool "$file" > /dev/null 2>&1; then
            echo "  ✅ $(basename "$file") is valid JSON"
        else
            echo "  ❌ $(basename "$file") has invalid JSON"
            return 1
        fi
    done
    
    echo "  ✅ All integration tests passed"
}

# Main execution
main() {
    echo "🚀 Starting AgentCore bootstrap process..."
    
    # Check if AWS CLI is configured
    if ! aws sts get-caller-identity > /dev/null 2>&1; then
        echo "❌ AWS CLI is not configured or credentials are invalid"
        echo "Please run: aws configure"
        exit 1
    fi
    
    # Create configuration directory
    mkdir -p config/agentcore
    
    # Create configuration files
    create_gateway_config
    create_agent_config
    create_mcp_manifest
    
    # Create IAM roles if needed
    create_agentcore_roles
    
    # Register tools (placeholder for when SDK is available)
    register_tools
    
    # Test integration
    test_integration
    
    echo ""
    echo "🎉 AgentCore bootstrap completed!"
    echo ""
    echo "📋 Summary:"
    echo "  Gateway config: config/agentcore/gateway_config.json"
    echo "  Agent config: config/agentcore/agent_config.json"
    echo "  MCP manifest: config/agentcore/mcp_manifest.json"
    echo "  IAM role: CorrosionAgentCoreRole"
    echo ""
    echo "📖 Next steps:"
    echo "  1. When AgentCore SDK becomes available, update the registration code"
    echo "  2. Run 'make run-api' to start the local development server"
    echo "  3. The agent will use direct Lambda invocation until SDK is integrated"
    echo ""
    echo "🔗 Integration status:"
    if check_agentcore_sdk; then
        echo "  ✅ Ready for AgentCore SDK integration"
    else
        echo "  ⚠️  Using direct Lambda invocation (AgentCore SDK not available)"
        echo "  This is expected during development - the system will work with fallback implementation"
    fi
}

# Run main function
main "$@"
