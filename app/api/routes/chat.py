from fastapi import APIRouter, Depends, HTTPException, status, Header
from typing import Dict, Any, Optional, List
import uuid

from ...models.chat import ChatRequest, ChatResponse, ChatHistory
from ...services.lightrag_service import lightrag_service
from ...services.auth_service import auth_service
from ...services.analytics_service import analytics_service
from ...db.supabase import supabase
from ...core.config import settings

router = APIRouter()

async def verify_api_key(x_api_key: str = Header(None)):
    """
    Dependency to verify API key
    """
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key is required",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    if not auth_service.verify_api_key(x_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    return x_api_key

@router.post("/message", response_model=ChatResponse)
async def chat_message(
    request: ChatRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    Process a chat message and return a response
    """
    # Generate session ID if not provided
    session_id = request.session_id or str(uuid.uuid4())
    
    # Get chat history if session ID is provided
    chat_history = []
    if request.session_id:
        history = supabase.get_chat_history(session_id, limit=10)
        chat_history = [{"role": msg["role"], "content": msg["content"]} for msg in history]
    
    # Process the query with LightRAG
    response = await lightrag_service.process_query(
        query=request.message,
        chat_history=chat_history,
        session_id=session_id
    )
    
    # Track the chat event in analytics
    analytics_service.track_chat_event(
        session_id=session_id,
        message=request.message,
        is_user=True,
        page_url=request.page_url
    )
    
    analytics_service.track_chat_event(
        session_id=session_id,
        message=response["answer"],
        is_user=False,
        page_url=request.page_url
    )
    
    # Generate quick replies based on the context
    quick_replies = ["Tell me more", "How does it work?", "Can you explain further?"]
    
    return ChatResponse(
        answer=response["answer"],
        session_id=session_id,
        sources=response.get("sources", []),
        quick_replies=quick_replies
    )

@router.get("/history/{session_id}", response_model=ChatHistory)
async def get_chat_history(
    session_id: str,
    api_key: str = Depends(verify_api_key)
):
    """
    Get chat history for a specific session
    """
    messages = supabase.get_chat_history(session_id)
    
    if not messages:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No chat history found for session {session_id}"
        )
    
    return ChatHistory(
        session_id=session_id,
        messages=messages
    )

@router.post("/lead", response_model=Dict[str, Any])
async def capture_lead(
    session_id: str,
    lead_data: Dict[str, Any],
    page_url: Optional[str] = None,
    api_key: str = Depends(verify_api_key)
):
    """
    Capture lead information from chat
    """
    # Save lead to Supabase
    lead = supabase.save_lead(session_id, lead_data)
    
    # Track lead capture in analytics
    analytics_service.track_lead_capture(
        session_id=session_id,
        lead_data=lead_data,
        page_url=page_url
    )
    
    return {
        "message": "Lead captured successfully",
        "lead_id": lead.get("id") if lead else None
    }

@router.post("/whatsapp-webhook", include_in_schema=False)
async def whatsapp_webhook(
    payload: Dict[str, Any],
    x_hub_signature: Optional[str] = Header(None)
):
    """
    Webhook for WhatsApp messages
    """
    # Verify webhook signature
    # This would normally validate the signature from Meta
    # For simplicity, we're skipping this step
    
    try:
        # Extract the message from the WhatsApp payload
        entry = payload.get("entry", [{}])[0]
        changes = entry.get("changes", [{}])[0]
        value = changes.get("value", {})
        messages = value.get("messages", [{}])[0]
        
        # Extract message details
        from_number = messages.get("from")
        message_text = messages.get("text", {}).get("body", "")
        
        if not from_number or not message_text:
            return {"status": "error", "message": "Invalid message format"}
        
        # Generate a session ID based on the phone number
        session_id = f"whatsapp_{from_number}"
        
        # Process the message with LightRAG
        response = await lightrag_service.process_query(
            query=message_text,
            session_id=session_id
        )
        
        # In a real implementation, you would send the response back to WhatsApp
        # using the Cloud API. For now, we'll just return it in the response.
        return {
            "status": "success",
            "message": "Message processed",
            "response": response["answer"]
        }
    
    except Exception as e:
        return {"status": "error", "message": str(e)}
