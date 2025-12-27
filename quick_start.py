#!/usr/bin/env python3
"""
quick_start.py - Quick start guide and testing for AI Trip Posting System

This script:
1. Validates environment setup
2. Tests AI service connectivity
3. Runs example trips
4. Verifies data transformation
5. Tests backend integration
"""

import os
import sys
import json
import time
import requests
from typing import Dict, Any, Optional
from pathlib import Path

# ANSI Colors
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_header(text: str):
    """Print a header"""
    print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*70}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}{text.center(70)}{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.HEADER}{'='*70}{Colors.ENDC}\n")

def print_success(text: str):
    """Print success message"""
    print(f"{Colors.OKGREEN}✓{Colors.ENDC} {text}")

def print_error(text: str):
    """Print error message"""
    print(f"{Colors.FAIL}✗{Colors.ENDC} {text}")

def print_warning(text: str):
    """Print warning message"""
    print(f"{Colors.WARNING}⚠{Colors.ENDC} {text}")

def print_info(text: str):
    """Print info message"""
    print(f"{Colors.OKCYAN}ℹ{Colors.ENDC} {text}")

def check_environment():
    """Check if environment is properly configured"""
    print_header("Step 1: Environment Configuration Check")
    
    checks = {
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY"),
        "BACKEND_URL": os.getenv("BACKEND_URL", "http://localhost:5000"),
        "AI_SERVICE_HOST": os.getenv("AI_SERVICE_HOST", "127.0.0.1"),
        "AI_SERVICE_PORT": os.getenv("AI_SERVICE_PORT", "8000"),
    }
    
    all_good = True
    
    for key, value in checks.items():
        if value:
            masked = value[:10] + "..." if len(str(value)) > 10 else value
            print_success(f"{key}: {masked}")
        else:
            if key == "OPENAI_API_KEY":
                print_error(f"{key}: NOT SET - Create .env file with OpenAI key")
                all_good = False
            else:
                print_warning(f"{key}: Using default")
    
    # Check for .env file
    env_file = Path(".env")
    if env_file.exists():
        print_success(".env file found")
    else:
        print_warning(".env file not found - copy .env.example to .env and fill in values")
        all_good = False
    
    return all_good

def test_ai_service_connectivity():
    """Test connection to AI service"""
    print_header("Step 2: AI Service Connectivity Check")
    
    ai_url = "http://127.0.0.1:8000"
    
    print(f"Testing connection to {ai_url}...")
    
    try:
        # Try to get docs endpoint
        response = requests.get(f"{ai_url}/docs", timeout=5)
        
        if response.status_code == 200:
            print_success(f"Connected to AI service at {ai_url}")
            return True
        else:
            print_error(f"Service returned: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print_error(f"Cannot connect to {ai_url}")
        print_info("Make sure to start the service first:")
        print_info("  uvicorn app:app --reload")
        return False
    except Exception as e:
        print_error(f"Connection error: {str(e)}")
        return False

def test_simple_conversation():
    """Test a simple conversation"""
    print_header("Step 3: Simple Conversation Test")
    
    message = "I'm traveling from Delhi to Mumbai on December 20"
    
    print(f"Sending message: \"{message}\"")
    print()
    
    try:
        response = requests.post(
            "http://127.0.0.1:8000/converse",
            json={
                "user_message": message,
                "conversation_id": None
            },
            timeout=10
        )
        
        if response.status_code != 200:
            print_error(f"HTTP {response.status_code}: {response.text}")
            return False, None
        
        data = response.json()
        
        print(f"{Colors.OKCYAN}AI Response:{Colors.ENDC}")
        print(f"  {data['assistant_text']}\n")
        
        print(f"{Colors.OKCYAN}Detected Action:{Colors.ENDC}")
        print(f"  {data.get('action', 'None')}\n")
        
        if data.get('parsed'):
            print(f"{Colors.OKCYAN}Extracted Data:{Colors.ENDC}")
            for key, value in data['parsed'].items():
                if value:
                    print(f"  {key}: {value}")
        
        print()
        
        if data.get('should_post'):
            print_success("Trip detected and ready to post!")
        else:
            print_warning("Trip detected but may need more details")
        
        return True, data
        
    except requests.exceptions.Timeout:
        print_error("Request timeout - service may be slow")
        return False, None
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False, None

def test_detailed_conversation():
    """Test multi-turn conversation"""
    print_header("Step 4: Multi-Turn Conversation Test")
    
    conversation_id = None
    messages = [
        "I'm planning to travel from Bangalore to Hyderabad",
        "Departure is January 5, 2026",
        "I have a car with 50kg space",
        "I charge 120 per kg"
    ]
    
    for i, message in enumerate(messages, 1):
        print(f"Turn {i}: {message}")
        
        try:
            response = requests.post(
                "http://127.0.0.1:8000/converse",
                json={
                    "user_message": message,
                    "conversation_id": conversation_id
                },
                timeout=10
            )
            
            if response.status_code != 200:
                print_error(f"Failed: {response.text}")
                return False, None
            
            data = response.json()
            conversation_id = data['conversation_id']
            
            print(f"AI: {data['assistant_text'][:100]}...\n")
            
            time.sleep(0.5)  # Rate limiting
            
        except Exception as e:
            print_error(f"Error: {str(e)}")
            return False, None
    
    # Get final state
    response = requests.post(
        "http://127.0.0.1:8000/converse",
        json={
            "user_message": "Can you confirm all the trip details?",
            "conversation_id": conversation_id
        },
        timeout=10
    )
    
    data = response.json()
    
    print(f"{Colors.OKCYAN}Final Trip Data:{Colors.ENDC}")
    if data.get('parsed'):
        print(json.dumps(data['parsed'], indent=2))
    
    print()
    
    if data.get('should_post') and data.get('action') == 'post_trip':
        print_success("Complete trip data collected!")
        return True, data
    else:
        print_warning("Some trip data is still missing")
        return False, data

def test_trip_posting(parsed_data: Dict[str, Any]):
    """Test posting trip to backend"""
    print_header("Step 5: Trip Posting Test")
    
    if not parsed_data:
        print_warning("No parsed data available for posting")
        return False
    
    payload = {
        "userId": "test_traveler_123",
        "tripData": parsed_data
    }
    
    print(f"Posting trip data to backend...")
    print(f"Payload: {json.dumps(payload, indent=2)}\n")
    
    try:
        response = requests.post(
            "http://127.0.0.1:8000/post-trip",
            json=payload,
            timeout=10
        )
        
        if response.status_code != 200:
            print_error(f"HTTP {response.status_code}: {response.text}")
            return False
        
        result = response.json()
        
        if result['success']:
            print_success(f"Trip posted successfully!")
            print_success(f"Trip ID: {result['tripId']}")
            return True
        else:
            print_error(f"Failed to post: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False

def test_example_trips():
    """Test with various example trips"""
    print_header("Step 6: Example Trip Tests")
    
    examples = [
        {
            "name": "Simple Car Trip",
            "message": "I'm driving from Delhi to Jaipur on Dec 25. I have 60kg space and charge 150 per kg."
        },
        {
            "name": "Bike Trip",
            "message": "I'm riding my motorcycle from Pune to Goa this weekend. 15kg capacity, 200 per kg."
        },
        {
            "name": "Bus Trip",
            "message": "I operate a bus route from Mumbai to Bangalore. Monthly trip, 1000kg capacity, 80 per kg."
        },
    ]
    
    results = []
    
    for example in examples:
        print(f"\n{Colors.BOLD}Test: {example['name']}{Colors.ENDC}")
        print(f"Message: {example['message']}\n")
        
        try:
            response = requests.post(
                "http://127.0.0.1:8000/converse",
                json={
                    "user_message": example['message'],
                    "conversation_id": None
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('should_post') and data.get('action') == 'post_trip':
                    print_success(f"Trip detected: {example['name']}")
                    results.append(True)
                else:
                    print_warning(f"Incomplete data: {example['name']}")
                    results.append(False)
            else:
                print_error(f"Request failed: {example['name']}")
                results.append(False)
            
            time.sleep(1)  # Rate limiting
            
        except Exception as e:
            print_error(f"Error: {str(e)}")
            results.append(False)
    
    passed = sum(results)
    total = len(results)
    
    print(f"\n{Colors.BOLD}Results: {passed}/{total} examples processed{Colors.ENDC}")
    return passed > 0

def print_next_steps():
    """Print next steps guide"""
    print_header("Next Steps")
    
    print(f"{Colors.BOLD}1. Set up environment:{Colors.ENDC}")
    print("   - Copy .env.example to .env")
    print("   - Add your OpenAI API key")
    print("   - Set backend URL if different from localhost:5000")
    
    print(f"\n{Colors.BOLD}2. Start the AI service:{Colors.ENDC}")
    print("   uvicorn app:app --reload")
    
    print(f"\n{Colors.BOLD}3. In another terminal, run tests:{Colors.ENDC}")
    print("   python test_trip_posting.py")
    
    print(f"\n{Colors.BOLD}4. Integrate with frontend:{Colors.ENDC}")
    print("   Use the /converse and /post-trip endpoints")
    print("   See API_DOCUMENTATION.md for examples")
    
    print(f"\n{Colors.BOLD}5. Deployment:{Colors.ENDC}")
    print("   See AI_TRIP_POSTING_GUIDE.md for production setup")
    
    print(f"\n{Colors.BOLD}Documentation:{Colors.ENDC}")
    print("   - AI_TRIP_POSTING_GUIDE.md - Complete setup and features")
    print("   - API_DOCUMENTATION.md - API endpoints and examples")
    print("   - test_trip_posting.py - Comprehensive test suite")

def main():
    """Run all checks and tests"""
    print_header("AI Trip Posting System - Quick Start")
    
    results = {
        "environment": False,
        "connectivity": False,
        "simple_conversation": False,
        "detailed_conversation": False,
        "trip_posting": False,
        "examples": False,
    }
    
    # Step 1: Environment
    results["environment"] = check_environment()
    
    if not results["environment"]:
        print_error("Environment check failed")
        print_info("Please set up your .env file before proceeding")
        return 1
    
    # Step 2: Connectivity
    results["connectivity"] = test_ai_service_connectivity()
    
    if not results["connectivity"]:
        print_error("Service connectivity check failed")
        print_info("Start the service: uvicorn app:app --reload")
        return 1
    
    # Step 3: Simple conversation
    success, data = test_simple_conversation()
    results["simple_conversation"] = success
    
    # Step 4: Detailed conversation
    success, data = test_detailed_conversation()
    results["detailed_conversation"] = success
    
    if data and data.get('parsed'):
        # Step 5: Trip posting
        results["trip_posting"] = test_trip_posting(data['parsed'])
    
    # Step 6: Examples
    results["examples"] = test_example_trips()
    
    # Summary
    print_header("Test Summary")
    
    for test_name, result in results.items():
        if result:
            print_success(f"{test_name.replace('_', ' ').title()}")
        else:
            print_error(f"{test_name.replace('_', ' ').title()}")
    
    passed = sum(results.values())
    total = len(results)
    
    print(f"\n{Colors.BOLD}Total: {passed}/{total} checks passed{Colors.ENDC}\n")
    
    if passed == total:
        print_success("All checks passed! System is ready to use.")
    elif passed >= total - 1:
        print_warning("Most checks passed. Review failures above.")
    else:
        print_error("Multiple checks failed. Review setup.")
    
    # Next steps
    print_next_steps()
    
    return 0 if passed == total else 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}Interrupted by user{Colors.ENDC}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Colors.FAIL}Unexpected error: {str(e)}{Colors.ENDC}")
        sys.exit(1)
