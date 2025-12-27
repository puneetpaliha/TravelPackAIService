"""
TravelPack MCP Server
Implements Model Context Protocol server for TravelPack AI service
Wraps backend API with standardized MCP interface
"""

import json
import logging
import httpx
from typing import Any, Dict, Optional
from enum import Enum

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
        try:
            logger.info(f"📍 MCP: Creating trip from {startLocation} to {endLocation}")
            
            payload = {
                "fromCity": startLocation,
                "toCity": endLocation,
                "departureDate": departureDate,
                "arrivalDate": arrivalDate,
                "capacity": float(capacity),
                "pricePerKg": float(pricePerKg),
                "vehicleType": vehicleType,
                "description": description
            }
            
            response = await async_client.post(
                f"{BACKEND_BASE_URL}/api/trips",
                json=payload,
            )
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Trip created: {data.get('data', {}).get('id')}")
            return {
                "success": True,
                "tripId": data.get("data", {}).get("id"),
                "message": "Trip created successfully",
                "data": data.get("data")
            }
            
        except Exception as e:
            logger.error(f"❌ Error creating trip: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create trip"
            }
    
    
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
        try:
            logger.info(f"📦 MCP: Creating package - {description} ({weight}kg)")
            
            payload = {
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
            
            response = await async_client.post(
                f"{BACKEND_BASE_URL}/api/packages",
                json=payload,
                headers={"Authorization": f"Bearer {userId}"}
            )
            
            response.raise_for_status()
            data = response.json()
            
            package_id = data.get("data", {}).get("id")
            tracking_id = data.get("data", {}).get("trackingId")
            
            logger.info(f"✅ Package created: {package_id} (Tracking: {tracking_id})")
            return {
                "success": True,
                "packageId": package_id,
                "trackingId": tracking_id,
                "message": "Package created successfully",
                "data": data.get("data")
            }
            
        except Exception as e:
            logger.error(f"❌ Error creating package: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to create package"
            }
    
    
    @staticmethod
    async def find_matching_trips(
        pickupLat: float,
        pickupLng: float,
        deliveryLat: float,
        deliveryLng: float,
        weight: float,
        preferredDate: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Find matching trips for a package"""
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
            
            response = await async_client.post(
                f"{BACKEND_BASE_URL}/api/packages/find-trips",
                json=payload
            )
            
            response.raise_for_status()
            data = response.json()
            
            trip_count = len(data.get("data", []))
            logger.info(f"✅ Found {trip_count} matching trips")
            
            return {
                "success": True,
                "matchCount": trip_count,
                "trips": data.get("data", []),
                "message": f"Found {trip_count} matching trips"
            }
            
        except Exception as e:
            logger.error(f"❌ Error finding matching trips: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to find matching trips"
            }
    
    
    @staticmethod
    async def book_package_to_trip(
        packageId: str,
        tripId: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Book a package to a trip"""
        try:
            logger.info(f"📋 MCP: Booking package {packageId} to trip {tripId}")
            
            payload = {
                "packageId": packageId,
                "tripId": tripId
            }
            
            response = await async_client.post(
                f"{BACKEND_BASE_URL}/api/packages/book",
                json=payload
            )
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Package booked successfully")
            return {
                "success": True,
                "bookingId": data.get("data", {}).get("bookingId"),
                "message": "Package booked to trip successfully",
                "data": data.get("data")
            }
            
        except Exception as e:
            logger.error(f"❌ Error booking package: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to book package"
            }
    
    
    @staticmethod
    async def update_package_status(
        packageId: str,
        status: str,
        notes: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Update package status"""
        try:
            logger.info(f"🚚 MCP: Updating package {packageId} status to {status}")
            
            payload = {
                "status": status.upper(),
                "notes": notes,
                "latitude": latitude,
                "longitude": longitude
            }
            
            response = await async_client.put(
                f"{BACKEND_BASE_URL}/api/packages/{packageId}",
                json=payload
            )
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Package status updated")
            return {
                "success": True,
                "message": "Package status updated successfully",
                "data": data.get("data")
            }
            
        except Exception as e:
            logger.error(f"❌ Error updating package status: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to update package status"
            }
    
    
    @staticmethod
    async def get_package_tracking(
        packageId: Optional[str] = None,
        trackingId: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Get package tracking information"""
        try:
            identifier = packageId or trackingId
            logger.info(f"📍 MCP: Getting tracking for {identifier}")
            
            response = await async_client.get(
                f"{BACKEND_BASE_URL}/api/packages/{identifier}/tracking"
            )
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Tracking data retrieved")
            return {
                "success": True,
                "tracking": data.get("data", []),
                "message": "Tracking information retrieved"
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting tracking: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to get tracking information"
            }
    
    
    @staticmethod
    async def get_trip_details(tripId: str, **kwargs) -> Dict[str, Any]:
        """Get trip details"""
        try:
            logger.info(f"📍 MCP: Getting trip details for {tripId}")
            
            response = await async_client.get(
                f"{BACKEND_BASE_URL}/api/trips/{tripId}"
            )
            
            response.raise_for_status()
            data = response.json()
            
            logger.info(f"✅ Trip details retrieved")
            return {
                "success": True,
                "trip": data.get("data"),
                "message": "Trip details retrieved"
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting trip details: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to get trip details"
            }
    
    
    @staticmethod
    async def list_user_trips(
        userId: str,
        status: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """List user's trips"""
        try:
            logger.info(f"📋 MCP: Listing trips for user {userId}")
            
            params = {"status": status} if status else {}
            
            response = await async_client.get(
                f"{BACKEND_BASE_URL}/api/users/{userId}/trips",
                params=params
            )
            
            response.raise_for_status()
            data = response.json()
            
            trip_count = len(data.get("data", []))
            logger.info(f"✅ Retrieved {trip_count} trips")
            
            return {
                "success": True,
                "trips": data.get("data", []),
                "count": trip_count,
                "message": f"Retrieved {trip_count} trips"
            }
            
        except Exception as e:
            logger.error(f"❌ Error listing trips: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to list trips"
            }
    
    
    @staticmethod
    async def list_user_packages(
        userId: str,
        status: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """List user's packages"""
        try:
            logger.info(f"📦 MCP: Listing packages for user {userId}")
            
            params = {"status": status} if status else {}
            
            response = await async_client.get(
                f"{BACKEND_BASE_URL}/api/users/{userId}/packages",
                params=params
            )
            
            response.raise_for_status()
            data = response.json()
            
            package_count = len(data.get("data", []))
            logger.info(f"✅ Retrieved {package_count} packages")
            
            return {
                "success": True,
                "packages": data.get("data", []),
                "count": package_count,
                "message": f"Retrieved {package_count} packages"
            }
            
        except Exception as e:
            logger.error(f"❌ Error listing packages: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to list packages"
            }


# ============================================================================
# TOOL DISPATCHER
# ============================================================================

async def handle_tool_call(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """
    Route tool calls to appropriate handler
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
    logger.info("🚀 Starting MCP Server")
    try:
        async_client = httpx.AsyncClient(timeout=BACKEND_TIMEOUT)
        logger.info("✅ AsyncClient initialized successfully")
    except Exception as e:
        logger.error(f"❌ Failed to initialize AsyncClient: {e}")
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
