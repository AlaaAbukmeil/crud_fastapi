"""
Chatbot API endpoints.
"""
import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.chatbot import ChatSession, ChatMessage
from app.models.chatbot import (
    ChatMessageCreate,
    ChatResponse,
    ChatHistoryResponse,
    ChatSessionResponse,
    ChatMessageResponse,
    ErrorResponse
)
from app.core.langchain import create_chatbot
from app.schemas.user import User
from app.api.deps import get_db, get_current_active_user

router = APIRouter()

try:
    chatbot_service = create_chatbot()
    print("Chatbot service initialized successfully")
except Exception as e:
    print(f"Warning: Could not initialize chatbot service: {e}")
    chatbot_service = None


@router.post("/chat", response_model=ChatResponse)
async def chat_with_bot(
    chat_request: ChatMessageCreate,
    db: Session = Depends(get_db),
    # current_user: User = Depends(get_current_active_user)
):
    """
    Send a message to the chatbot and get a response.
    """
    if not chatbot_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chatbot service is not available. Please check your configuration."
        )
    
    try:
        # Generate response using LangChain
        response, session_id, tokens_used = chatbot_service.chat(
            message=chat_request.message,
            session_id=chat_request.session_id
        )
        
        # Save or update chat session in database
        db_session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not db_session:
            # Create new session
            db_session = ChatSession(
                session_id=session_id,
                title=chat_request.message[:50] + "..." if len(chat_request.message) > 50 else chat_request.message
            )
            db.add(db_session)
        else:
            # Update existing session
            db_session.updated_at = datetime.now()
        
        # Save user message
        user_message = ChatMessage(
            session_id=session_id,
            role="user",
            content=chat_request.message,
            tokens_used=tokens_used // 2  # Rough split
        )
        db.add(user_message)
        
        # Save bot response
        bot_message = ChatMessage(
            session_id=session_id,
            role="assistant",
            content=response,
            tokens_used=tokens_used // 2
        )
        db.add(bot_message)
        
        db.commit()
        
        return ChatResponse(
            session_id=session_id,
            response=response,
            timestamp=datetime.now(),
            tokens_used=tokens_used
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing chat request: {str(e)}"
        )


@router.get("/sessions", response_model=List[ChatSessionResponse])
async def get_chat_sessions(
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get list of chat sessions.
    """
    try:
        sessions = db.query(ChatSession).filter(
            ChatSession.is_active == True
        ).order_by(ChatSession.updated_at.desc()).offset(offset).limit(limit).all()
        
        result = []
        for session in sessions:
            message_count = db.query(ChatMessage).filter(
                ChatMessage.session_id == session.session_id
            ).count()
            
            result.append(ChatSessionResponse(
                session_id=session.session_id,
                title=session.title,
                created_at=session.created_at,
                message_count=message_count
            ))
        
        return result
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving chat sessions: {str(e)}"
        )


@router.get("/sessions/{session_id}/history", response_model=ChatHistoryResponse)
async def get_chat_history(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get chat history for a specific session.
    """
    try:
        # Check if session exists
        session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )
        
        # Get messages
        messages = db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id
        ).order_by(ChatMessage.timestamp.asc()).all()
        
        message_responses = [
            ChatMessageResponse(
                role=msg.role,
                content=msg.content,
                timestamp=msg.timestamp
            ) for msg in messages
        ]
        
        return ChatHistoryResponse(
            session_id=session_id,
            messages=message_responses
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving chat history: {str(e)}"
        )


@router.delete("/sessions/{session_id}")
async def delete_chat_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete a chat session and its messages.
    """
    try:
        # Check if session exists
        session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )
        
        # Delete messages first (due to foreign key constraints)
        db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id
        ).delete()
        
        # Mark session as inactive (soft delete)
        session.is_active = False
        
        # Clear from chatbot service memory if exists
        if chatbot_service:
            chatbot_service.clear_session(session_id)
        
        db.commit()
        
        return {"message": "Chat session deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting chat session: {str(e)}"
        )


@router.post("/sessions/{session_id}/clear")
async def clear_chat_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Clear chat history for a session (keep session, remove messages).
    """
    try:
        # Check if session exists
        session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )
        
        # Delete all messages for this session
        db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id
        ).delete()
        
        # Clear from chatbot service memory
        if chatbot_service:
            chatbot_service.clear_session(session_id)
            # Recreate session in memory
            chatbot_service.create_session(session_id)
        
        db.commit()
        
        return {"message": "Chat session cleared successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error clearing chat session: {str(e)}"
        )


@router.get("/health")
async def chatbot_health():
    """
    Check chatbot service health.
    """
    if not chatbot_service:
        return {
            "status": "unhealthy",
            "message": "Chatbot service not initialized",
            "timestamp": datetime.now()
        }
    
    return {
        "status": "healthy",
        "message": "Chatbot service is running",
        "active_sessions": len(getattr(chatbot_service, 'sessions', {})),
        "timestamp": datetime.now()
    }