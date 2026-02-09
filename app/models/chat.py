from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime

class Message(BaseModel):
    """Chat message model"""
    role: str = Field(..., description="Role of the message sender (user or assistant)")
    content: str = Field(..., description="Content of the message")
    timestamp: Optional[datetime] = Field(default_factory=datetime.utcnow, description="Timestamp of the message")

class ChatRequest(BaseModel):
    """Chat request model"""
    message: str = Field(..., description="User message")
    session_id: Optional[str] = Field(None, description="Session ID for continuing a conversation")
    page_url: Optional[str] = Field(None, description="URL of the page where the chat is happening")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata for the chat")

class ChatResponse(BaseModel):
    """Chat response model"""
    answer: str = Field(..., description="Assistant's response")
    session_id: str = Field(..., description="Session ID for the conversation")
    sources: Optional[List[str]] = Field(None, description="Sources used for the response")
    quick_replies: Optional[List[str]] = Field(None, description="Suggested quick replies")

class ChatHistory(BaseModel):
    """Chat history model"""
    session_id: str = Field(..., description="Session ID for the conversation")
    messages: List[Message] = Field(..., description="List of messages in the conversation")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata for the chat session")
