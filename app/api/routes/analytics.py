from fastapi import APIRouter, Depends, HTTPException, status, Header, Query
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

from ...services.auth_service import auth_service
from ...services.analytics_service import analytics_service
from ...db.supabase import supabase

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

@router.get("/dashboard", response_model=Dict[str, Any])
async def get_analytics_dashboard(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    api_key: str = Depends(verify_api_key)
):
    """
    Get analytics dashboard data
    """
    # Set default date range if not provided
    if not end_date:
        end_date = datetime.utcnow().strftime("%Y-%m-%d")
    
    if not start_date:
        # Default to 30 days before end date
        end_datetime = datetime.strptime(end_date, "%Y-%m-%d")
        start_datetime = end_datetime - timedelta(days=30)
        start_date = start_datetime.strftime("%Y-%m-%d")
    
    # Get analytics data from PostHog
    posthog_data = analytics_service.get_analytics_data(
        start_date=start_date,
        end_date=end_date
    )
    
    # Get chat statistics from Supabase
    chat_stats = await get_chat_statistics(start_date, end_date)
    
    # Get lead statistics from Supabase
    lead_stats = await get_lead_statistics(start_date, end_date)
    
    # Combine all data
    return {
        "time_period": {
            "start_date": start_date,
            "end_date": end_date
        },
        "chat_statistics": chat_stats,
        "lead_statistics": lead_stats,
        "page_statistics": posthog_data.get("popular_pages", [])
    }

async def get_chat_statistics(start_date: str, end_date: str) -> Dict[str, Any]:
    """
    Get chat statistics from Supabase
    """
    try:
        # Parse dates
        start_datetime = datetime.strptime(start_date, "%Y-%m-%d")
        end_datetime = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
        
        # Get total chat sessions
        sessions_query = supabase.get_client().table("chat_messages")\
            .select("session_id, count(*)")\
            .gte("timestamp", start_datetime.isoformat())\
            .lt("timestamp", end_datetime.isoformat())\
            .group_by("session_id")
        
        sessions_response = sessions_query.execute()
        
        # Get total messages
        messages_query = supabase.get_client().table("chat_messages")\
            .select("count(*)")\
            .gte("timestamp", start_datetime.isoformat())\
            .lt("timestamp", end_datetime.isoformat())
        
        messages_response = messages_query.execute()
        
        # Calculate statistics
        total_sessions = len(sessions_response.data) if sessions_response.data else 0
        total_messages = messages_response.data[0]["count"] if messages_response.data else 0
        avg_messages_per_session = total_messages / total_sessions if total_sessions > 0 else 0
        
        return {
            "total_sessions": total_sessions,
            "total_messages": total_messages,
            "avg_messages_per_session": round(avg_messages_per_session, 2)
        }
    
    except Exception as e:
        return {
            "total_sessions": 0,
            "total_messages": 0,
            "avg_messages_per_session": 0,
            "error": str(e)
        }

async def get_lead_statistics(start_date: str, end_date: str) -> Dict[str, Any]:
    """
    Get lead statistics from Supabase
    """
    try:
        # Parse dates
        start_datetime = datetime.strptime(start_date, "%Y-%m-%d")
        end_datetime = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
        
        # Get total leads
        leads_query = supabase.get_client().table("leads")\
            .select("count(*)")\
            .gte("created_at", start_datetime.isoformat())\
            .lt("created_at", end_datetime.isoformat())
        
        leads_response = leads_query.execute()
        
        # Get chat sessions with leads
        sessions_with_leads_query = supabase.get_client().table("leads")\
            .select("session_id")\
            .gte("created_at", start_datetime.isoformat())\
            .lt("created_at", end_datetime.isoformat())
        
        sessions_with_leads_response = sessions_with_leads_query.execute()
        
        # Get total chat sessions for the period
        total_sessions_query = supabase.get_client().table("chat_messages")\
            .select("session_id")\
            .gte("timestamp", start_datetime.isoformat())\
            .lt("timestamp", end_datetime.isoformat())\
            .group_by("session_id")
        
        total_sessions_response = total_sessions_query.execute()
        
        # Calculate statistics
        total_leads = leads_response.data[0]["count"] if leads_response.data else 0
        sessions_with_leads = len(sessions_with_leads_response.data) if sessions_with_leads_response.data else 0
        total_sessions = len(total_sessions_response.data) if total_sessions_response.data else 0
        
        lead_conversion_rate = (sessions_with_leads / total_sessions * 100) if total_sessions > 0 else 0
        
        return {
            "total_leads": total_leads,
            "sessions_with_leads": sessions_with_leads,
            "lead_conversion_rate": round(lead_conversion_rate, 2)
        }
    
    except Exception as e:
        return {
            "total_leads": 0,
            "sessions_with_leads": 0,
            "lead_conversion_rate": 0,
            "error": str(e)
        }

@router.get("/events", response_model=List[Dict[str, Any]])
async def get_analytics_events(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    limit: int = Query(100, description="Maximum number of events to return"),
    api_key: str = Depends(verify_api_key)
):
    """
    Get raw analytics events data
    """
    # This would typically query PostHog for raw events
    # For now, return a placeholder
    return [
        {
            "event": "chat_message_sent",
            "timestamp": "2025-04-28T10:00:00Z",
            "session_id": "example_session_1",
            "properties": {
                "message_length": 42,
                "page_url": "https://example.com/products"
            }
        }
    ]
