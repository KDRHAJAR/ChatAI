from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from typing import List, Dict, Optional
import uuid
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

class VectorStoreService:
    def __init__(self):
        try:
            self.client = QdrantClient(url=settings.QDRANT_URL)
            self.collection_name = settings.QDRANT_COLLECTION_NAME
            self._ensure_collection_exists()
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            self.client = None
    
    def _ensure_collection_exists(self):
        if not self.client:
            return
            
        try:
            collections = self.client.get_collections().collections
            collection_names = [col.name for col in collections]
            
            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=settings.EMBEDDING_DIMENSION,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"Created collection: {self.collection_name}")
        except Exception as e:
            logger.error(f"Error ensuring collection exists: {e}")
    
    def add_document_chunks(self, chunks: List[Dict], embeddings: List[List[float]], document_id: str, user_id: str) -> List[str]:
        if not self.client or len(chunks) != len(embeddings):
            return []
        
        points = []
        point_ids = []
        
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point_id = str(uuid.uuid4())
            point_ids.append(point_id)
            
            points.append(
                PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        "document_id": document_id,
                        "user_id": user_id,
                        "chunk_index": i,
                        "content": chunk["content"],
                        "start_char": chunk.get("start_char", 0),
                        "end_char": chunk.get("end_char", len(chunk["content"])),
                        "metadata": chunk.get("metadata", {})
                    }
                )
            )
        
        try:
            self.client.upsert(collection_name=self.collection_name, points=points)
            logger.info(f"Added {len(points)} chunks for document {document_id}")
            return point_ids
        except Exception as e:
            logger.error(f"Error adding chunks to vector store: {e}")
            return []
    
    def search_similar_chunks(self, query_embedding: List[float], user_id: str, limit: int = 5, score_threshold: float = 0.7) -> List[Dict]:
        if not self.client:
            return []
        
        try:
            search_result = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                query_filter=Filter(
                    must=[FieldCondition(key="user_id", match=MatchValue(value=user_id))]
                ),
                limit=limit,
                score_threshold=score_threshold,
                with_payload=True,
                with_vectors=False
            )
            
            results = []
            for scored_point in search_result:
                result = {
                    "point_id": scored_point.id,
                    "score": scored_point.score,
                    "document_id": scored_point.payload["document_id"],
                    "content": scored_point.payload["content"],
                    "chunk_index": scored_point.payload["chunk_index"],
                    "start_char": scored_point.payload.get("start_char", 0),
                    "end_char": scored_point.payload.get("end_char", 0),
                    "metadata": scored_point.payload.get("metadata", {})
                }
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching vector store: {e}")
            return []

# Global instance
vector_store = VectorStoreService()
