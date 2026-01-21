"""
TravelPack MCP Server with LangChain
Implements Model Context Protocol server for TravelPack AI service
Wraps backend API with standardized MCP interface + conversation memory
"""

import json
import logging
import httpx
from typing import Any, Dict, Optional, List
from enum import Enum
from datetime import datetime

# Import LangChain components
from langchain.memory import ConversationBufferMemory
from langchain.schema.messages import HumanMessage, AIMessage

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# CONFIGURATION
# ============================================================================

BACKEND_BASE_URL = "http://localhost:5000"
DEFAULT_USER_ID = "test-user"
BACKEND_TIMEOUT = 30.0  # seconds

# ============================================================================
# LANGCHAIN CONVERSATION MANAGER
# ============================================================================

class MCPConversationManager:
    """Manages conversations per user using LangChain at MCP level"""
    
    def __init__(self):
        self.memories: Dict[str, ConversationBufferMemory] = {}
    
    def get_memory(self, user_id: str) -> ConversationBufferMemory:
        """Get or create memory for a user"""
        if user_id not in self.memories:
            self.memories[user_id] = ConversationBufferMemory(
                return_messages=True,
                memory_key="tool_history"
            )
        return self.memories[user_id]
    
    def save_tool_call(self, user_id: str, tool_name: str, arguments: Dict, result: Dict):
        """Save tool call to memory"""
        memory = self.get_memory(user_id)
        tool_summary = f"Tool: {tool_name}, Args: {json.dumps(arguments)}"
        result_summary = f"Result: {json.dumps(result)}"
        memory.save_context(
            {"input": tool_summary},
            {"output": result_summary}
        )
    
    def get_history(self, user_id: str) -> List[Dict]:
        """Get tool call history for a user"""
        memory = self.get_memory(user_id)
        return memory.load_memory_variables({})
    
    def clear_history(self, user_id: str):
        """Clear history for a user"""
        if user_id in self.memories:
            del self.memories[user_id]
            logger.info(f"✅ Cleared MCP history for user {user_id}")

mcp_conversation_manager = MCPConversationManager()

# ============================================================================
# ASYNC HTTP CLIENT
# ============================================================================

async_client = httpx.AsyncClient(timeout=BACKEND_TIMEOUT)


# ============================================================================
# MCP TOOL HANDLERS
# ============================================================================

class MCPToolHandler:
    """Handles all MCP tool calls and routes to backend API"""
    
    @staticmethod
    async def post_trip(
        userId: str,
        startLocation: str,
        endLocation: str,
        departureDate: str,
        capacity: float,
        pricePerKg: float,
        arrivalDate: Optional[str] = None,
        vehicleType: str = "car",
        description: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Create a new trip"""
        response = None
        try:
            logger.info(f"📍 MCP: Creating trip from {startLocation} to {endLocation}")
            logger.info(f"📍 userId parameter: '{userId}'")
            
            payload = {
                "travelerId": userId,
                "startAddress": startLocation,  # Map startLocation → startAddress
                "endAddress": endLocation,      # Map endLocation → endAddress
                "departureDate": departureDate,
                "arrivalDate": arrivalDate,
                "capacity": float(capacity),
                "pricePerKg": float(pricePerKg),
                "vehicleType": vehicleType,
                "description": description
            }
            
            logger.info(f"📤 Sending payload: {json.dumps(payload, indent=2)}")
            
            response = await async_client.post(
                f"{BACKEND_BASE_URL}/api/trips",
                json=payload,
            )
            
            logger.info(f"📥 Backend status: {response.status_code}")
            logger.info(f"📥 Backend response: {response.text}")
            
            response.raise_for_status()
            data = response.json()
            
            trip_id = data.get('data', {}).get('id')
            logger.info(f"✅ Trip created: {trip_id}")
            
            result = {
                "success": True,
                "tripId": trip_id,
                "message": "Trip created successfully",
                "data": data.get("data")
            }
            
            mcp_conversation_manager.save_tool_call(userId, "post_trip", payload, result)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error: {str(e)}")
            if response:
                logger.error(f"❌ Backend error: {response.text}")
            
            result = {
                "success": False,
                "error": str(e),
                "message": "Failed to create trip"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "post_trip", locals().get('payload'), result)
            
            return result
    
    
    @staticmethod
    async def post_package(
        userId: str,
        description: str,
        category: str,
        weight: float,
        dimensions: Dict[str, float],
        pickupLocation: Dict[str, Any],
        deliveryLocation: Dict[str, Any],
        value: Optional[float] = None,
        isFragile: bool = False,
        requiresSignature: bool = False,
        preferredDeliveryDate: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Create a new package"""
        response = None
        try:
            logger.info(f"📦 MCP: Creating package - {description} ({weight}kg)")
            
            payload = {
                "userId": userId,
                "description": description,
                "category": category.upper(),
                "weight": float(weight),
                "dimensions": dimensions,
                "value": float(value) if value else None,
                "isFragile": isFragile,
                "requiresSignature": requiresSignature,
                "pickupLocation": pickupLocation,
                "deliveryLocation": deliveryLocation,
                "preferredDeliveryDate": preferredDeliveryDate
            }
            
            logger.info(f"📤 Sending package payload: {json.dumps(payload, indent=2)}")
            
            response = await async_client.post(
                f"{BACKEND_BASE_URL}/api/packages",
                json=payload,
                headers={"Authorization": f"Bearer {userId}"}
            )
            
            logger.info(f"📥 Backend status: {response.status_code}")
            logger.info(f"📥 Backend response: {response.text}")
            
            response.raise_for_status()
            data = response.json()
            
            package_id = data.get("data", {}).get("id")
            tracking_id = data.get("data", {}).get("trackingId")
            
            logger.info(f"✅ Package created: {package_id} (Tracking: {tracking_id})")
            
            result = {
                "success": True,
                "packageId": package_id,
                "trackingId": tracking_id,
                "message": "Package created successfully",
                "data": data.get("data")
            }
            
            # Save to conversation memory
            mcp_conversation_manager.save_tool_call(userId, "post_package", payload, result)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error creating package: {str(e)}")
            if response:
                logger.error(f"❌ Backend error: {response.text}")
            
            result = {
                "success": False,
                "error": str(e),
                "message": "Failed to create package"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "post_package", locals().get('payload'), result)
            
            return result
    
    
    @staticmethod
    async def find_matching_trips(
        userId: str,
        pickupLat: float,
        pickupLng: float,
        deliveryLat: float,
        deliveryLng: float,
        weight: float,
        preferredDate: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Find matching trips for a package"""
        response = None
        try:
            logger.info(f"🔍 MCP: Finding matching trips for {weight}kg package")
            
            payload = {
                "pickupLat": float(pickupLat),
                "pickupLng": float(pickupLng),
                "deliveryLat": float(deliveryLat),
                "deliveryLng": float(deliveryLng),
                "weight": float(weight),
                "preferredDate": preferredDate
            }
            
            logger.info(f"📤 Sending request: {json.dumps(payload, indent=2)}")
            
            response = await async_client.post(
                f"{BACKEND_BASE_URL}/api/packages/find-trips",
                json=payload
            )
            
            logger.info(f"📥 Backend status: {response.status_code}")
            logger.info(f"📥 Backend response: {response.text}")
            
            response.raise_for_status()
            data = response.json()
            
            trip_count = len(data.get("data", []))
            logger.info(f"✅ Found {trip_count} matching trips")
            
            result = {
                "success": True,
                "matchCount": trip_count,
                "trips": data.get("data", []),
                "message": f"Found {trip_count} matching trips"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "find_matching_trips", payload, result)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error: {str(e)}")
            if response:
                logger.error(f"❌ Backend error: {response.text}")
            
            result = {
                "success": False,
                "error": str(e),
                "message": "Failed to find matching trips"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "find_matching_trips", locals().get('payload'), result)
            
            return result
    
    
    @staticmethod
    async def book_package_to_trip(
        userId: str,
        packageId: str,
        tripId: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Book a package to a trip"""
        response = None
        try:
            logger.info(f"📋 MCP: Booking package {packageId} to trip {tripId}")
            
            payload = {
                "packageId": packageId,
                "tripId": tripId
            }
            
            logger.info(f"📤 Sending request: {json.dumps(payload, indent=2)}")
            
            response = await async_client.post(
                f"{BACKEND_BASE_URL}/api/packages/book",
                json=payload
            )
            
            logger.info(f"📥 Backend status: {response.status_code}")
            logger.info(f"📥 Backend response: {response.text}")
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Package booked successfully")
            
            result = {
                "success": True,
                "bookingId": data.get("data", {}).get("bookingId"),
                "message": "Package booked to trip successfully",
                "data": data.get("data")
            }
            
            mcp_conversation_manager.save_tool_call(userId, "book_package_to_trip", payload, result)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error: {str(e)}")
            if response:
                logger.error(f"❌ Backend error: {response.text}")
            
            result = {
                "success": False,
                "error": str(e),
                "message": "Failed to book package"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "book_package_to_trip", locals().get('payload'), result)
            
            return result
    
    
    @staticmethod
    async def update_package_status(
        userId: str,
        packageId: str,
        status: str,
        notes: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Update package status"""
        response = None
        try:
            logger.info(f"🚚 MCP: Updating package {packageId} status to {status}")
            
            payload = {
                "status": status.upper(),
                "notes": notes,
                "latitude": latitude,
                "longitude": longitude
            }
            
            logger.info(f"📤 Sending request: {json.dumps(payload, indent=2)}")
            
            response = await async_client.put(
                f"{BACKEND_BASE_URL}/api/packages/{packageId}",
                json=payload
            )
            
            logger.info(f"📥 Backend status: {response.status_code}")
            logger.info(f"📥 Backend response: {response.text}")
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Package status updated")
            
            result = {
                "success": True,
                "message": "Package status updated successfully",
                "data": data.get("data")
            }
            
            mcp_conversation_manager.save_tool_call(userId, "update_package_status", payload, result)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error: {str(e)}")
            if response:
                logger.error(f"❌ Backend error: {response.text}")
            
            result = {
                "success": False,
                "error": str(e),
                "message": "Failed to update package status"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "update_package_status", locals().get('payload'), result)
            
            return result
    
    
    @staticmethod
    async def get_package_tracking(
        userId: str,
        packageId: Optional[str] = None,
        trackingId: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Get package tracking information"""
        response = None
        try:
            identifier = packageId or trackingId
            logger.info(f"📍 MCP: Getting tracking for {identifier}")
            
            response = await async_client.get(
                f"{BACKEND_BASE_URL}/api/packages/{identifier}/tracking"
            )
            
            logger.info(f"📥 Backend status: {response.status_code}")
            logger.info(f"📥 Backend response: {response.text}")
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Tracking data retrieved")
            
            result = {
                "success": True,
                "tracking": data.get("data", []),
                "message": "Tracking information retrieved"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "get_package_tracking", {"identifier": identifier}, result)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error: {str(e)}")
            if response:
                logger.error(f"❌ Backend error: {response.text}")
            
            result = {
                "success": False,
                "error": str(e),
                "message": "Failed to get tracking information"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "get_package_tracking", {}, result)
            
            return result
    
    
    @staticmethod
    async def get_trip_details(userId: str, tripId: str, **kwargs) -> Dict[str, Any]:
        """Get trip details"""
        response = None
        try:
            logger.info(f"📍 MCP: Getting trip details for {tripId}")
            
            response = await async_client.get(
                f"{BACKEND_BASE_URL}/api/trips/{tripId}"
            )
            
            logger.info(f"📥 Backend status: {response.status_code}")
            logger.info(f"📥 Backend response: {response.text}")
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Trip details retrieved")
            
            result = {
                "success": True,
                "trip": data.get("data"),
                "message": "Trip details retrieved"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "get_trip_details", {"tripId": tripId}, result)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error: {str(e)}")
            if response:
                logger.error(f"❌ Backend error: {response.text}")
            
            result = {
                "success": False,
                "error": str(e),
                "message": "Failed to get trip details"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "get_trip_details", {}, result)
            
            return result
    
    
    @staticmethod
    async def list_user_trips(
        userId: str,
        status: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """List user's trips"""
        response = None
        try:
            logger.info(f"📋 MCP: Listing trips for user {userId}")
            
            params = {"status": status} if status else {}
            
            response = await async_client.get(
                f"{BACKEND_BASE_URL}/api/users/{userId}/trips",
                params=params
            )
            
            logger.info(f"📥 Backend status: {response.status_code}")
            logger.info(f"📥 Backend response: {response.text}")
            
            response.raise_for_status()
            data = response.json()
            
            trip_count = len(data.get("data", []))
            logger.info(f"✅ Retrieved {trip_count} trips")
            
            result = {
                "success": True,
                "trips": data.get("data", []),
                "count": trip_count,
                "message": f"Retrieved {trip_count} trips"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "list_user_trips", {"status": status}, result)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error: {str(e)}")
            if response:
                logger.error(f"❌ Backend error: {response.text}")
            
            result = {
                "success": False,
                "error": str(e),
                "message": "Failed to list trips"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "list_user_trips", {}, result)
            
            return result
    
    
    @staticmethod
    async def list_user_packages(
        userId: str,
        status: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """List user's packages"""
        response = None
        try:
            logger.info(f"📦 MCP: Listing packages for user {userId}")
            
            params = {"status": status} if status else {}
            
            response = await async_client.get(
                f"{BACKEND_BASE_URL}/api/users/{userId}/packages",
                params=params
            )
            
            logger.info(f"📥 Backend status: {response.status_code}")
            logger.info(f"📥 Backend response: {response.text}")
            
            response.raise_for_status()
            data = response.json()
            
            package_count = len(data.get("data", []))
            logger.info(f"✅ Retrieved {package_count} packages")
            
            result = {
                "success": True,
                "packages": data.get("data", []),
                "count": package_count,
                "message": f"Retrieved {package_count} packages"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "list_user_packages", {"status": status}, result)
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error: {str(e)}")
            if response:
                logger.error(f"❌ Backend error: {response.text}")
            
            result = {
                "success": False,
                "error": str(e),
                "message": "Failed to list packages"
            }
            
            mcp_conversation_manager.save_tool_call(userId, "list_user_packages", {}, result)
            
            return result


# ============================================================================
# TOOL DISPATCHER
# ============================================================================

async def handle_tool_call(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """
    Route tool calls to appropriate handler with conversation memory
    """
    logger.info(f"🔧 MCP: Handling tool call: {tool_name}")
    logger.debug(f"Arguments: {arguments}")
    
    try:
        handler = MCPToolHandler()
        
        if tool_name == "post_trip":
            result = await handler.post_trip(**arguments)
        elif tool_name == "post_package":
            result = await handler.post_package(**arguments)
        elif tool_name == "find_matching_trips":
            result = await handler.find_matching_trips(**arguments)
        elif tool_name == "book_package_to_trip":
            result = await handler.book_package_to_trip(**arguments)
        elif tool_name == "update_package_status":
            result = await handler.update_package_status(**arguments)
        elif tool_name == "get_package_tracking":
            result = await handler.get_package_tracking(**arguments)
        elif tool_name == "get_trip_details":
            result = await handler.get_trip_details(**arguments)
        elif tool_name == "list_user_trips":
            result = await handler.list_user_trips(**arguments)
        elif tool_name == "list_user_packages":
            result = await handler.list_user_packages(**arguments)
        else:
            result = {
                "success": False,
                "error": f"Unknown tool: {tool_name}"
            }
        
        logger.info(f"✅ Tool call completed: {tool_name}")
        return result
        
    except Exception as e:
        logger.error(f"❌ Error handling tool call: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "message": f"Failed to handle tool: {tool_name}"
        }


# ============================================================================
# STARTUP/SHUTDOWN
# ============================================================================

async def startup():
    """Initialize MCP server"""
    global async_client
    logger.info("🚀 Starting MCP Server with LangChain")
    try:
        async_client = httpx.AsyncClient(timeout=BACKEND_TIMEOUT)
        logger.info("✅ AsyncClient initialized successfully")
        logger.info("✅ LangChain conversation manager initialized")
    except Exception as e:
        logger.error(f"❌ Failed to initialize: {e}")
        raise


async def shutdown():
    """Cleanup MCP server"""
    global async_client
    logger.info("🛑 Shutting down MCP Server")
    if async_client:
        try:
            await async_client.aclose()
            logger.info("✅ AsyncClient closed successfully")
        except Exception as e:
            logger.error(f"❌ Failed to close AsyncClient: {e}")
