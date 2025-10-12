"""
API key authentication middleware for Turn Engine.
"""
from fastapi import Request, HTTPException, status
from fastapi.security import APIKeyHeader
from src.config import settings
import logging

logger = logging.getLogger(__name__)

# API key header scheme
api_key_header = APIKeyHeader(name="X-Api-Key", auto_error=False)


async def verify_api_key(request: Request, api_key: str = None) -> str:
    """
    Verify API key from X-Api-Key header.
    
    Args:
        request: FastAPI request
        api_key: API key from header
        
    Returns:
        API key if valid
        
    Raises:
        HTTPException: 401 if API key is missing or invalid
    """
    # Get API key from header
    if api_key is None:
        api_key = request.headers.get("X-Api-Key")
    
    # Check if API key is missing
    if not api_key:
        logger.warning(f"Missing API key for {request.url.path}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-Api-Key header"
        )
    
    # Validate API key
    if api_key != settings.turn_api_key:
        logger.warning(f"Invalid API key for {request.url.path}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    return api_key

