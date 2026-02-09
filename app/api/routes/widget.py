from fastapi import APIRouter, Depends, HTTPException, status, Header
from typing import Dict, Any, Optional
import json

from ...services.auth_service import auth_service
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

@router.get("/config/{widget_id}", response_model=Dict[str, Any])
async def get_widget_config(
    widget_id: str,
    api_key: str = Depends(verify_api_key)
):
    """
    Get configuration for a specific widget
    """
    # Query Supabase for the widget configuration
    response = supabase.get_client().table("widget_configs")\
        .select("*")\
        .eq("id", widget_id)\
        .execute()
    
    if not response.data or len(response.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Widget configuration not found for ID {widget_id}"
        )
    
    config = response.data[0]
    
    # Parse theme and other JSON fields
    if "theme" in config and isinstance(config["theme"], str):
        config["theme"] = json.loads(config["theme"])
    
    if "quick_replies" in config and isinstance(config["quick_replies"], str):
        config["quick_replies"] = json.loads(config["quick_replies"])
    
    return config

@router.post("/config", response_model=Dict[str, Any])
async def create_widget_config(
    config: Dict[str, Any],
    api_key: str = Depends(verify_api_key)
):
    """
    Create a new widget configuration
    """
    # Convert complex objects to JSON strings for storage
    if "theme" in config and not isinstance(config["theme"], str):
        config["theme"] = json.dumps(config["theme"])
    
    if "quick_replies" in config and not isinstance(config["quick_replies"], str):
        config["quick_replies"] = json.dumps(config["quick_replies"])
    
    # Insert into Supabase
    response = supabase.get_client().table("widget_configs")\
        .insert(config)\
        .execute()
    
    if not response.data or len(response.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create widget configuration"
        )
    
    created_config = response.data[0]
    
    # Parse theme and other JSON fields for response
    if "theme" in created_config and isinstance(created_config["theme"], str):
        created_config["theme"] = json.loads(created_config["theme"])
    
    if "quick_replies" in created_config and isinstance(created_config["quick_replies"], str):
        created_config["quick_replies"] = json.loads(created_config["quick_replies"])
    
    return created_config

@router.put("/config/{widget_id}", response_model=Dict[str, Any])
async def update_widget_config(
    widget_id: str,
    config: Dict[str, Any],
    api_key: str = Depends(verify_api_key)
):
    """
    Update an existing widget configuration
    """
    # Convert complex objects to JSON strings for storage
    if "theme" in config and not isinstance(config["theme"], str):
        config["theme"] = json.dumps(config["theme"])
    
    if "quick_replies" in config and not isinstance(config["quick_replies"], str):
        config["quick_replies"] = json.dumps(config["quick_replies"])
    
    # Update in Supabase
    response = supabase.get_client().table("widget_configs")\
        .update(config)\
        .eq("id", widget_id)\
        .execute()
    
    if not response.data or len(response.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Widget configuration not found for ID {widget_id}"
        )
    
    updated_config = response.data[0]
    
    # Parse theme and other JSON fields for response
    if "theme" in updated_config and isinstance(updated_config["theme"], str):
        updated_config["theme"] = json.loads(updated_config["theme"])
    
    if "quick_replies" in updated_config and isinstance(updated_config["quick_replies"], str):
        updated_config["quick_replies"] = json.loads(updated_config["quick_replies"])
    
    return updated_config

@router.get("/snippet/{widget_id}", response_model=Dict[str, Any])
async def get_widget_snippet(
    widget_id: str,
    api_key: str = Depends(verify_api_key)
):
    """
    Get the JavaScript snippet for embedding the widget
    """
    # Get the widget configuration
    response = supabase.get_client().table("widget_configs")\
        .select("*")\
        .eq("id", widget_id)\
        .execute()
    
    if not response.data or len(response.data) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Widget configuration not found for ID {widget_id}"
        )
    
    config = response.data[0]
    
    # Generate the snippet
    snippet = f"""
<!-- NoForm.ai Clone Widget -->
<div id="noform-ai-clone-widget"></div>
<script src="https://cdn.example.com/noform-ai-clone-widget.js"></script>
<script>
  window.addEventListener('DOMContentLoaded', function() {{
    NoFormAICloneWidget.initChatbot(
      document.getElementById('noform-ai-clone-widget'),
      {{
        apiKey: "{api_key}",
        apiBaseUrl: "https://api.example.com",
        widgetId: "{widget_id}"
      }}
    );
  }});
</script>
<!-- End NoForm.ai Clone Widget -->
    """.strip()
    
    return {
        "widget_id": widget_id,
        "snippet": snippet
    }
