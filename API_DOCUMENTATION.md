# AI Trip Posting System - API Documentation

## Overview

The AI Trip Posting API provides REST endpoints for conversational trip posting and management. Users describe their trips in natural language, and the AI extracts structured data and posts it to the backend.

## Base URL

```
http://localhost:8000
```

---

## 1. Conversation API

### POST /converse

Process user messages and detect trip posting intents.

**Purpose:**
- Accept user messages in natural language
- Maintain conversation history
- Detect trip posting or delivery creation intents
- Extract structured trip/delivery data

**Request**

```http
POST /converse HTTP/1.1
Host: localhost:8000
Content-Type: application/json

{
  "user_message": "I'm traveling from Delhi to Mumbai on December 15",
  "conversation_id": null
}
```

**Request Parameters**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `user_message` | string | Yes | User's message describing trip/delivery |
| `conversation_id` | string | No | ID of existing conversation for multi-turn (null creates new) |

**Response**

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "conversation_id": "conv_1702194012456",
  "assistant_text": "Great! I've noted you're traveling from Delhi to Mumbai on Dec 15...",
  "parsed": {
    "intent": "post_trip",
    "start_location": "Delhi",
    "end_location": "Mumbai",
    "departure_date": "2025-12-15",
    "arrival_date": null,
    "available_space_kg": null,
    "price_per_kg": null,
    "transport_type": null,
    "vehicle_details": null,
    "description": null,
    "max_package_size": null
  },
  "timestamp": 1702194012.456789,
  "action": "post_trip",
  "should_post": false
}
```

**Response Fields**

| Field | Type | Description |
|-------|------|-------------|
| `conversation_id` | string | Unique conversation identifier (save for multi-turn) |
| `assistant_text` | string | AI's conversational response |
| `parsed` | object | Extracted structured data (if intent detected) |
| `timestamp` | float | Server timestamp of response |
| `action` | string | Detected action: "post_trip", "create_delivery", or null |
| `should_post` | boolean | Whether data is complete enough to post |

**Example: Multi-turn Conversation**

```python
import requests

# First message - detect intent
response1 = requests.post('http://localhost:8000/converse', json={
    "user_message": "I'm traveling from Delhi to Mumbai",
    "conversation_id": None
})

data1 = response1.json()
conv_id = data1['conversation_id']

# Follow-up - ask for more details
response2 = requests.post('http://localhost:8000/converse', json={
    "user_message": "I have 50kg space and I charge 100 per kg",
    "conversation_id": conv_id
})

data2 = response2.json()
# Now more fields will be populated based on context
```

**Error Responses**

```json
// Invalid input
{
  "detail": "user_message is required"
}

// Server error
{
  "detail": "OpenAI API key not configured"
}
```

---

## 2. Trip Posting API

### POST /post-trip

Post extracted trip data to the backend.

**Purpose:**
- Convert AI-extracted trip data to backend format
- Validate trip information
- Send to backend for storage
- Return trip ID for reference

**Request**

```http
POST /post-trip HTTP/1.1
Host: localhost:8000
Content-Type: application/json

{
  "userId": "traveler_123",
  "tripData": {
    "intent": "post_trip",
    "start_location": "Delhi",
    "end_location": "Mumbai",
    "departure_date": "2025-12-15",
    "arrival_date": null,
    "available_space_kg": 50,
    "price_per_kg": 100,
    "transport_type": "car",
    "vehicle_details": "Silver Honda Civic",
    "description": "Comfortable AC ride",
    "max_package_size": "large"
  }
}
```

**Request Parameters**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `userId` | string | Yes | Traveler's user ID from auth system |
| `tripData` | object | Yes | Extracted trip data from /converse endpoint |

**Response - Success**

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "success": true,
  "tripId": "trip_abc123def456",
  "message": "Trip posted successfully!",
  "error": null
}
```

**Response - Failure**

```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "success": false,
  "tripId": null,
  "message": "Failed to post trip to backend",
  "error": "Backend returned 500: Database connection failed"
}
```

**Response Fields**

| Field | Type | Description |
|-------|------|-------------|
| `success` | boolean | Whether trip was posted successfully |
| `tripId` | string | ID of created trip (null if failed) |
| `message` | string | Human-readable status message |
| `error` | string | Error details if failed (null if successful) |

---

## Complete Workflow Example

### End-to-End Trip Posting Flow

```python
import requests
import json

API_URL = "http://localhost:8000"
BACKEND_API = "http://localhost:5000"
USER_ID = "traveler_123"

def post_trip_from_user_input(user_input: str):
    """Complete workflow: input -> AI -> post -> backend"""
    
    print(f"User: {user_input}\n")
    
    # Step 1: Send to AI service
    print("Step 1: Processing with AI...")
    converse_response = requests.post(
        f"{API_URL}/converse",
        json={
            "user_message": user_input,
            "conversation_id": None
        }
    )
    
    if converse_response.status_code != 200:
        print(f"ERROR: {converse_response.text}")
        return False
    
    data = converse_response.json()
    
    print(f"AI: {data['assistant_text']}\n")
    print(f"Detected action: {data.get('action')}")
    print(f"Parsed data: {json.dumps(data.get('parsed'), indent=2)}\n")
    
    # Step 2: Check if trip was detected
    if data['action'] != 'post_trip':
        print("Not a trip posting request")
        return False
    
    if not data['should_post']:
        print("Trip data incomplete - would need clarification")
        return False
    
    # Step 3: Post to backend
    print("Step 2: Posting to backend...")
    post_response = requests.post(
        f"{API_URL}/post-trip",
        json={
            "userId": USER_ID,
            "tripData": data['parsed']
        }
    )
    
    if post_response.status_code != 200:
        print(f"ERROR: {post_response.text}")
        return False
    
    result = post_response.json()
    
    if result['success']:
        print(f"✓ Trip posted! ID: {result['tripId']}")
        return True
    else:
        print(f"✗ Failed to post: {result['error']}")
        return False

# Test cases
test_inputs = [
    "I'm traveling from Bangalore to Hyderabad on January 5 with my car. I have 60kg space and charge 120 per kg.",
    "I'm going from Delhi to Mumbai next week",
    "I need to send a 5kg package from Pune to Goa",
]

for user_input in test_inputs:
    success = post_trip_from_user_input(user_input)
    print(f"Result: {'SUCCESS' if success else 'FAILED'}\n")
    print("-" * 80 + "\n")
```

---

## Data Models

### Trip Data Schema (AI Output)

```python
{
    "intent": str,              # "post_trip", "create_delivery", etc.
    "start_location": str|null, # e.g., "Delhi"
    "end_location": str|null,   # e.g., "Mumbai"
    "departure_date": str|null, # ISO date: "2025-12-15" or natural: "next week"
    "arrival_date": str|null,   # ISO date
    "available_space_kg": float|null,  # Weight capacity
    "price_per_kg": float|null,        # Pricing
    "transport_type": str|null, # "car", "bus", "train", "flight"
    "vehicle_details": str|null,       # e.g., "Honda Civic, AC"
    "description": str|null,           # Trip description
    "max_package_size": str|null,      # "small", "medium", "large"
    "contact_name": str|null,
    "contact_phone": str|null
}
```

### Backend Trip Format

```python
{
    "travelerId": str,
    "startLocation": {
        "address": str,
        "city": str,
        "state": str,
        "country": str,        # Always "India"
        "postalCode": str,
        "latitude": float,
        "longitude": float
    },
    "endLocation": {
        # Same structure as startLocation
    },
    "departureDate": str,      # ISO date
    "arrivalDate": str|null,   # ISO date
    "availableSpace": float,   # kg
    "maxPackageSize": str,     # "small", "medium", "large"
    "pricePerKg": float,
    "transportType": str,      # "car", "bus", "train", "flight"
    "status": str,             # "active", "completed", "cancelled"
    "description": str,
    "vehicleDetails": {
        "type": str,
        "details": str
    }
}
```

---

## Error Handling

### Common Error Scenarios

| Error | HTTP Code | Cause | Solution |
|-------|-----------|-------|----------|
| `OPENAI_API_KEY not set` | 500 | Missing API key | Set `OPENAI_API_KEY` in `.env` |
| `Connection refused` | N/A | Service not running | Start with `uvicorn app:app --reload` |
| `Backend error: 500` | 200 | Backend server error | Check backend logs |
| `Invalid conversation_id` | 200 | Wrong format/expired | Create new conversation with `conversation_id: null` |
| `JSON parsing failed` | 200 | Malformed data | Check user input clarity |

### Retry Strategy

```python
import time
from typing import Optional

def post_with_retry(
    endpoint: str,
    data: dict,
    max_retries: int = 3,
    backoff: float = 2.0
) -> Optional[dict]:
    """Post with exponential backoff retry"""
    
    for attempt in range(max_retries):
        try:
            response = requests.post(endpoint, json=data, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code >= 500:
                # Server error - retry
                if attempt < max_retries - 1:
                    wait_time = backoff ** attempt
                    print(f"Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    continue
            else:
                # Client error - don't retry
                return response.json()
                
        except requests.exceptions.Timeout:
            if attempt < max_retries - 1:
                time.sleep(backoff ** attempt)
                continue
            raise
    
    return None
```

---

## Rate Limiting

Default limits:
- **5 requests per minute per conversation**
- **OpenAI API**: Subject to your account plan

To handle rate limiting:

```python
import time

def handle_rate_limit(response):
    """Handle rate limit response"""
    if response.status_code == 429:
        retry_after = int(response.headers.get('Retry-After', 60))
        print(f"Rate limited. Retrying after {retry_after}s")
        time.sleep(retry_after)
        return True
    return False
```

---

## Authentication (Optional)

For production, add Bearer token auth:

```python
headers = {
    "Authorization": "Bearer your-api-token",
    "Content-Type": "application/json"
}

response = requests.post(
    "http://localhost:8000/post-trip",
    json=data,
    headers=headers
)
```

---

## Testing Checklist

- [ ] API service starts without errors
- [ ] `/converse` detects trip posting intent
- [ ] `/converse` extracts all fields correctly
- [ ] `/post-trip` transforms data to backend format
- [ ] Backend receives data and creates trip
- [ ] Trip appears in search results
- [ ] Multi-turn conversations maintain context
- [ ] Error cases handled gracefully
- [ ] Rate limiting works
- [ ] Logs show correct trace of requests

---

## Support & Troubleshooting

See `AI_TRIP_POSTING_GUIDE.md` for:
- Setup instructions
- Environment configuration
- Production deployment
- Advanced features
- Troubleshooting guide
