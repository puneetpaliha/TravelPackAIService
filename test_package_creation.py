"""
Test script showing how to create and save package requests.

Two ways to save a package:
1. Via conversation (/converse) - natural conversation flow
2. Via direct creation (/create-package) - structured form
"""

import httpx
import json
import time

BASE_URL = "http://localhost:8000"

print("=" * 70)
print("PACKAGE CREATION TEST")
print("=" * 70)

# ============================================================================
# METHOD 1: DIRECT PACKAGE CREATION (Simplest - No conversation loop)
# ============================================================================
print("\n" + "=" * 70)
print("METHOD 1: DIRECT PACKAGE CREATION")
print("=" * 70)
print("\nUse this when you have all package details ready.")
print("No AI conversation needed - direct to save.\n")

package_payload = {
    "userId": "user_123",
    "description": "Laptop with charger",
    "category": "ELECTRONICS",
    "weight_kg": 2.5,
    "pickup_location": "Mumbai, Maharashtra",
    "delivery_location": "Delhi, Delhi",
    "pickup_date": "2025-12-20",
    "delivery_date": "2025-12-23",
    "value": 80000,
    "is_fragile": True,
    "requires_signature": True
}

print(f"Creating package:\n{json.dumps(package_payload, indent=2)}\n")

try:
    response = httpx.post(
        f"{BASE_URL}/create-package",
        json=package_payload,
        timeout=10
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ SUCCESS: {result['message']}")
        print(f"   Package ID: {result.get('packageId')}")
        print(f"   Package Data:\n{json.dumps(result.get('package_data'), indent=4)}\n")
    else:
        print(f"❌ FAILED: {response.status_code}")
        print(f"   Response: {response.text}\n")
except Exception as e:
    print(f"❌ Error: {e}\n")

# ============================================================================
# METHOD 2: VIA CONVERSATION (With AI extraction)
# ============================================================================
print("=" * 70)
print("METHOD 2: VIA CONVERSATION THEN POST")
print("=" * 70)
print("\nUse this for natural language input with AI extraction.\n")

# Step 1: Start conversation with package details
print("Step 1: Starting conversation with package details...")
converse_payload = {
    "user_message": "I need to send a laptop from Mumbai to Delhi. It's an electronics item, weighs 2.5kg, worth 80000 rupees, needs signature. Pickup on Dec 20, delivery by Dec 23."
}

try:
    response = httpx.post(
        f"{BASE_URL}/converse",
        json=converse_payload,
        timeout=10
    )
    
    if response.status_code == 200:
        result = response.json()
        conv_id = result['conversation_id']
        
        print(f"✅ Conversation created: {conv_id}")
        print(f"\nAssistant response:\n{result['assistant_text']}\n")
        print(f"Parsed data:\n{json.dumps(result.get('parsed'), indent=2)}\n")
        print(f"Should post: {result.get('should_post')}")
        print(f"Action: {result.get('action')}\n")
        
        # Step 2: If should_post is True, call /post-package
        if result.get('should_post') and result.get('parsed'):
            print("Step 2: Package ready! Posting to backend...\n")
            
            post_payload = {
                "userId": "user_123",
                "packageData": result['parsed']
            }
            
            response2 = httpx.post(
                f"{BASE_URL}/post-package",
                json=post_payload,
                timeout=10
            )
            
            if response2.status_code == 200:
                result2 = response2.json()
                print(f"✅ Package posted: {result2['message']}")
                print(f"   Package ID: {result2.get('packageId')}")
                print(f"   Tracking ID: {result2.get('trackingId')}\n")
            else:
                print(f"❌ Failed to post: {response2.status_code}\n")
        else:
            print("ℹ️  More information needed. Continue conversation with:\n")
            print("     POST /converse")
            print("     {\"user_message\": \"...\", \"conversation_id\": \"" + conv_id + "\"}\n")
    else:
        print(f"❌ Conversation failed: {response.status_code}\n")
except Exception as e:
    print(f"❌ Error: {e}\n")

# ============================================================================
# ENDPOINT SUMMARY
# ============================================================================
print("=" * 70)
print("ENDPOINT SUMMARY")
print("=" * 70)
print("""
POST /create-package
  - Direct package creation (no conversation)
  - Fast - for pre-filled forms or structured data
  - Returns: success, packageId, message
  - Use when: You have all package details ready

POST /converse
  - Natural language conversation with AI
  - Extracts structured data from user text
  - Returns: conversation_id, assistant_text, parsed, should_post
  - Use when: User provides natural language input

POST /post-package
  - Posts parsed package data to backend
  - Called after /converse if should_post=true
  - Returns: success, packageId, trackingId, message
  - Use when: Ready to save after conversation

GET /docs
  - Interactive API documentation
  - Try endpoints here: http://localhost:8000/docs
""")

print("=" * 70)
print("TEST COMPLETE")
print("=" * 70)
