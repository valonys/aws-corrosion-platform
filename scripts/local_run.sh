#!/usr/bin/env bash
set -euo pipefail

# Local development runner for Corrosion Inspection Agent
# This script starts the API and UI services for local development

echo "🚀 Starting Corrosion Inspection Agent locally..."

# Check if virtual environment is activated
if [[ "$VIRTUAL_ENV" == "" ]]; then
    echo "⚠️  Virtual environment not detected"
    echo "Please activate your virtual environment first:"
    echo "  source .venv/bin/activate"
    echo ""
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ .env file not found"
    echo "Please copy env.example to .env and configure your settings:"
    echo "  cp env.example .env"
    echo "  # Edit .env with your AWS configuration"
    exit 1
fi

# Load environment variables
source .env

# Check required environment variables
required_vars=("AWS_REGION" "INSPECTION_BUCKET" "REPORTS_BUCKET" "BEDROCK_MODEL_ID")
missing_vars=()

for var in "${required_vars[@]}"; do
    if [ -z "${!var:-}" ]; then
        missing_vars+=("$var")
    fi
done

if [ ${#missing_vars[@]} -ne 0 ]; then
    echo "❌ Missing required environment variables:"
    for var in "${missing_vars[@]}"; do
        echo "  - $var"
    done
    echo ""
    echo "Please update your .env file with the missing variables"
    exit 1
fi

# Check Python dependencies
echo "🔍 Checking Python dependencies..."

if ! python -c "import fastapi" 2>/dev/null; then
    echo "❌ FastAPI not installed"
    echo "Please install dependencies: pip install -r requirements.txt"
    exit 1
fi

if ! python -c "import streamlit" 2>/dev/null; then
    echo "❌ Streamlit not installed"
    echo "Please install dependencies: pip install -r requirements.txt"
    exit 1
fi

if ! python -c "import boto3" 2>/dev/null; then
    echo "❌ boto3 not installed"
    echo "Please install dependencies: pip install -r requirements.txt"
    exit 1
fi

echo "  ✅ Python dependencies OK"

# Check AWS credentials
echo "🔍 Checking AWS credentials..."

if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo "❌ AWS credentials not configured or invalid"
    echo "Please configure AWS CLI: aws configure"
    exit 1
fi

echo "  ✅ AWS credentials OK"

# Check S3 buckets
echo "🔍 Checking S3 buckets..."

for bucket in "$INSPECTION_BUCKET" "$REPORTS_BUCKET"; do
    if ! aws s3api head-bucket --bucket "$bucket" 2>/dev/null; then
        echo "❌ Bucket $bucket not accessible"
        echo "Please run 'make create-buckets' first"
        exit 1
    fi
done

echo "  ✅ S3 buckets accessible"

# Function to start API server
start_api() {
    echo "🌐 Starting FastAPI server..."
    
    # Set Python path to include the project root
    export PYTHONPATH="${PWD}:${PYTHONPATH:-}"
    
    # Start FastAPI with uvicorn
    uvicorn app.api.main:app \
        --host 0.0.0.0 \
        --port 8000 \
        --reload \
        --log-level info \
        --access-log &
    
    local api_pid=$!
    echo "  FastAPI server started (PID: $api_pid)"
    echo "  API available at: http://localhost:8000"
    echo "  API docs at: http://localhost:8000/docs"
    
    return $api_pid
}

# Function to start Streamlit UI
start_ui() {
    echo "🎨 Starting Streamlit UI..."
    
    # Set environment variable for API base URL
    export API_BASE_URL="http://localhost:8000"
    
    # Start Streamlit
    streamlit run app/ui/streamlit_app.py \
        --server.port 8501 \
        --server.address 0.0.0.0 \
        --server.headless true \
        --browser.gatherUsageStats false &
    
    local ui_pid=$!
    echo "  Streamlit UI started (PID: $ui_pid)"
    echo "  UI available at: http://localhost:8501"
    
    return $ui_pid
}

# Function to wait for services to be ready
wait_for_services() {
    echo "⏳ Waiting for services to start..."
    
    # Wait for API
    local api_ready=false
    for i in {1..30}; do
        if curl -s http://localhost:8000/health > /dev/null 2>&1; then
            api_ready=true
            break
        fi
        sleep 1
    done
    
    if [ "$api_ready" = true ]; then
        echo "  ✅ API server is ready"
    else
        echo "  ❌ API server failed to start"
        return 1
    fi
    
    # Wait for UI
    local ui_ready=false
    for i in {1..30}; do
        if curl -s http://localhost:8501 > /dev/null 2>&1; then
            ui_ready=true
            break
        fi
        sleep 1
    done
    
    if [ "$ui_ready" = true ]; then
        echo "  ✅ Streamlit UI is ready"
    else
        echo "  ❌ Streamlit UI failed to start"
        return 1
    fi
}

# Function to display service information
show_service_info() {
    echo ""
    echo "🎉 Corrosion Inspection Agent is running!"
    echo ""
    echo "📋 Service Information:"
    echo "  🌐 API Server:     http://localhost:8000"
    echo "  📚 API Docs:       http://localhost:8000/docs"
    echo "  🎨 Streamlit UI:   http://localhost:8501"
    echo "  💾 Health Check:   http://localhost:8000/health"
    echo ""
    echo "🔧 Environment:"
    echo "  AWS Region:        $AWS_REGION"
    echo "  Bedrock Model:     $BEDROCK_MODEL_ID"
    echo "  Inspection Bucket: $INSPECTION_BUCKET"
    echo "  Reports Bucket:    $REPORTS_BUCKET"
    echo ""
    echo "📖 Usage:"
    echo "  1. Open http://localhost:8501 in your browser"
    echo "  2. Upload a PDF inspection report"
    echo "  3. Click 'Upload & Analyze' to run the agent"
    echo "  4. View results in the Results tab"
    echo ""
    echo "Press Ctrl+C to stop all services"
}

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping services..."
    
    # Kill background processes
    jobs -p | xargs -r kill
    
    echo "  ✅ All services stopped"
    echo "👋 Goodbye!"
}

# Set trap for cleanup
trap cleanup EXIT INT TERM

# Main execution
main() {
    echo "🚀 Starting local development environment..."
    
    # Start services
    start_api
    api_pid=$?
    
    sleep 2  # Give API time to start
    
    start_ui
    ui_pid=$?
    
    # Wait for services to be ready
    if wait_for_services; then
        show_service_info
        
        # Keep script running
        wait
    else
        echo "❌ Failed to start services"
        exit 1
    fi
}

# Parse command line arguments
case "${1:-start}" in
    start)
        main
        ;;
    api-only)
        echo "🌐 Starting API server only..."
        export PYTHONPATH="${PWD}:${PYTHONPATH:-}"
        uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload
        ;;
    ui-only)
        echo "🎨 Starting Streamlit UI only..."
        export API_BASE_URL="http://localhost:8000"
        streamlit run app/ui/streamlit_app.py --server.port 8501
        ;;
    test)
        echo "🧪 Running basic connectivity tests..."
        
        # Test AWS connection
        echo "Testing AWS connection..."
        aws sts get-caller-identity
        
        # Test S3 buckets
        echo "Testing S3 buckets..."
        aws s3 ls "s3://$INSPECTION_BUCKET" --region "$AWS_REGION"
        aws s3 ls "s3://$REPORTS_BUCKET" --region "$AWS_REGION"
        
        echo "✅ All tests passed"
        ;;
    *)
        echo "Usage: $0 [start|api-only|ui-only|test]"
        echo ""
        echo "Commands:"
        echo "  start     - Start both API and UI (default)"
        echo "  api-only  - Start only the FastAPI server"
        echo "  ui-only   - Start only the Streamlit UI"
        echo "  test      - Run basic connectivity tests"
        exit 1
        ;;
esac
