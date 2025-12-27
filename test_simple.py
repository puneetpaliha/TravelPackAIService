#!/usr/bin/env python3
"""
Simple test script to verify AI trip posting system
"""

import requests
import json
import sys

API_URL = "http://localhost:8000"

def test_converse():
    """Test the /converse endpoint"""
    print("\n" + "="*60)
    print("Testing /converse endpoint")
    print("="*60)
    
    payload = {
        "user_message": "I'm traveling from Delhi to Mumbai on December 20. I have a car with 50kg space and charge 100 per kg.",
        "conversation_id": None
    }
    
    print("\nSending request:")
    print(json.dumps(payload, indent=2))
    
    try:
        response = requests.post(
            f"{API_URL}/converse",
            json=payload,
            timeout=15
        )
        
        print(f"\nStatus Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("\n✓ SUCCESS!")
            print("\nAI Response:")
            print(f"  {data.get('assistant_text', 'N/A')}")
            print("\nAction Detected:")
            print(f"  {data.get('action', 'None')}")
            print("\nShould Post:")
            print(f"  {data.get('should_post', False)}")
            print("\nParsed Data:")
            if data.get('parsed'):
                print(json.dumps(data['parsed'], indent=2))
            return data
        else:
            print("\n✗ ERROR!")
            print(f"Response: {response.text}")
            return None
            
    except requests.exceptions.ConnectionError:
        print("\n✗ Connection Error!")
        print("Make sure the service is running:")
        print("  uvicorn app:app --reload")
        return None
    except requests.exceptions.Timeout:
        print("\n✗ Timeout Error!")
        print("The service is taking too long to respond")
        return None
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        return None

def test_post_trip(parsed_data):
    """Test the /post-trip endpoint"""
    print("\n" + "="*60)
    print("Testing /post-trip endpoint")
    print("="*60)
    
    if not parsed_data:
        print("\n⚠ No parsed data available")
        print("Cannot test /post-trip without data from /converse")
        return
    
    payload = {
        "userId": "test_user_123",
        "tripData": parsed_data
    }
    
    print("\nSending request:")
    print(json.dumps(payload, indent=2))
    
    try:
        response = requests.post(
            f"{API_URL}/post-trip",
            json=payload,
            timeout=15
        )
        
        print(f"\nStatus Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("\n✓ SUCCESS!")
            print(json.dumps(data, indent=2))
            return data
        else:
            print("\n⚠ Note:")
            print("This may be expected if backend is not running")
            print(f"Response: {response.text}")
            return None
            
    except requests.exceptions.ConnectionError:
        print("\n✗ Connection Error!")
        return None
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        return None

def main():
    print("\n╔" + "="*58 + "╗")
    print("║  AI TRIP POSTING SYSTEM - TEST SCRIPT                  ║")
    print("╚" + "="*58 + "╝")
    
    # Test 1: Converse
    result = test_converse()
    
    if result and result.get('parsed'):
        # Test 2: Post Trip (optional - backend may not be running)
        test_post_trip(result['parsed'])
    
    print("\n" + "="*60)
    print("Test Complete!")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
