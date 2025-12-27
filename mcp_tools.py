"""
TravelPack MCP Tool Definitions
Defines all available tools for the MCP server
"""

from typing import Any, Dict, List
from pydantic import BaseModel, Field

# ============================================================================
# REQUEST MODELS
# ============================================================================

class CreateTripRequest(BaseModel):
    """Schema for creating a trip"""
    userId: str = Field(..., description="User ID")
    startLocation: str = Field(..., description="Starting city")
    endLocation: str = Field(..., description="Destination city")
    departureDate: str = Field(..., description="Departure date (YYYY-MM-DD)")
    arrivalDate: str = Field(None, description="Arrival date (YYYY-MM-DD)")
    capacity: float = Field(..., description="Weight capacity in kg")
    pricePerKg: float = Field(..., description="Price per kg")
    vehicleType: str = Field("car", description="Type of vehicle")
    description: str = Field(None, description="Trip description")


class CreatePackageRequest(BaseModel):
    """Schema for creating a package"""
    userId: str = Field(..., description="Sender user ID")
    description: str = Field(..., description="Package description")
    category: str = Field(..., description="Package category (DOCUMENTS, ELECTRONICS, etc)")
    weight: float = Field(..., description="Weight in kg")
    dimensions: Dict[str, float] = Field(..., description="Dimensions (length, width, height)")
    value: float = Field(None, description="Package value in rupees")
    isFragile: bool = Field(False, description="Is package fragile?")
    requiresSignature: bool = Field(False, description="Requires signature on delivery?")
    pickupLocation: Dict[str, Any] = Field(..., description="Pickup location details")
    deliveryLocation: Dict[str, Any] = Field(..., description="Delivery location details")
    preferredDeliveryDate: str = Field(None, description="Preferred delivery date (YYYY-MM-DD)")


class FindMatchingRequest(BaseModel):
    """Schema for finding matching trips or packages"""
    pickupLat: float = Field(..., description="Pickup latitude")
    pickupLng: float = Field(..., description="Pickup longitude")
    deliveryLat: float = Field(..., description="Delivery latitude")
    deliveryLng: float = Field(..., description="Delivery longitude")
    weight: float = Field(..., description="Weight in kg")
    preferredDate: str = Field(None, description="Preferred date (YYYY-MM-DD)")


class UpdateStatusRequest(BaseModel):
    """Schema for updating package status"""
    packageId: str = Field(..., description="Package ID")
    status: str = Field(..., description="New status")
    notes: str = Field(None, description="Status update notes")
    latitude: float = Field(None, description="Current latitude")
    longitude: float = Field(None, description="Current longitude")


class BookPackageRequest(BaseModel):
    """Schema for booking a package to a trip"""
    packageId: str = Field(..., description="Package ID")
    tripId: str = Field(..., description="Trip ID")


# ============================================================================
# TOOL SCHEMAS
# ============================================================================

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
        "name": "post_trip",
        "description": "Create a new trip with pickup and drop-off locations, dates, and pricing",
        "inputSchema": {
            "type": "object",
            "properties": {
                "userId": {
                    "type": "string",
                    "description": "User ID of the traveler"
                },
                "startLocation": {
                    "type": "string",
                    "description": "Starting city (e.g., 'Delhi', 'Mumbai')"
                },
                "endLocation": {
                    "type": "string",
                    "description": "Destination city (e.g., 'Bangalore', 'Hyderabad')"
                },
                "departureDate": {
                    "type": "string",
                    "description": "Departure date in format YYYY-MM-DD"
                },
                "arrivalDate": {
                    "type": "string",
                    "description": "Arrival date in format YYYY-MM-DD (optional)"
                },
                "capacity": {
                    "type": "number",
                    "description": "Weight capacity in kilograms"
                },
                "pricePerKg": {
                    "type": "number",
                    "description": "Price per kilogram"
                },
                "vehicleType": {
                    "type": "string",
                    "enum": ["car", "bike", "truck", "van"],
                    "description": "Type of vehicle"
                },
                "description": {
                    "type": "string",
                    "description": "Optional trip description"
                }
            },
            "required": ["userId", "startLocation", "endLocation", "departureDate", "capacity", "pricePerKg"]
                    }
        }
    },
    {
        "type": "function",
        "function": {
        "name": "post_package",
        "description": "Create a new package for delivery",
        "inputSchema": {
            "type": "object",
            "properties": {
                "userId": {
                    "type": "string",
                    "description": "Sender user ID"
                },
                "description": {
                    "type": "string",
                    "description": "What is being shipped (e.g., 'laptop', 'documents')"
                },
                "category": {
                    "type": "string",
                    "enum": ["DOCUMENTS", "ELECTRONICS", "CLOTHING", "FOOD", "BOOKS", "GIFTS", "MEDICINES", "OTHER"],
                    "description": "Package category"
                },
                "weight": {
                    "type": "number",
                    "description": "Package weight in kilograms"
                },
                "dimensions": {
                    "type": "object",
                    "properties": {
                        "length": {"type": "number"},
                        "width": {"type": "number"},
                        "height": {"type": "number"}
                    },
                    "description": "Dimensions in centimeters"
                },
                "value": {
                    "type": "number",
                    "description": "Package value in rupees (optional)"
                },
                "isFragile": {
                    "type": "boolean",
                    "description": "Is the package fragile?"
                },
                "requiresSignature": {
                    "type": "boolean",
                    "description": "Requires signature on delivery?"
                },
                "pickupLocation": {
                    "type": "object",
                    "properties": {
                        "address": {"type": "string"},
                        "city": {"type": "string"},
                        "state": {"type": "string"},
                        "coordinates": {
                            "type": "object",
                            "properties": {
                                "latitude": {"type": "number"},
                                "longitude": {"type": "number"}
                            }
                        }
                    },
                    "description": "Pickup location details"
                },
                "deliveryLocation": {
                    "type": "object",
                    "properties": {
                        "address": {"type": "string"},
                        "city": {"type": "string"},
                        "state": {"type": "string"},
                        "coordinates": {
                            "type": "object",
                            "properties": {
                                "latitude": {"type": "number"},
                                "longitude": {"type": "number"}
                            }
                        }
                    },
                    "description": "Delivery location details"
                },
                "preferredDeliveryDate": {
                    "type": "string",
                    "description": "Preferred delivery date in format YYYY-MM-DD (optional)"
                }
            },
            "required": ["userId", "description", "category", "weight", "dimensions", "pickupLocation", "deliveryLocation"]
                    }
        }
    },
    {
        "type": "function",
        "function": {
        "name": "find_matching_trips",
        "description": "Find trips that match a package's pickup and delivery locations",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pickupLat": {
                    "type": "number",
                    "description": "Pickup location latitude"
                },
                "pickupLng": {
                    "type": "number",
                    "description": "Pickup location longitude"
                },
                "deliveryLat": {
                    "type": "number",
                    "description": "Delivery location latitude"
                },
                "deliveryLng": {
                    "type": "number",
                    "description": "Delivery location longitude"
                },
                "weight": {
                    "type": "number",
                    "description": "Package weight in kg"
                },
                "preferredDate": {
                    "type": "string",
                    "description": "Preferred delivery date in format YYYY-MM-DD (optional)"
                }
            },
            "required": ["pickupLat", "pickupLng", "deliveryLat", "deliveryLng", "weight"]
                    }
        }
    },
    {
        "type": "function",
        "function": {
        "name": "book_package_to_trip",
        "description": "Book a package to a specific trip",
        "inputSchema": {
            "type": "object",
            "properties": {
                "packageId": {
                    "type": "string",
                    "description": "Package ID"
                },
                "tripId": {
                    "type": "string",
                    "description": "Trip ID"
                }
            },
            "required": ["packageId", "tripId"]
                    }
        }
    },
    {
        "type": "function",
        "function": {
        "name": "update_package_status",
        "description": "Update the status of a package during delivery",
        "inputSchema": {
            "type": "object",
            "properties": {
                "packageId": {
                    "type": "string",
                    "description": "Package ID"
                },
                "status": {
                    "type": "string",
                    "enum": ["PENDING", "MATCHED", "IN_TRANSIT", "DELIVERED", "CANCELLED"],
                    "description": "New package status"
                },
                "notes": {
                    "type": "string",
                    "description": "Status update notes (optional)"
                },
                "latitude": {
                    "type": "number",
                    "description": "Current latitude (optional)"
                },
                "longitude": {
                    "type": "number",
                    "description": "Current longitude (optional)"
                }
            },
            "required": ["packageId", "status"]
                    }
        }
    },
    {
        "type": "function",
        "function": {
        "name": "get_package_tracking",
        "description": "Get real-time tracking information for a package",
        "inputSchema": {
            "type": "object",
            "properties": {
                "packageId": {
                    "type": "string",
                    "description": "Package ID or tracking ID"
                },
                "trackingId": {
                    "type": "string",
                    "description": "Tracking ID (alternative to packageId)"
                }
            },
            "required": []
                    }
        }
    },
    {
        "type": "function",
        "function": {
        "name": "get_trip_details",
        "description": "Get details about a specific trip",
        "inputSchema": {
            "type": "object",
            "properties": {
                "tripId": {
                    "type": "string",
                    "description": "Trip ID"
                }
            },
            "required": ["tripId"]
                    }
        }
    },
    {
        "type": "function",
        "function": {
        "name": "list_user_trips",
        "description": "List all trips for a specific user",
        "inputSchema": {
            "type": "object",
            "properties": {
                "userId": {
                    "type": "string",
                    "description": "User ID"
                },
                "status": {
                    "type": "string",
                    "enum": ["ACTIVE", "COMPLETED", "CANCELLED"],
                    "description": "Filter by trip status (optional)"
                }
            },
            "required": ["userId"]
                    }
        }
    },
    {
        "type": "function",
        "function": {
        "name": "list_user_packages",
        "description": "List all packages for a specific user",
        "inputSchema": {
            "type": "object",
            "properties": {
                "userId": {
                    "type": "string",
                    "description": "User ID"
                },
                "status": {
                    "type": "string",
                    "enum": ["PENDING", "MATCHED", "IN_TRANSIT", "DELIVERED", "CANCELLED"],
                    "description": "Filter by package status (optional)"
                }
            },
            "required": ["userId"]
                    }
        }
    }
]


# ============================================================================
# RESOURCE SCHEMAS
# ============================================================================

RESOURCES = [
    {
        "uri": "trip://",
        "name": "trip",
        "description": "Trip resources (trip://{tripId})"
    },
    {
        "uri": "package://",
        "name": "package",
        "description": "Package resources (package://{packageId})"
    },
    {
        "uri": "user://",
        "name": "user",
        "description": "User resources (user://{userId}/trips or user://{userId}/packages)"
    },
    {
        "uri": "tracking://",
        "name": "tracking",
        "description": "Tracking resources (tracking://{packageId} or tracking://{trackingId})"
    }
]


def get_tool_by_name(tool_name: str) -> Dict[str, Any]:
    """Get a tool schema by name"""
    for tool in TOOLS_SCHEMA:
        if tool["function"]["name"] == tool_name:
            return tool
    return None


def get_all_tools() -> List[Dict[str, Any]]:
    """Get all available tools"""
    return TOOLS_SCHEMA


def get_all_resources() -> List[Dict[str, Any]]:
    """Get all available resources"""
    return RESOURCES


def convert_to_openai_tools(mcp_tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Convert MCP tool schema to OpenAI chat.completions tools format
    
    MCP Format: {"name": "...", "description": "...", "inputSchema": {...}}
    OpenAI Format: {"type": "function", "function": {"name": "...", "description": "...", "parameters": {...}}}
    """
    openai_tools = []
    for tool in mcp_tools:
        openai_tool = {
            "type": "function",
            "function": {
                "name": tool["function"]["name"],
                "description": tool["function"]["description"],
                "parameters": tool["function"]["inputSchema"]  # OpenAI uses "parameters", MCP uses "inputSchema"
            }
        }
        openai_tools.append(openai_tool)

    return openai_tools


def validate_tool_input(tool_name: str, input_data: Dict[str, Any]) -> tuple[bool, str]:
    """Validate tool input against schema"""
    tool = get_tool_by_name(tool_name)
    if not tool:
        return False, f"Tool '{tool_name}' not found"
    
    schema = tool["function"]["inputSchema"]
    required_fields = schema.get("required", [])
    for field in required_fields:
        if field not in input_data:
            return False, f"Missing required field: {field}"
    
    return True, "Valid"
