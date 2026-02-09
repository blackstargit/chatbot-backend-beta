from fastapi import APIRouter, Depends, HTTPException, status, Header, Query
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

from ...services.auth_service import auth_service
from ...db.supabase import supabase
from ...models.chat import ChatHistory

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

@router.get("/sessions", response_model=List[Dict[str, Any]])
async def get_chat_sessions(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    limit: int = Query(50, description="Maximum number of sessions to return"),
    api_key: str = Depends(verify_api_key)
):
    """
    Get a list of chat sessions with optional date filtering
    """
    query = supabase.get_client().table("chat_messages")\
        .select("session_id, count(*), min(timestamp), max(timestamp)")\
        .group_by("session_id")
    
    # Apply date filters if provided
    if start_date:
        try:
            start_datetime = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.gte("timestamp", start_datetime.isoformat())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid start_date format. Use YYYY-MM-DD."
            )
    
    if end_date:
        try:
            end_datetime = datetime.strptime(end_date, "%Y-%m-%d")
            # Add a day to include the entire end date
            end_datetime = end_datetime + timedelta(days=1)
            query = query.lt("timestamp", end_datetime.isoformat())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid end_date format. Use YYYY-MM-DD."
            )
    
    # Execute the query
    response = query.order("max(timestamp)", desc=True).limit(limit).execute()
    
    if not response.data:
        return []
    
    # Format the response
    sessions = []
    for session in response.data:
        sessions.append({
            "session_id": session["session_id"],
            "message_count": session["count"],
            "first_message": session["min"],
            "last_message": session["max"]
        })
    
    return sessions

@router.get("/sessions/{session_id}", response_model=ChatHistory)
async def get_session_history(
    session_id: str,
    api_key: str = Depends(verify_api_key)
):
    """
    Get complete chat history for a specific session
    """
    # Get messages for the session
    response = supabase.get_client().table("chat_messages")\
        .select("*")\
        .eq("session_id", session_id)\
        .order("timestamp", desc=False)\
        .execute()
    
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No chat history found for session {session_id}"
        )
    
    # Get lead information if available
    lead_response = supabase.get_client().table("leads")\
        .select("*")\
        .eq("session_id", session_id)\
        .execute()
    
    lead_data = lead_response.data[0] if lead_response.data else None
    
    # Format the response
    return ChatHistory(
        session_id=session_id,
        messages=response.data,
        metadata={"lead": lead_data} if lead_data else None
    )

@router.delete("/sessions/{session_id}", response_model=Dict[str, Any])
async def delete_session_history(
    session_id: str,
    api_key: str = Depends(verify_api_key)
):
    """
    Delete chat history for a specific session
    """
    # Delete messages for the session
    response = supabase.get_client().table("chat_messages")\
        .delete()\
        .eq("session_id", session_id)\
        .execute()
    
    # Also delete any lead information
    lead_response = supabase.get_client().table("leads")\
        .delete()\
        .eq("session_id", session_id)\
        .execute()
    
    return {
        "message": f"Chat history deleted for session {session_id}",
        "deleted_messages": len(response.data) if response.data else 0,
        "deleted_leads": len(lead_response.data) if lead_response.data else 0
    }
