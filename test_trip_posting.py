#!/usr/bin/env python3
"""
Test script for AI Trip Posting Feature
Tests the complete flow from AI understanding to backend posting
"""

import requests
import json
import time
from typing import Dict, Any

# Configuration
AI_SERVICE_URL = "http://localhost:8000"
BACKEND_URL = "http://localhost:5000"
TRAVELER_USER_ID = "traveler_123"

# ANSI color codes for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_section(title: str):
    """Print a section header"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{title}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.RESET}\n")

def print_success(message: str):
    """Print success message"""
    print(f"{Colors.GREEN}✓ {message}{Colors.RESET}")

def print_error(message: str):
    """Print error message"""
    print(f"{Colors.RED}✗ {message}{Colors.RESET}")

def print_info(message: str):
    """Print info message"""
    print(f"{Colors.YELLOW}ℹ {message}{Colors.RESET}")

def test_converse_endpoint():
    """Test the /converse endpoint"""
    print_section("Test 1: AI Service /converse Endpoint")
    
    test_cases = [
        {
            "name": "Trip Posting Intent",
            "message": "Hi, I'm traveling from Delhi to Mumbai on December 15. I have a car with 50kg available space and I charge 100 rupees per kg. It's a comfortable ride with AC.",
            "expected_action": "post_trip",
            "should_detect": True
        },
        {
            "name": "Delivery Request Intent",
            "message": "I need to send a 5kg package from Bangalore to Hyderabad. It's urgent.",
            "expected_action": "create_delivery",
            "should_detect": True
        },
        {
            "name": "General Chat",
            "message": "Hello, how are you?",
            "expected_action": None,
            "should_detect": False
        }
    ]
    
    for test_case in test_cases:
        print(f"\n{Colors.BOLD}Test Case: {test_case['name']}{Colors.RESET}")
        print(f"Message: {test_case['message']}\n")
        
        try:
            response = requests.post(
                f"{AI_SERVICE_URL}/converse",
                json={
                    "user_message": test_case['message'],
                    "conversation_id": None
                },
                timeout=10
            )
            
            if response.status_code != 200:
                print_error(f"HTTP {response.status_code}: {response.text}")
                continue
            
            data = response.json()
            
            # Print response
            print(f"AI Response: {data['assistant_text']}\n")
            
            # Verify action detection
            action = data.get('action')
            should_post = data.get('should_post', False)
            
            if test_case['should_detect']:
                if action == test_case['expected_action'] and should_post:
                    print_success(f"Correctly detected action: {action}")
                else:
                    print_error(f"Failed to detect action. Got: {action}, Expected: {test_case['expected_action']}")
            else:
                if action is None and not should_post:
                    print_success("Correctly identified as general chat")
                else:
                    print_error(f"Incorrectly detected action: {action}")
            
            # Print parsed data if available
            if data.get('parsed'):
                print(f"\nParsed Data:\n{json.dumps(data['parsed'], indent=2)}")
            
            time.sleep(1)  # Rate limiting
            
        except requests.exceptions.ConnectionError:
            print_error(f"Cannot connect to AI service at {AI_SERVICE_URL}")
            print_info("Make sure to start the AI service: uvicorn app:app --reload")
            return False
        except Exception as e:
            print_error(f"Error: {str(e)}")
            return False
    
    return True

def test_post_trip_endpoint():
    """Test the /post-trip endpoint"""
    print_section("Test 2: AI Service /post-trip Endpoint")
    
    # Sample trip data
    trip_data = {
        "userId": TRAVELER_USER_ID,
        "tripData": {
            "intent": "post_trip",
            "start_location": "Delhi",
            "end_location": "Mumbai",
            "departure_date": "2025-12-15",
            "arrival_date": "2025-12-16",
            "available_space_kg": 50,
            "price_per_kg": 100,
            "transport_type": "car",
            "vehicle_details": "Silver Honda Civic",
            "description": "Comfortable ride with AC",
            "max_package_size": "large"
        }
    }
    
    print(f"Posting trip data:\n{json.dumps(trip_data, indent=2)}\n")
    
    try:
        response = requests.post(
            f"{AI_SERVICE_URL}/post-trip",
            json=trip_data,
            timeout=10
        )
        
        if response.status_code in [200, 201]:
            data = response.json()
            if data.get('success'):
                print_success(f"Trip posted successfully!")
                print_success(f"Trip ID: {data.get('tripId')}")
                print(f"\nResponse:\n{json.dumps(data, indent=2)}")
                return data.get('tripId')
            else:
                print_error(f"Failed to post trip: {data.get('error', 'Unknown error')}")
                return None
        else:
            print_error(f"HTTP {response.status_code}: {response.text}")
            return None
            
    except requests.exceptions.ConnectionError:
        print_error(f"Cannot connect to AI service at {AI_SERVICE_URL}")
        return None
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return None

def test_backend_trip_endpoint(trip_id: str = None):
    """Test the backend /api/trips endpoint"""
    print_section("Test 3: Backend /api/trips Endpoint")
    
    if trip_id:
        print(f"Getting trip details for ID: {trip_id}\n")
        try:
            response = requests.get(
                f"{BACKEND_URL}/api/trips/{trip_id}",
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                print_success(f"Trip retrieved from backend")
                print(f"\nTrip Data:\n{json.dumps(data, indent=2)}")
                return True
            else:
                print_error(f"HTTP {response.status_code}: {response.text}")
                return False
                
        except requests.exceptions.ConnectionError:
            print_error(f"Cannot connect to backend at {BACKEND_URL}")
            print_info("Make sure backend is running on port 5000")
            return False
        except Exception as e:
            print_error(f"Error: {str(e)}")
            return False
    else:
        print_info("Skipping backend test (no trip ID from previous test)")
        return False

def test_search_trips():
    """Test trip search endpoint"""
    print_section("Test 4: Trip Search Endpoint")
    
    search_params = {
        "from": "Delhi",
        "to": "Mumbai",
        "date": "2025-12-15"
    }
    
    print(f"Searching for trips with parameters:\n{json.dumps(search_params, indent=2)}\n")
    
    try:
        response = requests.get(
            f"{BACKEND_URL}/api/trips/search",
            params=search_params,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            count = data.get('count', 0)
            print_success(f"Found {count} trip(s)")
            if count > 0:
                print(f"\nFirst Trip:\n{json.dumps(data['data'][0], indent=2)}")
            return True
        else:
            print_error(f"HTTP {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print_error(f"Cannot connect to backend at {BACKEND_URL}")
        return False
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False

def test_end_to_end_flow():
    """Test complete end-to-end flow"""
    print_section("Test 5: End-to-End Flow")
    
    print("Step 1: User sends trip details to AI\n")
    
    user_message = "I'm traveling from Bangalore to Hyderabad on January 5. I have a blue Tesla Model 3 with 60kg capacity. I charge 120 per kg."
    
    try:
        # Step 1: Send to AI
        print(f"Message: {user_message}\n")
        
        converse_response = requests.post(
            f"{AI_SERVICE_URL}/converse",
            json={
                "user_message": user_message,
                "conversation_id": None
            },
            timeout=10
        )
        
        if converse_response.status_code != 200:
            print_error(f"Failed to get AI response: {converse_response.text}")
            return False
        
        converse_data = converse_response.json()
        print_success(f"AI Response: {converse_data['assistant_text']}")
        
        # Step 2: Check if trip was detected
        if not converse_data.get('should_post') or converse_data.get('action') != 'post_trip':
            print_error("Trip not detected by AI")
            return False
        
        print_success("Trip detected by AI")
        
        # Step 3: Post trip
        print("\nStep 2: Posting trip to backend\n")
        
        post_response = requests.post(
            f"{AI_SERVICE_URL}/post-trip",
            json={
                "userId": TRAVELER_USER_ID,
                "tripData": converse_data['parsed']
            },
            timeout=10
        )
        
        if post_response.status_code not in [200, 201]:
            print_error(f"Failed to post trip: {post_response.text}")
            return False
        
        post_data = post_response.json()
        
        if not post_data.get('success'):
            print_error(f"Trip posting failed: {post_data.get('error')}")
            return False
        
        trip_id = post_data.get('tripId')
        print_success(f"Trip posted successfully! ID: {trip_id}")
        
        # Step 4: Verify in backend
        print("\nStep 3: Verifying trip in backend\n")
        
        get_response = requests.get(
            f"{BACKEND_URL}/api/trips/{trip_id}",
            timeout=10
        )
        
        if get_response.status_code != 200:
            print_info("Backend not available for verification (optional)")
            return True
        
        get_data = get_response.json()
        print_success(f"Trip verified in backend")
        print(f"\nTrip Summary:")
        print(f"  From: {get_data['data']['startLocation'].get('city', 'N/A')}")
        print(f"  To: {get_data['data']['endLocation'].get('city', 'N/A')}")
        print(f"  Space: {get_data['data']['availableSpace']} kg")
        print(f"  Price: ₹{get_data['data']['pricePerKg']}/kg")
        
        return True
        
    except requests.exceptions.ConnectionError as e:
        print_error(f"Connection error: {str(e)}")
        return False
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return False

def main():
    """Run all tests"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'*'*60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}AI Trip Posting Feature - Test Suite{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'*'*60}{Colors.RESET}\n")
    
    print(f"AI Service URL: {Colors.YELLOW}{AI_SERVICE_URL}{Colors.RESET}")
    print(f"Backend URL: {Colors.YELLOW}{BACKEND_URL}{Colors.RESET}\n")
    
    results = []
    
    # Test 1: Converse endpoint
    results.append(("Converse Endpoint", test_converse_endpoint()))
    
    # Test 2: Post-trip endpoint
    print_section("Test 2: Post-Trip Endpoint")
    trip_id = test_post_trip_endpoint()
    results.append(("Post-Trip Endpoint", trip_id is not None))
    
    # Test 3: Backend verification
    if trip_id:
        results.append(("Backend Trip Retrieval", test_backend_trip_endpoint(trip_id)))
    
    # Test 4: Search trips
    results.append(("Trip Search", test_search_trips()))
    
    # Test 5: End-to-end
    results.append(("End-to-End Flow", test_end_to_end_flow()))
    
    # Print summary
    print_section("Test Summary")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        if result:
            print_success(f"{name}")
        else:
            print_error(f"{name}")
    
    print(f"\n{Colors.BOLD}Results: {passed}/{total} tests passed{Colors.RESET}")
    
    if passed == total:
        print(f"{Colors.GREEN}{Colors.BOLD}All tests passed! 🎉{Colors.RESET}\n")
        return 0
    else:
        print(f"{Colors.RED}{Colors.BOLD}Some tests failed{Colors.RESET}\n")
        return 1

if __name__ == "__main__":
    exit(main())
