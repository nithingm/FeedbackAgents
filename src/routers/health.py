"""
Health check router for Turn Engine.
"""
from fastapi import APIRouter
from datetime import datetime
from src.models.responses import HealthResponse
from src.services.session_service import session_service

router = APIRouter()


@router.get("/healthz", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Health status including Redis connection
    """
    # Check Redis connection
    redis_healthy = session_service.health_check()
    
    # Determine overall status
    status = "healthy" if redis_healthy else "unhealthy"
    
    return HealthResponse(
        status=status,
        redis=redis_healthy,
        timestamp=datetime.utcnow().isoformat() + "Z"
    )

