"""
Chatbot Pydantic schemas for request/response validation.
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ChatMessageCreate(BaseModel):
    """Schema for creating a chat message."""
    message: str = Field(..., min_length=1, max_length=10000, description="User message")
    session_id: Optional[str] = Field(None, description="Optional session ID to continue conversation")


class ChatMessageResponse(BaseModel):
    """Schema for chat message response."""
    role: str = Field(..., description="Message role (user/assistant)")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(..., description="Message timestamp")


class ChatResponse(BaseModel):
    """Schema for complete chat response."""
    session_id: str = Field(..., description="Chat session ID")
    response: str = Field(..., description="Chatbot response")
    timestamp: datetime = Field(..., description="Response timestamp")
    tokens_used: Optional[int] = Field(None, description="Number of tokens used")


class ChatSessionResponse(BaseModel):
    """Schema for chat session information."""
    session_id: str = Field(..., description="Session ID")
    title: Optional[str] = Field(None, description="Session title")
    created_at: datetime = Field(..., description="Session creation time")
    message_count: int = Field(..., description="Number of messages in session")


class ChatHistoryResponse(BaseModel):
    """Schema for chat history response."""
    session_id: str = Field(..., description="Session ID")
    messages: List[ChatMessageResponse] = Field(..., description="List of messages")
    
    
class ErrorResponse(BaseModel):
    """Schema for error responses."""
    error: str = Field(..., description="Error message")
    details: Optional[str] = Field(None, description="Error details")