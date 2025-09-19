import redis
import json
import hashlib
import logging
from typing import Any, Optional, List, Dict
from app.core.config import settings

logger = logging.getLogger(__name__)

class CacheService:
    def __init__(self):
        try:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            self.redis_client.ping()
            logger.info("Connected to Redis cache")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.redis_client = None
    
    def _generate_cache_key(self, prefix: str, data: Dict) -> str:
        data_str = json.dumps(data, sort_keys=True)
        hash_obj = hashlib.md5(data_str.encode())
        return f"{prefix}:{hash_obj.hexdigest()}"
    
    def get(self, key: str) -> Optional[Any]:
        if not self.redis_client:
            return None
        
        try:
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Error getting from cache: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: int = None) -> bool:
        if not self.redis_client:
            return False
        
        try:
            ttl = ttl or settings.CACHE_TTL
            serialized_value = json.dumps(value, default=str)
            self.redis_client.setex(key, ttl, serialized_value)
            return True
        except Exception as e:
            logger.error(f"Error setting cache: {e}")
            return False
    
    def cache_query_result(self, user_id: str, query: str, result: Dict, ttl: int = None) -> bool:
        cache_data = {"user_id": user_id, "query": query.lower().strip()}
        key = self._generate_cache_key("query", cache_data)
        return self.set(key, result, ttl)
    
    def get_cached_query_result(self, user_id: str, query: str) -> Optional[Dict]:
        cache_data = {"user_id": user_id, "query": query.lower().strip()}
        key = self._generate_cache_key("query", cache_data)
        return self.get(key)

# Global instance
cache_service = CacheService()
