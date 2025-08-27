"""
LangChain chatbot service implementation.
"""
import os
import uuid
from typing import List, Optional, Tuple
from datetime import datetime
import time

from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferWindowMemory
from langchain.schema import BaseMessage, HumanMessage, AIMessage
from langchain.chains import ConversationChain
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder

from app.config import settings, logger


class LangChainChatBot:
    """LangChain-powered chatbot service."""
    
    def __init__(self):
        """Initialize the chatbot with OpenAI GPT model."""
        self.last_request_time = 0
        self.min_request_interval = 20  # 20 seconds between requests for free tier
        self.request_count = 0

        # Initialize OpenAI LLM
        self.llm = ChatOpenAI(
            temperature=0.7,
            model_name="gpt-3.5-turbo",  # or "gpt-4" if you have access
            openai_api_key=settings.OPENAI_API_KEY
        )
        
        # Create conversation memory (keeps last 10 exchanges)
        self.memory = ConversationBufferWindowMemory(
            k=10,
            return_messages=True,
            memory_key="chat_history"
        )
        
        # Create conversation prompt template
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful AI assistant. You provide clear, concise, and friendly responses. 
            If you don't know something, you'll honestly say so. Keep your responses conversational and helpful."""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}")
        ])
        
        # Create conversation chain
        self.conversation = ConversationChain(
            llm=self.llm,
            memory=self.memory,
            prompt=self.prompt,
            verbose=True  # Set to False in production
        )
        
        # Store for multiple sessions
        self.sessions = {}
    
    def create_session(self, session_id: Optional[str] = None) -> str:
        """Create a new chat session."""
        if session_id is None:
            session_id = str(uuid.uuid4())
        
        # Create new memory for this session
        session_memory = ConversationBufferWindowMemory(
            k=10,
            return_messages=True,
            memory_key="chat_history"
        )
        
        # Create conversation chain for this session
        session_conversation = ConversationChain(
            llm=self.llm,
            memory=session_memory,
            prompt=self.prompt,
            verbose=True
        )
        
        self.sessions[session_id] = {
            'conversation': session_conversation,
            'created_at': datetime.now(),
            'message_count': 0
        }
        
        return session_id
    
    def get_or_create_session(self, session_id: Optional[str] = None) -> str:
        """Get existing session or create new one."""
        if session_id is None or session_id not in self.sessions:
            return self.create_session(session_id)
        return session_id
    
    def chat(self, message: str, session_id: Optional[str] = None) -> Tuple[str, str, int]:
        """
        Process a chat message and return response.
        
        Args:
            message: User message
            session_id: Optional session ID
            
        Returns:
            Tuple of (response, session_id, estimated_tokens)
        """
        try:
            # Get or create session
            session_id = self.get_or_create_session(session_id)
            
            # Get session conversation
            conversation = self.sessions[session_id]['conversation']
            
            # Generate response
            max_attempts = 3
            for attempt in range(max_attempts):
                try:
                    logger.info(f"🤖 Generating response (attempt {attempt + 1}/{max_attempts})...")
                    response = conversation.predict(input=message)
                    logger.info(f"✅ Response generated successfully!")
                    break
                    
                except Exception as e:
                    error_str = str(e).lower()
                    
                    if "429" in str(e) or "rate limit" in error_str or "quota" in error_str:
                        if attempt < max_attempts - 1:
                            wait_time = (attempt + 1) * 30  # 30, 60, 90 seconds
                            logger.info(f"⏳ Rate limit hit. Waiting {wait_time} seconds... (attempt {attempt + 1})")
                            time.sleep(wait_time)
                            continue
                        else:
                            # Last attempt failed, return helpful error
                            return (
                                "I'm currently experiencing high demand. Please try again in a few minutes. "
                                "Your message was: " + message[:100] + ("..." if len(message) > 100 else ""),
                                session_id,
                                50  # Estimated tokens for error response
                            )
                    
                    elif "insufficient_quota" in error_str:
                        return (
                            "I'm temporarily unavailable due to API limits. Please try again later or "
                            "contact support if this persists.",
                            session_id,
                            30
                        )
                    
                    else:
                        # Some other error, re-raise
                        raise e
            
            # Update message count
            self.sessions[session_id]['message_count'] += 1
            
            # Estimate token usage (rough approximation)
            estimated_tokens = self._estimate_tokens(message, response)
            
            return response, session_id, estimated_tokens
            
        except Exception as e:
            raise Exception(f"Error generating response: {str(e)}")
    
    def get_session_history(self, session_id: str) -> List[BaseMessage]:
        """Get conversation history for a session."""
        if session_id not in self.sessions:
            return []
        
        memory = self.sessions[session_id]['conversation'].memory
        return memory.chat_memory.messages
    
    def clear_session(self, session_id: str) -> bool:
        """Clear a specific session."""
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False
    
    def _estimate_tokens(self, user_message: str, assistant_response: str) -> int:
        """Rough estimation of tokens used."""
        # Very rough approximation: ~4 characters per token
        total_chars = len(user_message) + len(assistant_response)
        return total_chars // 4
    def _enforce_rate_limit(self):
        """Enforce rate limiting between requests."""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        
        if time_since_last_request < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last_request
            print(f"🕒 Rate limiting: waiting {sleep_time:.1f} seconds before next request...")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
        self.request_count += 1
        print(f"📡 Making OpenAI request #{self.request_count}")




# Factory function to create chatbot based on configuration
def create_chatbot() -> LangChainChatBot:
    """Create and return configured chatbot instance."""
    
    return LangChainChatBot()