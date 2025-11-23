#!/usr/bin/env python3
"""
Enhanced Multi-Agent Corrosion Inspection Platform Demo
Demonstrates new chatbot capabilities, enhanced vision processing, and comprehensive reporting
"""

import requests
import json
import time
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000"
SAMPLE_FILE = "data/samples/inspection_example.pdf"

def print_section(title: str):
    """Print a formatted section header"""
    print(f"\n{'='*60}")
    print(f"🔍 {title}")
    print(f"{'='*60}")

def print_subsection(title: str):
    """Print a formatted subsection header"""
    print(f"\n{'─'*40}")
    print(f"📋 {title}")
    print(f"{'─'*40}")

def demo_health_check():
    """Demo: Health check with real AWS services"""
    print_section("HEALTH CHECK - Real AWS Services")
    
    response = requests.get(f"{BASE_URL}/health")
    if response.status_code == 200:
        health_data = response.json()
        print("✅ Platform Status: HEALTHY")
        print(f"📊 Version: {health_data['version']}")
        print(f"🌍 AWS Region: {health_data['aws_region']}")
        print(f"🪣 S3 Buckets: {health_data['buckets']}")
    else:
        print("❌ Platform Status: UNHEALTHY")
        return False
    
    return True

def demo_chatbot_capabilities():
    """Demo: Modern chatbot with corrosion expertise"""
    print_section("INTELLIGENT CHATBOT - Natural Language Interface")
    
    # Test general corrosion knowledge
    print_subsection("General Corrosion Knowledge")
    chat_request = {
        "message": "What are the most dangerous types of corrosion for oil and gas pipelines?",
        "context_type": "general"
    }
    
    response = requests.post(f"{BASE_URL}/chat", json=chat_request)
    if response.status_code == 200:
        chat_data = response.json()
        print("🤖 AI Expert Response:")
        print(chat_data['response'][:500] + "...")
        print(f"\n📈 Insights Extracted: {len(chat_data['insights']['key_points'])} key points")
        print(f"🔧 Technical Terms Identified: {chat_data['insights']['technical_terms'][:5]}")
    else:
        print(f"❌ Chatbot error: {response.text}")
        return False
    
    # Test technical explanation
    print_subsection("Technical Explanation Request")
    chat_request = {
        "message": "Explain stress corrosion cracking and how to detect it during inspections",
        "context_type": "general"
    }
    
    response = requests.post(f"{BASE_URL}/chat", json=chat_request)
    if response.status_code == 200:
        chat_data = response.json()
        print("🧠 Technical Explanation:")
        print(chat_data['response'][:400] + "...")
        technical_level = chat_data.get('response_metadata', {}).get('technical_level', 'general')
        print(f"\n🎯 Response Quality: {technical_level}")
    
    return True

def demo_file_upload_and_processing():
    """Demo: File upload and enhanced processing"""
    print_section("ENHANCED DOCUMENT PROCESSING")
    
    print_subsection("File Upload")
    
    # Upload sample file
    try:
        with open(SAMPLE_FILE, 'rb') as f:
            files = {'file': f}
            response = requests.post(f"{BASE_URL}/upload", files=files)
            
        if response.status_code == 200:
            upload_data = response.json()
            print(f"✅ File uploaded successfully")
            print(f"📁 S3 Key: {upload_data['key']}")
            print(f"📏 File Size: {upload_data['file_size']} bytes")
            return upload_data['key']
        else:
            print(f"❌ Upload failed: {response.text}")
            return None
            
    except FileNotFoundError:
        print(f"❌ Sample file not found: {SAMPLE_FILE}")
        return None

def demo_enhanced_report_generation(s3_key: str):
    """Demo: Enhanced comprehensive report generation"""
    print_section("ENHANCED MULTI-AGENT ANALYSIS")
    
    print_subsection("Comprehensive Report Generation")
    print("🚀 Starting multi-agent analysis...")
    print("   👁️ Vision Agent: Extracting and analyzing images")
    print("   🧪 Fluid Properties Agent: Processing sensor data")
    print("   🔧 Corrosion Engineer Agent: Professional assessment")
    print("   📈 Forecasting Agent: Predictive analysis")
    
    enhanced_request = {
        "s3_key": s3_key,
        "include_chatbot_summary": True
    }
    
    start_time = time.time()
    response = requests.post(f"{BASE_URL}/enhanced-report", json=enhanced_request)
    processing_time = time.time() - start_time
    
    if response.status_code == 200:
        report_data = response.json()
        print(f"✅ Enhanced report generated in {processing_time:.1f} seconds")
        print(f"📊 Report Key: {report_data['report_key']}")
        
        stats = report_data['report_statistics']
        print(f"\n📈 Report Statistics:")
        print(f"   📋 Total Sections: {stats['total_sections']}")
        print(f"   🔍 Total Findings: {stats['total_findings']}")
        print(f"   🖼️ Images Processed: {stats['images_processed']}")
        print(f"   ⚠️ Critical Findings: {stats['critical_findings']}")
        print(f"   📖 Reading Time: {stats['estimated_reading_time_minutes']} minutes")
        print(f"   ✅ Completeness Score: {stats['report_completeness_score']}")
        
        return report_data['report_key']
    else:
        print(f"❌ Enhanced report generation failed: {response.text}")
        return None

def demo_intelligent_summarization(report_key: str):
    """Demo: Intelligent natural language summarization"""
    print_section("INTELLIGENT SUMMARIZATION")
    
    print_subsection("Natural Language Report Summary")
    
    summarize_request = {"report_key": report_key}
    
    response = requests.post(f"{BASE_URL}/summarize", json=summarize_request)
    
    if response.status_code == 200:
        summary_data = response.json()
        print("🧠 AI-Generated Executive Summary:")
        
        # Extract key parts of the summary
        summary_response = summary_data['summary']['response']
        
        # Find executive summary section
        if "### Executive Summary" in summary_response:
            exec_summary = summary_response.split("### Critical Issues")[0]
            exec_summary = exec_summary.replace("### Executive Summary", "").strip()
            print(exec_summary[:600] + "...")
        
        print(f"\n📊 Executive Insights:")
        insights = summary_data['executive_insights']
        print(f"   🎯 Overall Risk Level: {insights['overall_risk_level']}")
        print(f"   ⚡ Immediate Actions Required: {insights['immediate_actions_required']}")
        print(f"   🔧 Repair Complexity: {insights['estimated_repair_complexity']}")
        
        print(f"\n💼 Business Impact:")
        business = summary_data['business_impact']
        print(f"   📈 Operational Risk: {business['operational_risk']}")
        print(f"   ⏱️ Downtime Risk: {business['estimated_downtime_risk']}")
        print(f"   🛡️ Safety Implications: {business['safety_implications']}")
        
        return True
    else:
        print(f"❌ Summarization failed: {response.text}")
        return False

def demo_contextual_chat(report_key: str):
    """Demo: Contextual chat with report data"""
    print_section("CONTEXTUAL INTELLIGENT CHAT")
    
    print_subsection("Chat with Report Context")
    
    # Ask specific questions about the report
    questions = [
        "What are the key findings in this inspection report?",
        "Are there any safety concerns I should be aware of?",
        "What maintenance actions would you recommend based on this report?"
    ]
    
    for i, question in enumerate(questions, 1):
        print(f"\n❓ Question {i}: {question}")
        
        chat_request = {
            "message": question,
            "report_key": report_key,
            "context_type": "report_summary"
        }
        
        response = requests.post(f"{BASE_URL}/chat", json=chat_request)
        
        if response.status_code == 200:
            chat_data = response.json()
            print(f"🤖 AI Response: {chat_data['response'][:300]}...")
            
            # Show insights
            if chat_data['insights']['action_items']:
                print(f"💡 Action Items Identified: {len(chat_data['insights']['action_items'])}")
            if chat_data['insights']['safety_concerns']:
                print(f"⚠️ Safety Concerns: {len(chat_data['insights']['safety_concerns'])}")
        else:
            print(f"❌ Chat error: {response.text}")

def demo_vision_enhancement():
    """Demo: Enhanced vision processing capabilities"""
    print_section("ENHANCED VISION PROCESSING")
    
    print("🔍 Vision Agent Enhancements:")
    print("   📸 Automatic image extraction with unique IDs")
    print("   🏷️ Comprehensive image cataloging")
    print("   🔬 Detailed technical analysis of each image")
    print("   📊 Image processing success rate tracking")
    print("   🎯 Corrosion-specific content detection")
    print("   💾 Base64 encoding for display-ready images")
    print("   📈 Processing summary with quality metrics")

def demo_api_capabilities():
    """Demo: New API endpoints"""
    print_section("NEW API CAPABILITIES")
    
    print("🔗 Enhanced API Endpoints:")
    print("   POST /chat - Intelligent chatbot interface")
    print("   POST /summarize - Natural language summarization")
    print("   POST /enhanced-report - Comprehensive multi-agent analysis")
    print("   GET /chat/conversation-summary - Chat session management")
    print("   DELETE /chat/clear - Clear conversation history")
    
    # Test conversation management
    response = requests.get(f"{BASE_URL}/chat/conversation-summary")
    if response.status_code == 200:
        conv_data = response.json()
        print(f"\n📱 Current Conversation: {conv_data['message_count']} messages")

def main():
    """Main demo function"""
    print("🚀 ENHANCED MULTI-AGENT CORROSION INSPECTION PLATFORM DEMO")
    print(f"⏰ Demo started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Check platform health
    if not demo_health_check():
        print("❌ Platform not healthy, aborting demo")
        return
    
    # Demo chatbot capabilities
    if not demo_chatbot_capabilities():
        print("❌ Chatbot demo failed")
        return
    
    # Demo enhanced vision processing
    demo_vision_enhancement()
    
    # Demo new API capabilities
    demo_api_capabilities()
    
    # Upload and process document
    s3_key = demo_file_upload_and_processing()
    if not s3_key:
        print("❌ File upload failed, skipping analysis demos")
        return
    
    # Generate enhanced report
    report_key = demo_enhanced_report_generation(s3_key)
    if not report_key:
        print("❌ Report generation failed")
        return
    
    # Demo intelligent summarization
    if not demo_intelligent_summarization(report_key):
        print("❌ Summarization demo failed")
        return
    
    # Demo contextual chat
    demo_contextual_chat(report_key)
    
    print_section("DEMO COMPLETED SUCCESSFULLY")
    print("🎉 All enhanced features demonstrated successfully!")
    print("\n🌟 Key Improvements Showcased:")
    print("   🤖 Modern chatbot with natural language understanding")
    print("   👁️ Enhanced vision agent with comprehensive image processing")
    print("   📋 Structured reports with no content truncation")
    print("   🧠 Intelligent summarization and insights")
    print("   🔗 Real AWS services integration")
    print("   📊 Comprehensive quality metrics and statistics")

if __name__ == "__main__":
    main()
