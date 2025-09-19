from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
import json
import logging

from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.db.models import User, ChatSession, ChatMessage, Document
from app.services.embedding import embedding_service
from app.services.vector_store import vector_store
from app.services.llm import llm_service
from app.services.cache import cache_service

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/")
async def chat(
    request: dict,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    message = request.get("message", "").strip()
    session_id = request.get("session_id")
    
    if not message:
        raise HTTPException(status_code=400, detail="Message is required")
    
    try:
        # Check cache first
        cached_result = cache_service.get_cached_query_result(str(current_user.id), message)
        
        if cached_result:
            return {
                "answer": cached_result["answer"],
                "session_id": session_id or "",
                "sources": cached_result.get("sources", []),
                "cached": True
            }
        
        # Get or create chat session
        if session_id:
            session = db.query(ChatSession).filter(
                ChatSession.id == session_id,
                ChatSession.user_id == current_user.id
            ).first()
        else:
            session = None
            
        if not session:
            session = ChatSession(
                user_id=current_user.id,
                title=message[:50] + "..." if len(message) > 50 else message
            )
            db.add(session)
            db.commit()
            db.refresh(session)
        
        # Generate query embedding
        query_embedding = await embedding_service.generate_single_embedding(message)
        
        # Search for similar chunks
        similar_chunks = []
        if query_embedding:
            similar_chunks = vector_store.search_similar_chunks(
                query_embedding=query_embedding,
                user_id=str(current_user.id),
                limit=5,
                score_threshold=0.7
            )
        
        # Enhance chunks with document metadata
        enhanced_chunks = []
        for chunk in similar_chunks:
            document = db.query(Document).filter(Document.id == chunk["document_id"]).first()
            enhanced_chunk = chunk.copy()
            if document:
                enhanced_chunk["document_title"] = document.title
                enhanced_chunk["document_filename"] = document.filename
            enhanced_chunks.append(enhanced_chunk)
        
        # Generate answer using LLM
        llm_response = await llm_service.generate_answer(
            query=message,
            retrieved_chunks=enhanced_chunks,
            conversation_history=[]
        )
        
        answer = llm_response.get("answer", "Sorry, I couldn't generate a response.")
        
        # Save messages to database
        user_msg = ChatMessage(
            session_id=session.id,
            role="user",
            content=message
        )
        db.add(user_msg)
        
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=answer,
            retrieved_chunks=json.dumps([chunk.get("point_id", "") for chunk in enhanced_chunks]) if enhanced_chunks else None,
            similarity_scores=json.dumps([chunk.get("score", 0.0) for chunk in enhanced_chunks]) if enhanced_chunks else None
        )
        db.add(assistant_msg)
        db.commit()
        
        # Prepare sources for response
        sources = [
            {
                "document_id": chunk["document_id"],
                "document_title": chunk.get("document_title", "Unknown"),
                "content": chunk["content"][:200] + "..." if len(chunk["content"]) > 200 else chunk["content"],
                "score": round(chunk["score"], 3),
                "chunk_index": chunk["chunk_index"]
            }
            for chunk in enhanced_chunks
        ]
        
        # Cache the result
        cache_result = {
            "answer": answer,
            "sources": sources
        }
        cache_service.cache_query_result(str(current_user.id), message, cache_result)
        
        return {
            "answer": answer,
            "session_id": str(session.id),
            "sources": sources,
            "cached": False
        }
        
    except Exception as e:
        logger.error(f"Error processing chat request: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")

@router.get("/sessions")
def list_chat_sessions(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id
    ).order_by(ChatSession.updated_at.desc()).limit(20).all()
    
    return [
        {
            "id": str(session.id),
            "title": session.title,
            "created_at": session.created_at.isoformat(),
        }
        for session in sessions
    ]

@router.get("/sessions/{session_id}")
def get_chat_session(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session.id
    ).order_by(ChatMessage.created_at.asc()).all()
    
    return {
        "session": {
            "id": str(session.id),
            "title": session.title,
            "created_at": session.created_at.isoformat()
        },
        "messages": [
            {
                "id": str(msg.id),
                "role": msg.role,
                "content": msg.content,
                "created_at": msg.created_at.isoformat()
            }
            for msg in messages
        ]
    }

@router.get("/health")
async def chat_health():
    return {
        "status": "healthy",
        "services": {
            "embedding": embedding_service.client is not None,
            "vector_store": vector_store.client is not None,
            "llm": llm_service.openai_client is not None or llm_service.anthropic_client is not None,
            "cache": cache_service.redis_client is not None
        }
    }
