from fastapi import APIRouter, Depends, HTTPException, status, Header, Query, Request
from typing import Dict, Any, Optional
import json

from ...services.auth_service import auth_service
from ...services.whatsapp_service import whatsapp_service
from ...services.lightrag_service import lightrag_service
from ...services.analytics_service import analytics_service

router = APIRouter()

@router.get("/webhook", response_model=Dict[str, Any])
async def verify_whatsapp_webhook(
    mode: str = Query(..., description="Mode parameter from WhatsApp"),
    verify_token: str = Query(..., description="Verification token"),
    challenge: str = Query(..., description="Challenge string")
):
    """
    Verify WhatsApp webhook subscription
    """
    response = whatsapp_service.verify_webhook(mode, verify_token, challenge)
    
    if response["status"] == "success":
        return {"hub.challenge": response["challenge"]}
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verification failed"
        )

@router.post("/webhook", response_model=Dict[str, Any])
async def process_whatsapp_webhook(
    request: Request,
    x_hub_signature: Optional[str] = Header(None)
):
    """
    Process incoming WhatsApp webhook
    """
    # Get the raw request body
    body = await request.body()
    payload = json.loads(body)
    
    # Process the webhook payload
    message_data = whatsapp_service.process_webhook_payload(payload)
    
    if "error" in message_data:
        return {"status": "error", "message": message_data["error"]}
    
    try:
        # Extract message details
        contact = message_data["contact"]
        message = message_data["message"]
        
        # Generate a session ID based on the phone number
        session_id = f"whatsapp_{contact['phone']}"
        
        # Process the message with LightRAG
        response = await lightrag_service.process_query(
            query=message["content"],
            session_id=session_id
        )
        
        # Track the event in analytics
        analytics_service.track_chat_event(
            session_id=session_id,
            message=message["content"],
            is_user=True
        )
        
        # Send the response back to WhatsApp
        send_response = whatsapp_service.send_message(
            to=contact["phone"],
            message=response["answer"]
        )
        
        # Track the response in analytics
        analytics_service.track_chat_event(
            session_id=session_id,
            message=response["answer"],
            is_user=False
        )
        
        return {
            "status": "success",
            "message": "Message processed and response sent",
            "response": send_response
        }
    
    except Exception as e:
        return {"status": "error", "message": str(e)}

@router.post("/send", response_model=Dict[str, Any])
async def send_whatsapp_message(
    phone: str,
    message: str,
    api_key: str = Header(...)
):
    """
    Send a WhatsApp message
    """
    # Verify API key
    if not auth_service.verify_api_key(api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    # Send the message
    response = whatsapp_service.send_message(
        to=phone,
        message=message
    )
    
    if "error" in response:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=response["error"]
        )
    
    return {
        "status": "success",
        "message": "Message sent",
        "response": response
    }
