#!/usr/bin/env python3
"""
Test script for Real AWS Bedrock Integration
Tests the corrosion analysis functionality with actual AWS services
"""

import os
import sys
import json
from datetime import datetime

# Add app directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

def test_bedrock_connection():
    """Test basic Bedrock connectivity"""
    print("🧪 Testing AWS Bedrock Connection...")
    
    try:
        from app.agent.bedrock_client import create_bedrock_analyzer
        
        # Create analyzer
        analyzer = create_bedrock_analyzer()
        
        # Test connection
        result = analyzer.test_connection()
        
        if result["status"] == "success":
            print(f"✅ Bedrock connection successful!")
            print(f"   Model: {result['model_id']}")
            print(f"   Region: {result['region']}")
            print(f"   Response: {result['response']}")
            return True
        else:
            print(f"❌ Bedrock connection failed: {result['error']}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing Bedrock: {e}")
        return False

def test_corrosion_analysis():
    """Test corrosion analysis with sample data"""
    print("\n🔬 Testing Corrosion Analysis...")
    
    try:
        from app.agent.bedrock_client import create_bedrock_analyzer
        
        # Sample inspection document content
        sample_content = """
        CORROSION INSPECTION REPORT
        
        Asset: Pipeline Section A-12
        Location: North Platform, Deck 3
        Inspector: John Smith, API 570 Certified
        Date: 2024-09-17
        
        FINDINGS:
        
        1. Component: Main Process Line (6" CS)
           Location: 10 feet from inlet manifold
           Defect Type: External pitting corrosion
           Measurements:
           - Nominal wall thickness: 9.5mm
           - Measured thickness: 3.2mm
           - Pit depth: 6.3mm
           - Affected area: 25cm²
           
           Assessment: Severe pitting with 66% wall loss
           Recommendation: Immediate repair required
           
        2. Component: Pump Discharge Flange
           Location: P-101 outlet
           Defect Type: General corrosion
           Measurements:
           - Wall thickness: 12.0mm (nominal 12.7mm)
           - Uniform loss: 0.7mm
           
           Assessment: Minor general corrosion, within limits
           Recommendation: Monitor at next inspection
        """
        
        # Create analyzer
        analyzer = create_bedrock_analyzer()
        
        # Perform analysis
        print("   Analyzing sample inspection document...")
        result = analyzer.analyze_document(sample_content, "test_inspection.pdf")
        
        # Display results
        print(f"✅ Analysis completed successfully!")
        
        # Check if we got structured results
        if "findings" in result:
            findings = result["findings"]
            print(f"   📋 Findings: {len(findings)} identified")
            
            for i, finding in enumerate(findings[:2], 1):  # Show first 2 findings
                print(f"   {i}. {finding.get('component', 'Unknown')}")
                print(f"      Severity: {finding.get('severity', 'Unknown')}")
                print(f"      Mechanism: {finding.get('damage_mechanism', 'Unknown')}")
        
        if "summary" in result:
            summary = result["summary"]
            print(f"   📊 Summary:")
            print(f"      Total findings: {summary.get('total_findings', 0)}")
            print(f"      Critical: {summary.get('critical_count', 0)}")
            print(f"      High: {summary.get('high_count', 0)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in corrosion analysis: {e}")
        return False

def test_api_integration():
    """Test API integration with real Bedrock"""
    print("\n🌐 Testing API Integration...")
    
    try:
        import requests
        
        # Test health endpoint
        response = requests.get("http://localhost:8000/health", timeout=10)
        
        if response.status_code == 200:
            health_data = response.json()
            print(f"✅ API is healthy")
            print(f"   Status: {health_data.get('status')}")
            print(f"   AWS Region: {health_data.get('aws_region')}")
            
            # Check if Bedrock mode is enabled
            bedrock_enabled = os.getenv("USE_REAL_BEDROCK", "false").lower() == "true"
            print(f"   Real Bedrock: {'✅ Enabled' if bedrock_enabled else '❌ Disabled (demo mode)'}")
            
            return True
        else:
            print(f"❌ API health check failed: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ API server not running. Start with: uvicorn app.api.main:app --reload --port 8000")
        return False
    except Exception as e:
        print(f"❌ Error testing API: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 AWS Bedrock Integration Test Suite")
    print("=" * 50)
    
    # Check environment
    aws_region = os.getenv("AWS_REGION", "us-east-1")
    use_real_bedrock = os.getenv("USE_REAL_BEDROCK", "false")
    
    print(f"Environment Configuration:")
    print(f"  AWS_REGION: {aws_region}")
    print(f"  USE_REAL_BEDROCK: {use_real_bedrock}")
    print()
    
    # Run tests
    tests = [
        ("Bedrock Connection", test_bedrock_connection),
        ("Corrosion Analysis", test_corrosion_analysis),
        ("API Integration", test_api_integration)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            success = test_func()
            results.append((test_name, success))
        except KeyboardInterrupt:
            print("\n⚠️  Tests interrupted by user")
            break
        except Exception as e:
            print(f"❌ Unexpected error in {test_name}: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 Test Results Summary:")
    
    passed = 0
    for test_name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"  {test_name}: {status}")
        if success:
            passed += 1
    
    print(f"\nOverall: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 All tests passed! Real Bedrock integration is working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Check AWS credentials and configuration.")
        return 1

if __name__ == "__main__":
    exit(main())
