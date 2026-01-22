"""
TravelPack AI Service with MCP Integration & LangChain
Connects to MCP server for tool calling with automatic conversation management
"""
from dotenv import load_dotenv
load_dotenv()
import os
import json
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from contextlib import asynccontextmanager
import httpx
from openai import OpenAI

# Import LangChain components
from langchain.memory import ConversationBufferMemory
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage


# Import MCP components
from mcp_server import handle_tool_call, startup as mcp_startup, shutdown as mcp_shutdown
from mcp_tools import TOOLS_SCHEMA, RESOURCES, convert_to_openai_tools
import asyncio

# ============================================================================
# CONFIGURATION & LOGGING
# ============================================================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    logger.info("🚀 TravelPack AI Service with MCP & LangChain starting...")
    logger.info("🌐 Open in browser: http://localhost:8000/docs")
    logger.info(f"✅ {len(TOOLS_SCHEMA)} MCP tools available")
    logger.info(f"✅ {len(RESOURCES)} MCP resources available")
    
    try:
        await mcp_startup()  # Initialize MCP server
        logger.info("✅ MCP Server initialized successfully")
    except Exception as e:
        logger.warning(f"⚠️  MCP startup warning: {e}")
    
    yield  # Application runs here
    
    # Shutdown logic
    try:
        await mcp_shutdown()  # Cleanup MCP server
        logger.info("✅ MCP Server shutdown complete")
    except Exception as e:
        logger.warning(f"⚠️  MCP shutdown warning: {e}")
    
    logger.info("🛑 TravelPack AI Service shutting down...")

app = FastAPI(
    title="TravelPack AI Service with MCP & LangChain",
    lifespan=lifespan
)

# Initialize OpenAI client
api_key = os.getenv("OPENAI_API_KEY", "")
if not api_key:
    logger.warning("⚠️ OPENAI_API_KEY not set")

client = OpenAI(api_key=api_key)

# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class ConverseRequest(BaseModel):
    """Chat conversation request - no need to provide conversation_id"""
    user_message: str
    user_id: Optional[str] = "default-user"


class ConverseResponse(BaseModel):
    """Chat conversation response"""
    assistant_message: str
    action: Optional[str] = None
    should_post: bool = False
    user_id: str
    tool_calls: List[Dict[str, Any]] = []


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    mcp_enabled: bool
    langchain_enabled: bool
    tools_available: int
    timestamp: str


# ============================================================================
# SYSTEM PROMPT (Enhanced with MCP)
# ============================================================================

SYSTEM_PROMPT = """You are TravelPack, an intelligent AI assistant for peer-to-peer package delivery.

Your primary role is to help users post trips and packages using natural language.

## Available Tools (via MCP)
You have access to the following tools:
- post_trip: Create a new trip
- post_package: Create a new package
- find_matching_trips: Find matching trips for a package
- book_package_to_trip: Book a package to a trip
- update_package_status: Update package delivery status
- get_package_tracking: Get real-time tracking
- get_trip_details: Get trip information
- list_user_trips: List user's trips
- list_user_packages: List user's packages

## Trip Schema
When users want to post a trip, extract:
- startLocation: City name
- endLocation: City name
- departureDate: Date in YYYY-MM-DD format
- capacity: Weight in kg
- pricePerKg: Delivery rate
- vehicleType: car, bike, truck, van
- arrivalDate: Optional

## Package Schema
When users want to post a package, extract:
- description: What's being shipped
- category: DOCUMENTS, ELECTRONICS, CLOTHING, FOOD, BOOKS, GIFTS, MEDICINES, OTHER
- weight: Weight in kg
- dimensions: {length, width, height} in cm
- pickupLocation: {address, city, state, coordinates}
- deliveryLocation: {address, city, state, coordinates}
- preferredDeliveryDate: Optional date
- isFragile: Boolean
- requiresSignature: Boolean
- value: Optional value in rupees

## Instructions
1. Always extract structured data accurately
2. When user provides trip/package info, use the corresponding tool
3. Confirm details before processing
4. Be helpful and conversational
5. If information is incomplete, ask clarifying questions
6. Use MCP tools to perform actions - don't just describe them

## Response Format
When using tools, respond naturally but indicate what action was taken.
Example: "I'm posting your trip from Delhi to Mumbai on January 5th with 50kg capacity for ₹10/kg. Let me do that for you..."
"""

# ============================================================================
# LANGCHAIN CONVERSATION MANAGER
# ============================================================================

class ConversationManager:
    """Manages conversations per user using LangChain"""
    
    def __init__(self):
        self.memories: Dict[str, ConversationBufferMemory] = {}
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            api_key=api_key,
            temperature=0.7
        )
    
    def get_memory(self, user_id: str) -> ConversationBufferMemory:
        """Get or create memory for a user"""
        if user_id not in self.memories:
            self.memories[user_id] = ConversationBufferMemory(
                return_messages=True,
                memory_key="chat_history"
            )
        return self.memories[user_id]
    
    def save_context(self, user_id: str, inputs: Dict, outputs: Dict):
        """Save interaction to memory"""
        memory = self.get_memory(user_id)
        memory.save_context(inputs, outputs)
    
    def get_history(self, user_id: str) -> List[Dict]:
        """Get chat history for a user"""
        memory = self.get_memory(user_id)
        return memory.load_memory_variables({})

conversation_manager = ConversationManager()


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Check API health, MCP status, and LangChain integration"""
    return HealthResponse(
        status="operational",
        mcp_enabled=True,
        langchain_enabled=True,
        tools_available=len(TOOLS_SCHEMA),
        timestamp=datetime.now().isoformat()
    )


# ============================================================================
# MCP ENDPOINTS
# ============================================================================

@app.get("/tools", tags=["MCP"])
async def get_available_tools():
    """Get all available MCP tools"""
    return {
        "tools": TOOLS_SCHEMA,
        "count": len(TOOLS_SCHEMA),
        "timestamp": datetime.now().isoformat()
    }


@app.get("/resources", tags=["MCP"])
async def get_available_resources():
    """Get all available MCP resources"""
    return {
        "resources": RESOURCES,
        "count": len(RESOURCES),
        "timestamp": datetime.now().isoformat()
    }


# ============================================================================
# MAIN CONVERSE ENDPOINT (Enhanced with LangChain + MCP)
# ============================================================================

@app.post("/converse", response_model=ConverseResponse, tags=["Chat"])
async def converse(request: ConverseRequest):
    """
    Main conversation endpoint with LangChain memory & MCP tool integration
    No need to provide conversation_id - it's managed by user_id automatically
    """
    try:
        user_id = request.user_id or "default-user"
        logger.info(f"💬 Conversation started for user {user_id}: {request.user_message[:50]}...")
        
        # Get or create memory for this user
        memory = conversation_manager.get_memory(user_id)
        
        # Get chat history
        history_vars = memory.load_memory_variables({})
        chat_history = history_vars.get("chat_history", [])
        
        # Build messages for OpenAI
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
        ]
        
        # Add chat history
        for msg in chat_history:
            if hasattr(msg, 'type'):
                if msg.type == "human":
                    messages.append({"role": "user", "content": msg.content})
                elif msg.type == "ai":
                    messages.append({"role": "assistant", "content": msg.content})
        
        # Add current user message
        messages.append({"role": "user", "content": request.user_message})
        
        # Initial AI response with tools
        logger.info("🤖 Requesting AI response with MCP tools...")
        
        # Convert MCP tools to OpenAI format
        openai_tools = convert_to_openai_tools(TOOLS_SCHEMA)
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=openai_tools,
            tool_choice="auto",
            max_tokens=1024
        )
        
        # Process response
        tool_calls_made = []
        assistant_message = ""
        
        for choice in response.choices:
            if choice.message.content:
                assistant_message = choice.message.content
        
        # Handle tool calls if present
        if response.choices[0].message.tool_calls:
            logger.info(f"🔧 Processing {len(response.choices[0].message.tool_calls)} tool calls")
            
            tool_results = []
            
            for tool_call in response.choices[0].message.tool_calls:
                tool_name = tool_call.function.name
                tool_arguments = json.loads(tool_call.function.arguments)
                
                logger.info(f"📞 Calling tool: {tool_name}")
                
                # Add travelerId and userId to arguments if not present
                if tool_name != "post_trip":
                    tool_arguments.setdefault("travelerId", user_id)
                    tool_arguments.setdefault("userId", user_id)
                
                # Map startLocation/endLocation to startCity/endCity for post_trip
                if tool_name == "post_trip":
                    if "startLocation" in tool_arguments and "startCity" not in tool_arguments:
                        tool_arguments["startCity"] = tool_arguments.pop("startLocation")
                    if "endLocation" in tool_arguments and "endCity" not in tool_arguments:
                        tool_arguments["endCity"] = tool_arguments.pop("endLocation")
                
                # Execute tool via MCP server
                tool_result = await handle_tool_call(tool_name, tool_arguments)
                
                tool_calls_made.append({
                    "tool": tool_name,
                    "arguments": tool_arguments,
                    "result": tool_result
                })
                
                logger.info(f"✅ Tool result: {tool_result.get('success', False)}")
                
                tool_results.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "content": json.dumps(tool_result)
                })
            
            # Add tool results to conversation and get follow-up response
            if tool_results:
                logger.info("🔄 Getting follow-up response from AI...")
                
                messages.append({"role": "assistant", "content": assistant_message})
                messages.append({"role": "assistant", "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in response.choices[0].message.tool_calls
                ]})
                messages.extend(tool_results)
                
                # Get final response
                follow_up = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    max_tokens=512
                )
                
                if follow_up.choices[0].message.content:
                    assistant_message = follow_up.choices[0].message.content
        
        # Detect action
        action = None
        should_post = False
        
        if tool_calls_made:
            should_post = True
            for tool_call in tool_calls_made:
                if "post_" in tool_call["tool"]:
                    action = tool_call["tool"]
                    break
        
        # Save interaction to LangChain memory
        conversation_manager.save_context(
            user_id,
            {"input": request.user_message},
            {"output": assistant_message}
        )
        
        logger.info(f"✅ Response generated. Tools called: {len(tool_calls_made)}")
        
        return ConverseResponse(
            assistant_message=assistant_message,
            action=action,
            should_post=should_post,
            user_id=user_id,
            tool_calls=tool_calls_made
        )
        
    except Exception as e:
        logger.error(f"❌ Converse error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# CONVERSATION HISTORY ENDPOINT
# ============================================================================

@app.get("/conversation-history/{user_id}", tags=["Chat"])
async def get_conversation_history(user_id: str):
    """Get conversation history for a user"""
    try:
        history = conversation_manager.get_history(user_id)
        return {
            "user_id": user_id,
            "history": history,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ History retrieval error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# CLEAR CONVERSATION ENDPOINT
# ============================================================================

@app.post("/clear-conversation/{user_id}", tags=["Chat"])
async def clear_conversation(user_id: str):
    """Clear conversation history for a user"""
    try:
        if user_id in conversation_manager.memories:
            del conversation_manager.memories[user_id]
            logger.info(f"✅ Cleared conversation for user {user_id}")
            return {
                "success": True,
                "message": f"Conversation cleared for user {user_id}",
                "timestamp": datetime.now().isoformat()
            }
        else:
            return {
                "success": False,
                "message": f"No conversation found for user {user_id}",
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"❌ Clear conversation error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# TRIP POSTING ENDPOINT (Uses MCP tools)
# ============================================================================

@app.post("/post-trip", tags=["Posting"])
async def post_trip(request: Dict[str, Any]):
    """
    Post trip using MCP tools
    """
    try:
        logger.info("🚗 Posting trip via MCP...")
        
        # Add startCity to request payload
        if "startCity" not in request:
            request["startCity"] = request.get("startLocation")
        
        result = await handle_tool_call("post_trip", request)
        
        if result.get("success"):
            return {"success": True, "data": result}
        else:
            raise HTTPException(status_code=400, detail=result.get("error"))
        
    except Exception as e:
        logger.error(f"❌ Post trip error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# PACKAGE POSTING ENDPOINT (Uses MCP tools)
# ============================================================================

@app.post("/post-package", tags=["Posting"])
async def post_package(request: Dict[str, Any]):
    """
    Post package using MCP tools
    """
    try:
        logger.info("📦 Posting package via MCP...")
        
        result = await handle_tool_call("post_package", request)
        
        if result.get("success"):
            return {"success": True, "data": result}
        else:
            raise HTTPException(status_code=400, detail=result.get("error"))
        
    except Exception as e:
        logger.error(f"❌ Post package error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# ROOT ENDPOINT
# ============================================================================

@app.get("/", tags=["Info"])
async def root():
    """API information"""
    return {
        "name": "TravelPack AI Service",
        "version": "3.0",
        "mcp_enabled": True,
        "langchain_enabled": True,
        "endpoints": {
            "health": "/health",
            "tools": "/tools",
            "resources": "/resources",
            "chat": "/converse",
            "conversation_history": "/conversation-history/{user_id}",
            "clear_conversation": "/clear-conversation/{user_id}",
            "post_trip": "/post-trip",
            "post_package": "/post-package"
        },
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app_mcp:app", host="127.0.0.1", port=8001, reload=False)
