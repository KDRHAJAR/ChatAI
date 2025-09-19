from openai import OpenAI
import anthropic
from typing import List, Dict, Optional
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        self.openai_client = None
        self.anthropic_client = None
        
        if settings.OPENAI_API_KEY:
            try:
                self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
                self.primary_provider = "openai"
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI: {e}")
        
        if settings.ANTHROPIC_API_KEY and not self.openai_client:
            try:
                self.anthropic_client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
                self.primary_provider = "anthropic"
            except Exception as e:
                logger.error(f"Failed to initialize Anthropic: {e}")
        
        if not self.openai_client and not self.anthropic_client:
            logger.warning("No LLM provider available")
    
    def _format_context_prompt(self, query: str, retrieved_chunks: List[Dict]) -> str:
        if not retrieved_chunks:
            return f"""You are a helpful assistant. Please answer the following question:

Question: {query}

Note: I don't have any specific documents to reference for this question."""
        
        context_parts = []
        for i, chunk in enumerate(retrieved_chunks, 1):
            context_parts.append(f"[Source {i} - Score: {chunk.get('score', 'N/A'):.3f}]")
            context_parts.append(f"Content: {chunk['content']}")
            context_parts.append("")
        
        context = "\n".join(context_parts)
        
        return f"""You are a helpful assistant that answers questions based on provided context. Use the context below to answer the question.

Context from documents:
{context}

Question: {query}

Instructions:
1. Base your answer primarily on the provided context
2. If you reference information, mention which source(s) you're using
3. Be concise but thorough
4. Include source references like [Source 1], [Source 2] when needed

Answer:"""
    
    async def generate_answer(self, query: str, retrieved_chunks: List[Dict], conversation_history: Optional[List[Dict]] = None) -> Dict[str, any]:
        if not self.openai_client and not self.anthropic_client:
            return {"answer": "No LLM service available", "provider": "none"}
        
        try:
            prompt = self._format_context_prompt(query, retrieved_chunks)
            
            if self.primary_provider == "openai" and self.openai_client:
                return await self._generate_openai_answer(prompt, conversation_history)
            elif self.primary_provider == "anthropic" and self.anthropic_client:
                return await self._generate_anthropic_answer(prompt, conversation_history)
            
        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            return {"answer": "Error generating response", "provider": "error"}
    
    async def _generate_openai_answer(self, prompt: str, conversation_history: Optional[List[Dict]] = None) -> Dict[str, any]:
        messages = []
        
        if conversation_history:
            for msg in conversation_history[-6:]:
                messages.append({"role": msg["role"], "content": msg["content"]})
        
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                max_tokens=1500,
                temperature=0.1
            )
            
            return {
                "answer": response.choices[0].message.content,
                "provider": "openai",
                "model": "gpt-4o-mini"
            }
            
        except Exception as e:
            logger.error(f"Error calling OpenAI API: {e}")
            raise
    
    async def _generate_anthropic_answer(self, prompt: str, conversation_history: Optional[List[Dict]] = None) -> Dict[str, any]:
        full_prompt = prompt
        if conversation_history:
            history_text = "\n".join([f"{msg['role'].title()}: {msg['content']}" for msg in conversation_history[-6:]])
            full_prompt = f"Previous conversation:\n{history_text}\n\n{prompt}"
        
        try:
            response = self.anthropic_client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=1500,
                temperature=0.1,
                messages=[{"role": "user", "content": full_prompt}]
            )
            
            return {
                "answer": response.content[0].text,
                "provider": "anthropic",
                "model": "claude-3-sonnet-20240229"
            }
            
        except Exception as e:
            logger.error(f"Error calling Anthropic API: {e}")
            raise

# Global instance
llm_service = LLMService()
