from typing import Dict, Any, List, Optional
from posthog import Posthog
from ..core.config import settings

class AnalyticsService:
    """
    Service for tracking analytics events with PostHog
    """
    def __init__(self):
        self.posthog = Posthog(
            api_key=settings.POSTHOG_API_KEY,
            host=settings.POSTHOG_HOST
        )
    
    def track_event(self, 
                   event_name: str, 
                   distinct_id: str, 
                   properties: Optional[Dict[str, Any]] = None) -> bool:
        """
        Track an event in PostHog
        
        Args:
            event_name: Name of the event to track
            distinct_id: Unique identifier for the user
            properties: Additional properties for the event
            
        Returns:
            True if event was tracked successfully, False otherwise
        """
        try:
            self.posthog.capture(
                distinct_id=distinct_id,
                event=event_name,
                properties=properties or {}
            )
            return True
        except Exception:
            # Log the error but don't fail the request
            return False
    
    def track_chat_event(self, 
                        session_id: str, 
                        message: str, 
                        is_user: bool = True,
                        page_url: Optional[str] = None) -> bool:
        """
        Track a chat message event
        
        Args:
            session_id: Unique identifier for the chat session
            message: Content of the message
            is_user: Whether the message is from the user (True) or assistant (False)
            page_url: URL of the page where the chat is happening
            
        Returns:
            True if event was tracked successfully, False otherwise
        """
        event_name = "chat_message_sent" if is_user else "chat_message_received"
        properties = {
            "message_length": len(message),
            "page_url": page_url
        }
        
        return self.track_event(
            event_name=event_name,
            distinct_id=session_id,
            properties=properties
        )
    
    def track_lead_capture(self, 
                          session_id: str, 
                          lead_data: Dict[str, Any],
                          page_url: Optional[str] = None) -> bool:
        """
        Track a lead capture event
        
        Args:
            session_id: Unique identifier for the chat session
            lead_data: Lead information including name, email, etc.
            page_url: URL of the page where the lead was captured
            
        Returns:
            True if event was tracked successfully, False otherwise
        """
        properties = {
            "page_url": page_url,
            **lead_data
        }
        
        return self.track_event(
            event_name="lead_captured",
            distinct_id=session_id,
            properties=properties
        )
    
    def get_analytics_data(self, 
                          start_date: str, 
                          end_date: str, 
                          event_names: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Get analytics data from PostHog
        
        Args:
            start_date: Start date for the data (YYYY-MM-DD)
            end_date: End date for the data (YYYY-MM-DD)
            event_names: List of event names to filter by
            
        Returns:
            Analytics data
        """
        # This would typically use PostHog's API to get analytics data
        # For now, we'll return a placeholder
        return {
            "total_chats": 0,
            "total_leads": 0,
            "messages_per_chat": 0,
            "popular_pages": []
        }

# Create a singleton instance
analytics_service = AnalyticsService()
