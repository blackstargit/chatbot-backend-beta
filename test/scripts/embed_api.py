import asyncio
import json
import uuid
from typing import List, Dict, Any, Optional
from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import FastAPI, Path, Body, Response, Request, status, HTTPException, Depends
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator

# Mock In-Memory Storage
embed_configs = {}  # Maps uuid to embed config
embed_chats = []  # List of chat messages
workspaces = {}  # Maps workspace_id to workspace info

# --- Pydantic Models ---
class StreamChatRequest(BaseModel):
    sessionId: str
    message: str
    prompt: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = None
    username: Optional[str] = None

class ChatHistoryItem(BaseModel):
    role: str
    content: str
    
class ChatHistoryResponse(BaseModel):
    history: List[ChatHistoryItem]

class EmbedChat:
    """Class for managing embed chat records"""
    
    @staticmethod
    def new(embed_id: int, prompt: str, response: Dict, connection_info: Dict, session_id: str):
        """Create a new embed chat record"""
        chat = {
            "id": len(embed_chats) + 1,
            "embed_id": embed_id,
            "prompt": prompt,
            "response": json.dumps(response),
            "connection_information": json.dumps(connection_info),
            "session_id": session_id,
            "include": True,
            "createdAt": datetime.now().isoformat()
        }
        embed_chats.append(chat)
        return {"chat": chat, "message": None}
    
    @staticmethod
    def filter_sources(chats: List[Dict]) -> List[Dict]:
        """Filter sources from chat responses"""
        filtered_chats = []
        for chat in chats:
            chat_copy = chat.copy()
            response = json.loads(chat_copy["response"])
            if "sources" in response:
                del response["sources"]
            chat_copy["response"] = json.dumps(response)
            filtered_chats.append(chat_copy)
        return filtered_chats
    
    @staticmethod
    def for_embed_by_user(embed_id: int, session_id: str, limit=None, order_by=None, filter_sources=False):
        """Get chats for an embed and session"""
        if not embed_id or not session_id:
            return []
        
        filtered_chats = [
            chat for chat in embed_chats 
            if chat["embed_id"] == embed_id and 
               chat["session_id"] == session_id and
               chat["include"] == True
        ]
        
        # Apply ordering
        if order_by:
            if order_by.get("id") == "desc":
                filtered_chats = sorted(filtered_chats, key=lambda x: x["id"], reverse=True)
            else:
                filtered_chats = sorted(filtered_chats, key=lambda x: x["id"])
        
        # Apply limit
        if limit:
            filtered_chats = filtered_chats[:limit]
        
        # Filter sources if requested
        if filter_sources:
            return EmbedChat.filter_sources(filtered_chats)
        
        return filtered_chats
    
    @staticmethod
    def mark_history_invalid(embed_id: int, session_id: str):
        """Mark chat history as invalid"""
        if not embed_id or not session_id:
            return
        
        for chat in embed_chats:
            if chat["embed_id"] == embed_id and chat["session_id"] == session_id:
                chat["include"] = False
    
    @staticmethod
    def count(clause: Dict = None):
        """Count chats based on criteria"""
        if not clause:
            return len(embed_chats)
        
        count = 0
        for chat in embed_chats:
            matches = True
            for key, value in clause.items():
                if key == "createdAt" and "gte" in value:
                    chat_date = datetime.fromisoformat(chat["createdAt"])
                    compare_date = datetime.fromisoformat(value["gte"]) if isinstance(value["gte"], str) else value["gte"]
                    if chat_date < compare_date:
                        matches = False
                        break
                elif key not in chat or chat[key] != value:
                    matches = False
                    break
            if matches:
                count += 1
        
        return count

class EmbedConfig:
    """Class for managing embed config records"""
    
    writable = [
        "enabled", "allowlist_domains", "allow_model_override", 
        "allow_temperature_override", "allow_prompt_override",
        "max_chats_per_day", "max_chats_per_session", "chat_mode",
        "workspace_id"
    ]
    
    @staticmethod
    def get(clause: Dict):
        """Get an embed config that matches the clause"""
        for embed_id, config in embed_configs.items():
            matches = True
            for key, value in clause.items():
                if key == "uuid" and config.get("uuid") == value:
                    return config
                elif key == "id" and config.get("id") == value:
                    return config
                elif key not in config or config[key] != value:
                    matches = False
                    break
            if matches:
                return config
        return None
    
    @staticmethod
    def get_with_workspace(clause: Dict):
        """Get an embed config with workspace info"""
        config = EmbedConfig.get(clause)
        if config:
            workspace_id = config.get("workspace_id")
            if workspace_id and workspace_id in workspaces:
                config["workspace"] = workspaces[workspace_id]
        return config
    
    @staticmethod
    def parse_allowed_hosts(embed: Dict):
        """Parse allowed hosts from embed config"""
        if not embed.get("allowlist_domains"):
            return None
        
        try:
            return json.loads(embed["allowlist_domains"])
        except:
            print(f"Failed to parse allowlist_domains for Embed {embed.get('id')}!")
            return []

# --- Middleware Functions ---
async def valid_embed_config(request: Request, embed_id: str = Path(...)):
    """Middleware to validate and retrieve embed config"""
    embed = EmbedConfig.get_with_workspace({"uuid": embed_id})
    if not embed:
        raise HTTPException(status_code=404, detail="Embed configuration not found")
    
    request.state.embed_config = embed
    return embed

async def valid_embed_config_id(request: Request, embed_id: str = Path(...)):
    """Middleware to validate and retrieve embed config by ID"""
    embed = EmbedConfig.get({"id": int(embed_id)})
    if not embed:
        raise HTTPException(status_code=404, detail="Embed configuration not found")
    
    request.state.embed_config = embed
    return embed

async def set_connection_meta(request: Request):
    """Middleware to set connection metadata"""
    connection = {
        "host": request.headers.get("origin"),
        "ip": request.client.host if request.client else None,
    }
    request.state.connection = connection
    return connection

async def can_respond(request: Request, body: dict):
    """Middleware to check if embed can respond"""
    embed = request.state.embed_config
    if not embed:
        raise HTTPException(status_code=404, detail="Embed configuration not found")
    
    # Block if disabled by admin
    if not embed.get("enabled", False):
        raise HTTPException(
            status_code=503,
            detail={
                "id": str(uuid.uuid4()),
                "type": "abort",
                "textResponse": None,
                "sources": [],
                "close": True,
                "error": "This chat has been disabled by the administrator - try again later."
            }
        )
    
    # Check if requester hostname is in the valid allowlist of domains
    host = request.headers.get("origin", "")
    allowed_hosts = EmbedConfig.parse_allowed_hosts(embed)
    if allowed_hosts is not None and host not in allowed_hosts:
        raise HTTPException(
            status_code=401,
            detail={
                "id": str(uuid.uuid4()),
                "type": "abort",
                "textResponse": None,
                "sources": [],
                "close": True,
                "error": "Invalid request."
            }
        )
    
    session_id = body.get("sessionId")
    message = body.get("message")
    
    if not session_id or not isinstance(session_id, str):
        raise HTTPException(
            status_code=404,
            detail={
                "id": str(uuid.uuid4()),
                "type": "abort",
                "textResponse": None,
                "sources": [],
                "close": True,
                "error": "Invalid session ID."
            }
        )
    
    # Checking for valid chat mode and message
    VALID_CHAT_MODE = ["query", "chat"]
    if not message or embed.get("chat_mode") not in VALID_CHAT_MODE:
        raise HTTPException(
            status_code=400,
            detail={
                "id": str(uuid.uuid4()),
                "type": "abort",
                "textResponse": None,
                "sources": [],
                "close": True,
                "error": "Message is empty." if not message else f"{embed.get('chat_mode')} is not a valid mode."
            }
        )
    
    # Check for rate limiting
    max_chats_per_day = embed.get("max_chats_per_day")
    if max_chats_per_day and int(max_chats_per_day) > 0:
        daily_chat_count = EmbedChat.count({
            "embed_id": embed["id"],
            "createdAt": {"gte": (datetime.now() - timedelta(days=1)).isoformat()}
        })
        
        if daily_chat_count >= int(max_chats_per_day):
            raise HTTPException(
                status_code=429,
                detail={
                    "id": str(uuid.uuid4()),
                    "type": "abort",
                    "textResponse": None,
                    "sources": [],
                    "close": True,
                    "error": "Rate limit exceeded",
                    "errorMsg": "The quota for this chat has been reached. Try again later or contact the site owner."
                }
            )
    
    # Check for session rate limiting
    max_chats_per_session = embed.get("max_chats_per_session")
    if max_chats_per_session and int(max_chats_per_session) > 0:
        daily_session_count = EmbedChat.count({
            "embed_id": embed["id"],
            "session_id": session_id,
            "createdAt": {"gte": (datetime.now() - timedelta(days=1)).isoformat()}
        })
        
        if daily_session_count >= int(max_chats_per_session):
            raise HTTPException(
                status_code=429,
                detail={
                    "id": str(uuid.uuid4()),
                    "type": "abort",
                    "textResponse": None,
                    "sources": [],
                    "close": True,
                    "error": "Your quota for this chat has been reached. Try again later or contact the site owner."
                }
            )
    
    return True

# --- Helper Functions ---
def convert_to_chat_history(chats: List[Dict]) -> List[Dict]:
    """Convert embed chats to chat history format"""
    history = []
    for chat in chats:
        history.append({"role": "user", "content": chat["prompt"]})
        response_data = json.loads(chat["response"])
        if "text" in response_data:
            history.append({"role": "assistant", "content": response_data["text"]})
    return history

def write_response_chunk(data: Dict) -> str:
    """Format a response chunk for SSE"""
    return f"data: {json.dumps(data)}\n\n"

# --- Mock LLM and Document Functions ---
async def stream_chat_with_for_embed(response_writer, embed, message, session_id, options):
    """Mock function for streaming chat with embed"""
    request_id = str(uuid.uuid4())
    
    # Mock response and sources
    mock_response = f"This is a mock response to: {message}"
    mock_sources = [
        {"id": "doc1", "title": "Example Document 1", "text": "Sample content..."},
        {"id": "doc2", "title": "Example Document 2", "text": "More sample content..."}
    ]
    
    # If streaming
    async for chunk in mock_stream_generator(request_id, mock_response, mock_sources):
        await response_writer.write(chunk)
    
    # Save chat to history
    connection_info = {
        "host": "origin",
        "ip": "127.0.0.1",
        "username": options.get("username")
    }
    
    EmbedChat.new(
        embed_id=embed["id"], 
        prompt=message,
        response={"text": mock_response, "type": embed.get("chat_mode", "query"), "sources": mock_sources},
        connection_info=connection_info,
        session_id=session_id
    )

async def mock_stream_generator(request_id, response_text, sources):
    """Generate streaming response chunks"""
    # Start chunk
    yield write_response_chunk({
        "id": request_id,
        "type": "start",
        "sources": [],
        "textResponse": None,
        "close": False,
        "error": False
    })
    await asyncio.sleep(0.2)
    
    # Text chunks
    words = response_text.split()
    for i, word in enumerate(words):
        yield write_response_chunk({
            "id": str(uuid.uuid4()),
            "type": "textResponseChunk",
            "textResponse": f"{word} " if i < len(words) - 1 else word,
            "sources": [],
            "close": False,
            "error": False
        })
        await asyncio.sleep(0.1)
    
    # Complete chunk
    yield write_response_chunk({
        "id": request_id,
        "type": "complete",
        "textResponse": None,
        "sources": sources,
        "close": True,
        "error": False
    })

# --- Endpoints ---
def embed_routes(app: FastAPI):
    """Register embed endpoints with the FastAPI app"""
    
    @app.post("/embed/{embed_id}/stream-chat")
    async def stream_chat(
        embed_id: str = Path(...),
        request: Request = None,
        body: StreamChatRequest = Body(...)
    ):
        embed = await valid_embed_config(request, embed_id)
        await set_connection_meta(request)
        await can_respond(request, body.dict())
        
        # Set response headers for SSE
        response = StreamingResponse(
            content=stream_with_context(request, embed, body),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Content-Type": "text/event-stream",
                "Access-Control-Allow-Origin": "*",
                "Connection": "keep-alive"
            }
        )
        return response
    
    @app.get("/embed/{embed_id}/{session_id}")
    async def get_chat_history(
        embed_id: str = Path(...),
        session_id: str = Path(...),
        request: Request = None
    ):
        embed = await valid_embed_config(request, embed_id)
        
        history = EmbedChat.for_embed_by_user(
            embed_id=embed["id"],
            session_id=session_id,
            limit=None,
            order_by=None,
            filter_sources=True
        )
        
        return {"history": convert_to_chat_history(history)}
    
    @app.delete("/embed/{embed_id}/{session_id}")
    async def delete_chat_history(
        embed_id: str = Path(...),
        session_id: str = Path(...),
        request: Request = None
    ):
        embed = await valid_embed_config(request, embed_id)
        
        EmbedChat.mark_history_invalid(embed["id"], session_id)
        return Response(status_code=200)

async def stream_with_context(request: Request, embed: Dict, body: StreamChatRequest):
    """Stream chat response with context"""
    class AsyncResponseWriter:
        async def write(self, content):
            yield content
    
    response_writer = AsyncResponseWriter()
    
    try:
        options = {
            "prompt": body.prompt,
            "model": body.model,
            "temperature": body.temperature,
            "username": body.username
        }
        
        # Create another async generator that calls stream_chat_with_for_embed and yields chunks
        async for chunk in await stream_chat_with_for_embed(response_writer, embed, body.message, body.sessionId, options):
            yield chunk
    except Exception as e:
        error_id = str(uuid.uuid4())
        error_chunk = write_response_chunk({
            "id": error_id,
            "type": "abort",
            "textResponse": None,
            "sources": [],
            "close": True,
            "error": str(e)
        })
        yield error_chunk

# --- Setup Mock Data ---
def initialize_mock_data():
    """Initialize mock data for testing"""
    # Create a mock workspace
    workspace_id = 1
    workspaces[workspace_id] = {
        "id": workspace_id,
        "name": "Test Workspace",
        "slug": "test-workspace",
        "chatProvider": "openai",
        "chatModel": "gpt-3.5-turbo",
        "openAiPrompt": "You are a helpful assistant.",
        "openAiTemp": 0.7,
        "similarityThreshold": 0.7,
        "topN": 4,
        "vectorSearchMode": "default"
    }
    
    # Create a mock embed config
    embed_id = 1
    embed_uuid = "12345678-1234-5678-1234-567812345678"
    embed_configs[embed_uuid] = {
        "id": embed_id,
        "uuid": embed_uuid,
        "enabled": True,
        "chat_mode": "query",
        "allowlist_domains": json.dumps(["https://example.com"]),
        "allow_model_override": True,
        "allow_temperature_override": True,
        "allow_prompt_override": True,
        "max_chats_per_day": 100,
        "max_chats_per_session": 20,
        "workspace_id": workspace_id
    }

# Initialize mock data
initialize_mock_data()
