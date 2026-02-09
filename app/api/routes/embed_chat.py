from fastapi import APIRouter, Path, Request
from pydantic import BaseModel
from typing import Optional, Any
from fastapi.responses import JSONResponse

router = APIRouter()

class StreamChatRequest(BaseModel):
    message: str
    sessionId: str
    username: Optional[str] = None
    prompt: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[Any] = None

@router.get("/{embed_id}/{session_id}")
async def get_chat():

    # TODO: Connect this to your RAG/chat logic
    # For now, just echo the received data
    return JSONResponse({
        "status": "success",
        "embed_id": "embed_id",
        "received": "HIYA"
    })

@router.delete("/{embed_id}/{session_id}")
async def delete_chat(
):
    # TODO: Connect this to your RAG/chat logic
    # For now, just echo the received data
    return JSONResponse({
        "status": "success",
        "embed_id": "embed_id",
        "received": "HIYA"
    })

@router.post("/{embed_id}/stream-chat")
async def stream_chat(
    embed_id: str = Path(..., description="Embed ID"),
    payload: StreamChatRequest = None,
    request: Request = None
):
    # TODO: Connect this to your RAG/chat logic
    # For now, just echo the received data
    print("Embed ID: ", embed_id)
    
    return JSONResponse({
        "status": "success",
        "embed_id": embed_id,
        "received": payload.dict() if payload else None
    })
