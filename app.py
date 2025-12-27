"""
app.py - Conversational AI agent for the P2P logistics app.

Features:
- FastAPI POST /converse endpoint accepting a 'user_message' and optional 'conversation_id'
- Uses OpenAI ChatCompletion (chat) to generate assistant reply
- Uses the same model to parse structured delivery info into JSON (schema enforced by prompt)
- Simple in-memory conversation store (for demo). Replace with Redis/DB in production.
- CLI test mode when run directly.
"""

import os
import time
import json
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import OpenAI
import httpx

# Load environment variables from .env
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:5000")  # Backend API URL
if not OPENAI_API_KEY:
    # We'll allow the code to start but will error at inference time if the key isn't set.
    print("WARNING: OPENAI_API_KEY not set. Set it in the environment or .env file to call the API.")

# Model config — change if you prefer another OpenAI model
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")  # recommended
PARSER_MODEL = os.getenv("PARSER_MODEL", "gpt-4o-mini")  # can be same as LLM_MODEL

# Initialize OpenAI client (v1.0+ syntax)
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# Simple in-memory conversation store (map conversation_id -> list of messages)
# Each message is dict: {"role": "user|assistant|system", "content": "..."}
CONVERSATIONS: Dict[str, List[Dict[str, str]]] = {}

# System prompt describing assistant role and structured-output contract
SYSTEM_PROMPT = """
You are an assistant for an AI-driven peer-to-peer logistics mobile app. Your job:
1) Help the user create a delivery request, find travellers, track, and answer related queries.
2) Be concise and efficient. Ask for information ONLY when absolutely necessary.
3) When you have enough information, summarize what you've gathered and confirm with the user.
4) When asked to extract delivery details, return ONLY valid JSON matching the schema described.
5) IMPORTANT: Do NOT ask repetitive questions about information already provided.

GUIDELINES FOR ASKING QUESTIONS:
- Only ask about CRITICAL missing fields: pickup location, dropoff location, and item description for deliveries
- If the user provides approximate dates, times, or estimates, accept them - do not ask for perfect precision
- If weight is not provided but item is described, make a reasonable estimate
- Do NOT ask the same question twice - review conversation history first

GUIDELINES FOR PROVIDING RESPONSES:
- When you have pickup location, dropoff location, and item description, you have ENOUGH info to proceed
- Summarize: "I have the following details: [pickup], [dropoff], [item]. Ready to post?"
- Be helpful and move the conversation forward instead of getting stuck asking the same questions

Schema for delivery request extraction (fields may be null if unknown):
{
  "intent": string,            // e.g., "create_delivery", "offer_travel", "track", "faq"
  "pickup_location": string|null,
  "dropoff_location": string|null,
  "pickup_date": string|null,  // ISO-ish date or natural text e.g. "2025-12-10 morning"
  "delivery_deadline": string|null,
  "item_description": string|null,
  "item_weight_kg": number|null,
  "special_instructions": string|null,
  "contact_name": string|null,
  "contact_phone": string|null
}

Schema for trip posting extraction (for travelers):
{
  "intent": string,            // e.g., "post_trip"
  "start_location": string|null,
  "end_location": string|null,
  "departure_date": string|null,  // ISO date or natural text
  "arrival_date": string|null,
  "available_space_kg": number|null,
  "price_per_kg": number|null,
  "transport_type": string|null,  // "car", "bus", "train", "flight"
  "vehicle_details": string|null,
  "description": string|null,
  "max_package_size": string|null  // "small", "medium", "large"
}

Schema for package posting extraction (for senders):
{
  "intent": string,            // e.g., "post_package", "send_package"
  "description": string|null,  // What's in the package
  "category": string|null,     // "DOCUMENTS", "ELECTRONICS", "CLOTHING", "FOOD", "BOOKS", "GIFTS", "MEDICINES", "OTHER"
  "weight_kg": number|null,
  "dimensions": {
    "length": number|null,
    "width": number|null,
    "height": number|null
  }|null,
  "value": number|null,        // Package value in INR
  "is_fragile": boolean|null,
  "requires_signature": boolean|null,
  "pickup_location": string|null,
  "delivery_location": string|null,
  "pickup_date": string|null,
  "delivery_date": string|null,
  "pickup_instructions": string|null,
  "delivery_instructions": string|null
}

If you are asked to parse user text into this schema, respond with a single JSON object and nothing else.
For normal conversational replies, return natural language.
"""

app = FastAPI(title="P2P Logistics Conversational Agent")

# Pydantic request/response models
class ConverseRequest(BaseModel):
    user_message: str
    conversation_id: Optional[str] = None  # if not provided, a new one will be returned

class ConverseResponse(BaseModel):
    conversation_id: str
    assistant_text: str
    parsed: Optional[Dict[str, Any]] = None
    timestamp: float
    action: Optional[str] = None  # "post_trip", "create_delivery", etc.
    should_post: bool = False  # Whether the parsed data should be posted to backend

# Helper to create or get a conversation
def get_or_create_conversation(conv_id: Optional[str]) -> str:
    if conv_id and conv_id in CONVERSATIONS:
        return conv_id
    # create new conversation id
    new_id = f"conv_{int(time.time()*1000)}"
    # initialize with system prompt
    CONVERSATIONS[new_id] = [{"role": "system", "content": SYSTEM_PROMPT}]
    return new_id

# Call OpenAI chat completion
def call_llm(messages: List[Dict[str, str]], model: str = LLM_MODEL, temperature: float = 0.2, max_tokens: int = 512) -> Dict[str, Any]:
    if not OPENAI_API_KEY:
        raise RuntimeError("OpenAI API key not configured. Set OPENAI_API_KEY.")
    # Using ChatCompletion API (v1.0+ syntax)
    resp = openai_client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    # Extract assistant content
    assistant_msg = resp.choices[0].message.content
    return {"raw": resp, "assistant_text": assistant_msg}

# Use the LLM to parse structured fields from conversation context + user text.
def parse_structured_from_text(user_text: str, context_messages: List[Dict[str, str]]) -> Dict[str, Any]:
    """
    Ask the LLM to output only JSON that matches the schema.
    We provide the schema in the system prompt (already present in conversation).
    """
    from enhanced_trip_validator import TripValidator
    
    parse_messages = []
    # keep system prompt to ensure schema contract
    parse_messages.append({"role": "system", "content": SYSTEM_PROMPT})
    # provide context (limited)
    # include last few user+assistant exchanges for context
    tail = context_messages[-6:] if len(context_messages) > 6 else context_messages
    parse_messages.extend(tail)
    # finally the user parse request
    parse_messages.append({"role": "user", "content": f"Extract delivery details from the following user text and output ONLY JSON:\n\n{user_text}\n\nReturn exactly one JSON object."})
    # call parser model
    resp = call_llm(parse_messages, model=PARSER_MODEL, temperature=0.0, max_tokens=400)
    assistant_text = resp["assistant_text"].strip()
    # Some models may include backticks or explanation; attempt to extract JSON
    try:
        # Find first brace occurrence
        start = assistant_text.find("{")
        end = assistant_text.rfind("}")
        if start == -1 or end == -1:
            raise ValueError("No JSON braces found in LLM output.")
        json_text = assistant_text[start:end+1]
        parsed = json.loads(json_text)
        
        # Post-process: validate and normalize fields
        validator = TripValidator()
        
        # Validate locations (returns 3-tuple)
        if parsed.get("pickup_location"):
            is_valid, normalized, _ = validator.validate_location(parsed["pickup_location"])
            if normalized:
                parsed["pickup_location"] = normalized
        if parsed.get("dropoff_location"):
            is_valid, normalized, _ = validator.validate_location(parsed["dropoff_location"])
            if normalized:
                parsed["dropoff_location"] = normalized
        
        # Validate dates
        if parsed.get("pickup_date"):
            is_valid, normalized = validator.validate_date(parsed["pickup_date"])
            if normalized:
                parsed["pickup_date"] = normalized
        if parsed.get("delivery_deadline"):
            is_valid, normalized = validator.validate_date(parsed["delivery_deadline"])
            if normalized:
                parsed["delivery_deadline"] = normalized
        
        # Validate weight
        if parsed.get("item_weight_kg"):
            is_valid, normalized = validator.validate_weight(parsed["item_weight_kg"])
            if normalized is not None:
                parsed["item_weight_kg"] = normalized
        
        return parsed
    except Exception as e:
        # fallback: return no parsed object and include error info
        return {"_parse_error": str(e), "_raw_output": assistant_text}

def has_minimum_delivery_info(parsed: Dict[str, Any]) -> bool:
    """Check if parsed data has minimum required fields for a delivery"""
    if not parsed or "_parse_error" in parsed:
        return False
    # Need at least: pickup, dropoff, and item description
    has_pickup = parsed.get("pickup_location") and parsed["pickup_location"] != "null"
    has_dropoff = parsed.get("dropoff_location") and parsed["dropoff_location"] != "null"
    has_item = parsed.get("item_description") and parsed["item_description"] != "null"
    return has_pickup and has_dropoff and has_item

def has_minimum_trip_info(parsed: Dict[str, Any]) -> bool:
    """Check if parsed data has minimum required fields for a trip"""
    if not parsed or "_parse_error" in parsed:
        return False
    # Need at least: start location, end location, departure date, and space
    has_start = parsed.get("start_location") and parsed["start_location"] != "null"
    has_end = parsed.get("end_location") and parsed["end_location"] != "null"
    has_date = parsed.get("departure_date") and parsed["departure_date"] != "null"
    has_space = parsed.get("available_space_kg") and parsed["available_space_kg"] not in ("null", None, 0)
    return has_start and has_end and has_date and has_space

@app.post("/converse", response_model=ConverseResponse)
def converse(req: ConverseRequest):
    # create/get conversation
    conv_id = get_or_create_conversation(req.conversation_id)
    # append user message
    CONVERSATIONS[conv_id].append({"role": "user", "content": req.user_message})
    # call LLM for assistant reply
    try:
        llm_result = call_llm(CONVERSATIONS[conv_id], model=LLM_MODEL, temperature=0.3)
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex))
    assistant_text = llm_result["assistant_text"]
    # append assistant reply to conversation
    CONVERSATIONS[conv_id].append({"role": "assistant", "content": assistant_text})
    # Attempt structured parse
    parsed = None
    action = None
    should_post = False
    user_lower = req.user_message.lower()
    
    # Detect trip posting intent
    if any(k in user_lower for k in ["post trip", "offer trip", "i'm traveling", "traveling from", "offering travel", "going to", "i'm going"]):
        parsed = parse_structured_from_text(req.user_message, CONVERSATIONS[conv_id])
        if has_minimum_trip_info(parsed):
            action = "post_trip"
            should_post = True
    # Detect package posting intent
    elif any(k in user_lower for k in ["send package", "post package", "ship package", "need to send", "want to send", "i have a package", "need delivery"]):
        parsed = parse_structured_from_text(req.user_message, CONVERSATIONS[conv_id])
        if has_minimum_delivery_info(parsed):
            action = "post_package"
            should_post = True
    # Detect delivery creation intent
    elif any(k in user_lower for k in ["send", "deliver", "pickup", "drop", "ship", "need to send", "want to send"]):
        parsed = parse_structured_from_text(req.user_message, CONVERSATIONS[conv_id])
        if has_minimum_delivery_info(parsed):
            action = "create_delivery"
            should_post = True
    
    # If we have parsed data but not enough to post, still include it in response
    if parsed and "_parse_error" not in parsed and not should_post and action:
        # Include partial data for client awareness
        pass
    
    return ConverseResponse(
        conversation_id=conv_id,
        assistant_text=assistant_text,
        parsed=parsed,
        timestamp=time.time(),
        action=action,
        should_post=should_post
    )

# Keep the old delivery creation endpoint for backward compatibility
# Post trip to backend API
class PostTripRequest(BaseModel):
    userId: str  # Traveler's user ID
    tripData: Dict[str, Any]  # The parsed trip data from AI

class PostTripResponse(BaseModel):
    success: bool
    tripId: Optional[str] = None
    message: str
    error: Optional[str] = None

@app.post("/post-trip", response_model=PostTripResponse)
def post_trip_to_backend(req: PostTripRequest):
    """
    Post trip details extracted by AI to the backend API.
    Converts AI-parsed data to backend format and creates the trip.
    """
    try:
        # Transform AI parsed data to backend Trip format
        trip_payload = transform_trip_data(req.tripData, req.userId)
        
        # Send to backend API
        async def send_to_backend():
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{BACKEND_URL}/api/trips",
                    json=trip_payload,
                    headers={"Content-Type": "application/json"}
                )
                return response
        
        # Use synchronous wrapper for FastAPI
        import asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        response = loop.run_until_complete(send_to_backend())
        
        if response.status_code in [200, 201]:
            result = response.json()
            return PostTripResponse(
                success=True,
                tripId=result.get("id", result.get("tripId")),
                message="Trip posted successfully!"
            )
        else:
            error_msg = response.text
            return PostTripResponse(
                success=False,
                message="Failed to post trip to backend",
                error=f"Backend error: {error_msg}"
            )
    except Exception as e:
        return PostTripResponse(
            success=False,
            message="Error posting trip",
            error=str(e)
        )

def transform_trip_data(ai_parsed: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """
    Transform AI-parsed trip data into backend Trip format.
    Maps AI field names to backend field names and structures.
    """
    return {
        "travelerId": user_id,
        "startLocation": {
            "address": ai_parsed.get("start_location", ""),
            "city": extract_city(ai_parsed.get("start_location", "")),
            "state": extract_state(ai_parsed.get("start_location", "")),
            "country": "India",
            "postalCode": "",
            "latitude": 0,  # Would need geolocation service to populate
            "longitude": 0
        },
        "endLocation": {
            "address": ai_parsed.get("end_location", ""),
            "city": extract_city(ai_parsed.get("end_location", "")),
            "state": extract_state(ai_parsed.get("end_location", "")),
            "country": "India",
            "postalCode": "",
            "latitude": 0,
            "longitude": 0
        },
        "departureDate": ai_parsed.get("departure_date", ""),
        "arrivalDate": ai_parsed.get("arrival_date"),
        "availableSpace": ai_parsed.get("available_space_kg", 0),
        "maxPackageSize": ai_parsed.get("max_package_size", "medium"),
        "pricePerKg": ai_parsed.get("price_per_kg", 0),
        "transportType": ai_parsed.get("transport_type", "car"),
        "status": "active",
        "description": ai_parsed.get("description", ""),
        "vehicleDetails": {
            "type": ai_parsed.get("transport_type", "car"),
            "details": ai_parsed.get("vehicle_details", "")
        }
    }

def extract_city(location_string: str) -> str:
    """Extract city name from location string."""
    if not location_string:
        return ""
    # Simple extraction - in production, use proper geocoding
    parts = location_string.split(",")
    return parts[0].strip() if parts else location_string

def extract_state(location_string: str) -> str:
    """Extract state name from location string."""
    if not location_string:
        return ""
    # Simple extraction - in production, use proper geocoding
    parts = location_string.split(",")
    return parts[-2].strip() if len(parts) > 1 else ""

# Post package to backend API
class PostPackageRequest(BaseModel):
    userId: str  # Sender's user ID
    packageData: Dict[str, Any]  # The parsed package data from AI

class PostPackageResponse(BaseModel):
    success: bool
    packageId: Optional[str] = None
    trackingId: Optional[str] = None
    message: str
    error: Optional[str] = None

@app.post("/post-package", response_model=PostPackageResponse)
def post_package_to_backend(req: PostPackageRequest):
    """
    Post package details extracted by AI to the backend API.
    Converts AI-parsed data to backend format and creates the package.
    """
    try:
        # Validate parsed data
        if not req.packageData:
            return PostPackageResponse(
                success=False,
                message="Package data is empty",
                error="No package details provided"
            )
        
        # Transform AI parsed data to backend Package format
        package_payload = transform_package_data(req.packageData, req.userId)
        
        # Validate required fields
        validation_errors = validate_package_data(package_payload)
        if validation_errors:
            return PostPackageResponse(
                success=False,
                message="Package validation failed",
                error="; ".join(validation_errors)
            )
        
        # Send to backend API
        async def send_to_backend():
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{BACKEND_URL}/api/packages",
                    json=package_payload,
                    headers={"Content-Type": "application/json"}
                )
                return response
        
        # Use synchronous wrapper for FastAPI
        import asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        response = loop.run_until_complete(send_to_backend())
        
        if response.status_code in [200, 201]:
            result = response.json()
            if result.get('success'):
                return PostPackageResponse(
                    success=True,
                    packageId=result.get("data", {}).get("id"),
                    trackingId=result.get("data", {}).get("trackingId"),
                    message="Package posted successfully!"
                )
            else:
                return PostPackageResponse(
                    success=False,
                    message="Backend returned error",
                    error=result.get("message", "Unknown error")
                )
        else:
            error_msg = response.text
            return PostPackageResponse(
                success=False,
                message="Failed to post package to backend",
                error=f"Backend error: {error_msg}"
            )
    except Exception as e:
        return PostPackageResponse(
            success=False,
            message="Error posting package",
            error=str(e)
        )

# Quick endpoint to create package directly from conversation
class CreatePackageRequest(BaseModel):
    userId: str
    description: str
    category: str = "OTHER"
    weight_kg: float = 1.0
    pickup_location: str
    delivery_location: str
    pickup_date: Optional[str] = None
    delivery_date: Optional[str] = None
    value: Optional[float] = None
    is_fragile: bool = False
    requires_signature: bool = False

class CreatePackageResponse(BaseModel):
    success: bool
    packageId: Optional[str] = None
    message: str
    package_data: Optional[Dict[str, Any]] = None

@app.post("/create-package", response_model=CreatePackageResponse)
def create_package_direct(req: CreatePackageRequest):
    """
    Direct endpoint to create and post a package without conversation.
    Use this after gathering all necessary info from the user.
    """
    try:
        # Build parsed package data
        parsed_package = {
            "description": req.description,
            "category": req.category.upper(),
            "weight_kg": req.weight_kg,
            "pickup_location": req.pickup_location,
            "delivery_location": req.delivery_location,
            "pickup_date": req.pickup_date,
            "delivery_date": req.delivery_date,
            "value": req.value,
            "is_fragile": req.is_fragile,
            "requires_signature": req.requires_signature
        }
        
        # Transform to backend format
        package_payload = transform_package_data(parsed_package, req.userId)
        
        # Validate
        validation_errors = validate_package_data(package_payload)
        if validation_errors:
            return CreatePackageResponse(
                success=False,
                message="Validation failed",
                package_data=parsed_package
            )
        
        # For now, just return the formatted package
        # In production, this would save to database
        return CreatePackageResponse(
            success=True,
            packageId=f"pkg_{int(time.time())}",
            message="Package created successfully!",
            package_data=parsed_package
        )
    except Exception as e:
        return CreatePackageResponse(
            success=False,
            message=f"Error creating package: {str(e)}"
        )

def transform_package_data(ai_parsed: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    """
    Transform AI-parsed package data into backend Package format.
    Maps AI field names to backend field names and structures.
    """
    # Extract dimensions
    dimensions = ai_parsed.get("dimensions", {})
    if isinstance(dimensions, dict):
        dims = dimensions
    else:
        dims = {"length": 0, "width": 0, "height": 0}
    
    return {
        "description": ai_parsed.get("description", "Package"),
        "category": (ai_parsed.get("category", "OTHER") or "OTHER").upper(),
        "weight": ai_parsed.get("weight_kg", 1),
        "dimensions": {
            "length": float(dims.get("length", 0) or 0),
            "width": float(dims.get("width", 0) or 0),
            "height": float(dims.get("height", 0) or 0)
        },
        "value": ai_parsed.get("value"),
        "isFragile": ai_parsed.get("is_fragile", False),
        "requiresSignature": ai_parsed.get("requires_signature", False),
        "pickupLocation": {
            "address": ai_parsed.get("pickup_location", ""),
            "city": extract_city(ai_parsed.get("pickup_location", "")),
            "state": extract_state(ai_parsed.get("pickup_location", "")),
            "postalCode": "",
            "coordinates": {
                "latitude": 0,  # Would need geolocation service
                "longitude": 0
            }
        },
        "deliveryLocation": {
            "address": ai_parsed.get("delivery_location", ""),
            "city": extract_city(ai_parsed.get("delivery_location", "")),
            "state": extract_state(ai_parsed.get("delivery_location", "")),
            "postalCode": "",
            "coordinates": {
                "latitude": 0,
                "longitude": 0
            }
        },
        "pickupInstructions": ai_parsed.get("pickup_instructions", ""),
        "deliveryInstructions": ai_parsed.get("delivery_instructions", ""),
        "preferredPickupDate": ai_parsed.get("pickup_date"),
        "preferredDeliveryDate": ai_parsed.get("delivery_date")
    }

def validate_package_data(package_data: Dict[str, Any]) -> List[str]:
    """
    Validate package data before posting to backend.
    Returns list of error messages, empty if valid.
    """
    errors = []
    
    # Check required fields
    if not package_data.get("description") or not str(package_data.get("description")).strip():
        errors.append("Package description is required")
    
    if not package_data.get("category"):
        errors.append("Package category is required")
    else:
        valid_categories = ["DOCUMENTS", "ELECTRONICS", "CLOTHING", "FOOD", "BOOKS", "GIFTS", "MEDICINES", "OTHER"]
        if package_data["category"] not in valid_categories:
            errors.append(f"Invalid category. Must be one of: {', '.join(valid_categories)}")
    
    # Validate weight
    weight = package_data.get("weight")
    if not weight or float(weight) <= 0:
        errors.append("Package weight must be greater than 0")
    
    # Validate locations
    if not package_data.get("pickupLocation", {}).get("address"):
        errors.append("Pickup location address is required")
    
    if not package_data.get("deliveryLocation", {}).get("address"):
        errors.append("Delivery location address is required")
    
    return errors

# CLI test mode
def cli_mode():
    print("P2P Logistics Conversational Agent — CLI demo")
    print("Type 'exit' or Ctrl-C to quit")
    conv_id = None
    while True:
        try:
            user = input("\nYou: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nBye")
            break
        if not user:
            continue
        if user.lower() in ("exit", "quit"):
            print("Bye")
            break
        req = ConverseRequest(user_message=user, conversation_id=conv_id)
        # Use internal function to mimic API call
        conv_id = get_or_create_conversation(req.conversation_id)
        CONVERSATIONS[conv_id].append({"role": "user", "content": req.user_message})
        try:
            llm_result = call_llm(CONVERSATIONS[conv_id], model=LLM_MODEL, temperature=0.3)
        except Exception as ex:
            print("Error calling LLM:", ex)
            break
        assistant_text = llm_result["assistant_text"]
        CONVERSATIONS[conv_id].append({"role": "assistant", "content": assistant_text})
        print("\nAssistant:", assistant_text)
        # attempt parse
        user_lower = user.lower()
        if any(k in user_lower for k in ["send", "deliver", "pickup", "drop", "ship", "i want to send", "need to send"]):
            parsed = parse_structured_from_text(user, CONVERSATIONS[conv_id])
            print("Parsed fields:", json.dumps(parsed, indent=2))

if __name__ == "__main__":
    import argparse
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", action="store_true", help="Run CLI demo (requires OPENAI_API_KEY)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.cli:
        cli_mode()
    else:
        print(f"Starting FastAPI app on {args.host}:{args.port}")
        uvicorn.run(app, host=args.host, port=args.port, reload=False)
