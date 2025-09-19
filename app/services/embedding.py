from openai import OpenAI
from typing import List
import logging
import asyncio
from app.core.config import settings

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self):
        self.client = None
        if settings.OPENAI_API_KEY:
            try:
                self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
                self.model = settings.EMBEDDING_MODEL
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        if not self.client or not texts:
            return []
        
        try:
            batch_size = 100
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                response = self.client.embeddings.create(
                    model=self.model,
                    input=batch
                )
                
                batch_embeddings = [embedding.embedding for embedding in response.data]
                all_embeddings.extend(batch_embeddings)
                
                if i + batch_size < len(texts):
                    await asyncio.sleep(0.1)
            
            return all_embeddings
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            return []
    
    async def generate_single_embedding(self, text: str) -> List[float]:
        embeddings = await self.generate_embeddings([text])
        return embeddings[0] if embeddings else []
    
    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[dict]:
        if len(text) <= chunk_size:
            return [{
                "content": text,
                "start_char": 0,
                "end_char": len(text),
                "chunk_index": 0
            }]
        
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(text):
            end = min(start + chunk_size, len(text))
            
            if end < len(text):
                # Try to find good breaking point
                last_para = text.rfind('\n\n', start, end)
                if last_para > start + chunk_size // 2:
                    end = last_para + 2
                else:
                    last_sentence = text.rfind('.', start, end)
                    if last_sentence > start + chunk_size // 2:
                        end = last_sentence + 1
                    elif end < len(text):
                        last_space = text.rfind(' ', start, end)
                        if last_space > start:
                            end = last_space
            
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    "content": chunk_text,
                    "start_char": start,
                    "end_char": end,
                    "chunk_index": chunk_index
                })
                chunk_index += 1
            
            start = max(start + 1, end - overlap)
            if start >= end:
                break
        
        return chunks

# Global instance
embedding_service = EmbeddingService()
