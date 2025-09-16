#!/usr/bin/env python3
"""
Test script for ScamGuard AI functionality
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_protection_tips():
    """Test the protection tips endpoint"""
    print("🧪 Testing Protection Tips API...")
    try:
        response = requests.get(f"{BASE_URL}/api/protection-tips")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Protection tips loaded: {len(data['general_tips'])} general tips")
            print(f"✅ Phone safety tips: {len(data['phone_safety'])} tips")
            print(f"✅ Email safety tips: {len(data['email_safety'])} tips")
            print(f"✅ Online safety tips: {len(data['online_safety'])} tips")
            return True
        else:
            print(f"❌ Failed to get protection tips: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error testing protection tips: {e}")
        return False

def test_scam_types():
    """Test the scam types endpoint"""
    print("\n🧪 Testing Scam Types API...")
    try:
        response = requests.get(f"{BASE_URL}/api/scam-types")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Scam types loaded: {data['scam_types']}")
            print(f"✅ Red flags detected: {len(data['red_flags'])} flags")
            print(f"✅ Total patterns: {data['total_patterns']}")
            return True
        else:
            print(f"❌ Failed to get scam types: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error testing scam types: {e}")
        return False

def test_scam_detection():
    """Test the scam detection endpoint"""
    print("\n🧪 Testing Scam Detection API...")
    
    test_cases = [
        {
            "text": "Your account has been suspended. Click here immediately to verify your identity.",
            "type": "email",
            "expected_scam": True,
            "description": "Suspicious email with urgency"
        },
        {
            "text": "Congratulations! You won $1,000,000! Send $500 via gift cards to claim your prize.",
            "type": "phone",
            "expected_scam": True,
            "description": "Obvious lottery scam"
        },
        {
            "text": "Hello, this is your bank calling about your recent transaction. Can you verify your account number?",
            "type": "phone",
            "expected_scam": True,
            "description": "Bank verification scam"
        },
        {
            "text": "Thank you for your order. Your package will be delivered tomorrow between 9 AM and 5 PM.",
            "type": "email",
            "expected_scam": False,
            "description": "Legitimate delivery notification"
        },
        {
            "text": "Microsoft support calling. Your computer has a virus. We need remote access to fix it.",
            "type": "phone",
            "expected_scam": True,
            "description": "Tech support scam"
        }
    ]
    
    passed = 0
    total = len(test_cases)
    
    for i, test_case in enumerate(test_cases, 1):
        try:
            response = requests.post(
                f"{BASE_URL}/api/check-scam",
                json={"text": test_case["text"], "type": test_case["type"]}
            )
            
            if response.status_code == 200:
                data = response.json()
                is_scam = data["is_scam"]
                confidence = data["confidence"]
                red_flags = data["red_flags"]
                
                # Check if detection matches expectation
                if is_scam == test_case["expected_scam"]:
                    print(f"✅ Test {i}: {test_case['description']} - CORRECT (Confidence: {confidence:.2f})")
                    passed += 1
                else:
                    print(f"⚠️  Test {i}: {test_case['description']} - MISMATCH (Expected: {test_case['expected_scam']}, Got: {is_scam})")
                
                if red_flags:
                    print(f"   Red flags detected: {', '.join(red_flags)}")
                    
            else:
                print(f"❌ Test {i}: Failed to analyze - {response.status_code}")
                
        except Exception as e:
            print(f"❌ Test {i}: Error - {e}")
    
    print(f"\n📊 Scam Detection Results: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    return passed == total

def test_scam_reporting():
    """Test the scam reporting endpoint"""
    print("\n🧪 Testing Scam Reporting API...")
    try:
        report_data = {
            "type": "phone_scam",
            "description": "Received fake tech support call asking for remote access",
            "contact_info": "+1-555-0123",
            "amount_lost": 0.0
        }
        
        response = requests.post(f"{BASE_URL}/api/report-scam", json=report_data)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Scam report submitted successfully")
            print(f"✅ Report ID: {data['report_id']}")
            print(f"✅ Message: {data['message']}")
            return True
        else:
            print(f"❌ Failed to submit scam report: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error testing scam reporting: {e}")
        return False

def test_main_page():
    """Test if the main page loads"""
    print("\n🧪 Testing Main Page...")
    try:
        response = requests.get(f"{BASE_URL}/")
        if response.status_code == 200:
            content = response.text
            if "ScamGuard AI" in content and "scam" in content.lower():
                print("✅ Main page loads correctly with ScamGuard AI content")
                return True
            else:
                print("❌ Main page content doesn't match expected ScamGuard AI branding")
                return False
        else:
            print(f"❌ Failed to load main page: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error testing main page: {e}")
        return False

def main():
    """Run all tests"""
    print("🛡️  ScamGuard AI - Comprehensive Test Suite")
    print("=" * 50)
    
    # Wait for server to be ready
    print("⏳ Waiting for server to be ready...")
    time.sleep(2)
    
    tests = [
        test_main_page,
        test_protection_tips,
        test_scam_types,
        test_scam_detection,
        test_scam_reporting
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        time.sleep(1)  # Brief pause between tests
    
    print("\n" + "=" * 50)
    print(f"🎯 Overall Results: {passed}/{total} test suites passed ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("🎉 All tests passed! ScamGuard AI is working correctly.")
    else:
        print("⚠️  Some tests failed. Please check the implementation.")
    
    return passed == total

if __name__ == "__main__":
    main()
