"""
Redis-based session storage service.
"""
import json
import redis
from typing import Optional
from src.models.session import SessionState
from src.config import settings
import logging

logger = logging.getLogger(__name__)


class SessionService:
    """Service for managing session state in Redis."""
    
    def __init__(self, redis_url: Optional[str] = None):
        """
        Initialize session service.
        
        Args:
            redis_url: Redis connection URL (defaults to settings.redis_url)
        """
        self.redis_url = redis_url or settings.redis_url
        self.ttl = settings.session_ttl
        self._client: Optional[redis.Redis] = None
    
    @property
    def client(self) -> redis.Redis:
        """Get or create Redis client."""
        if self._client is None:
            self._client = redis.from_url(
                self.redis_url,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
        return self._client
    
    def _get_key(self, session_id: str) -> str:
        """
        Get Redis key for session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Redis key in format session:{session_id}
        """
        return f"session:{session_id}"
    
    async def get_session(self, session_id: str) -> Optional[SessionState]:
        """
        Retrieve session from Redis.
        
        Args:
            session_id: Session identifier
            
        Returns:
            SessionState if found, None otherwise
        """
        try:
            key = self._get_key(session_id)
            data = self.client.get(key)
            
            if data is None:
                logger.debug(f"Session not found: {session_id}")
                return None
            
            # Parse JSON and create SessionState
            session_dict = json.loads(data)
            return SessionState(**session_dict)
            
        except redis.RedisError as e:
            logger.error(f"Redis error getting session {session_id}: {e}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error for session {session_id}: {e}")
            raise
    
    async def save_session(self, session: SessionState) -> None:
        """
        Save session to Redis with TTL refresh.
        
        Args:
            session: SessionState to save
        """
        try:
            key = self._get_key(session.session_id)
            
            # Serialize to JSON
            data = session.model_dump_json()
            
            # Save with TTL
            self.client.setex(key, self.ttl, data)
            
            logger.debug(f"Session saved: {session.session_id} (TTL: {self.ttl}s)")
            
        except redis.RedisError as e:
            logger.error(f"Redis error saving session {session.session_id}: {e}")
            raise
    
    async def delete_session(self, session_id: str) -> bool:
        """
        Delete session from Redis.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if session was deleted, False if not found
        """
        try:
            key = self._get_key(session_id)
            result = self.client.delete(key)
            
            if result > 0:
                logger.info(f"Session deleted: {session_id}")
                return True
            else:
                logger.debug(f"Session not found for deletion: {session_id}")
                return False
                
        except redis.RedisError as e:
            logger.error(f"Redis error deleting session {session_id}: {e}")
            raise
    
    async def session_exists(self, session_id: str) -> bool:
        """
        Check if session exists in Redis.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if session exists, False otherwise
        """
        try:
            key = self._get_key(session_id)
            return self.client.exists(key) > 0
        except redis.RedisError as e:
            logger.error(f"Redis error checking session {session_id}: {e}")
            raise
    
    def health_check(self) -> bool:
        """
        Check Redis connection health.
        
        Returns:
            True if Redis is healthy, False otherwise
        """
        try:
            self.client.ping()
            return True
        except redis.RedisError:
            return False
    
    def close(self) -> None:
        """Close Redis connection."""
        if self._client is not None:
            self._client.close()
            self._client = None


# Global session service instance
session_service = SessionService()

