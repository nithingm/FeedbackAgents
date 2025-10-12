"""
Turn Engine - Stateless HTTP API for ACME's Dynamic Feedback Assistant.
"""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
from src.routers import turn, health
from src.utils.logging import setup_logging, log_error
from src.config import settings
import logging

# Setup logging
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    """
    # Startup
    logger.info(f"Starting Turn Engine (Environment: {settings.environment})")
    logger.info(f"Model: {settings.model}, Temperature: {settings.temperature}")
    logger.info(f"Redis: {settings.redis_url}")
    logger.info(f"Session TTL: {settings.session_ttl}s")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Turn Engine")


# Create FastAPI app
app = FastAPI(
    title="Turn Engine",
    description="Stateless HTTP API for ACME's Dynamic Feedback Assistant",
    version="1.0.0",
    lifespan=lifespan
)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handle validation errors with clear field messages.
    """
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"])
        message = error["msg"]
        errors.append({"field": field, "message": message})
    
    log_error(
        error_type="validation_error",
        error_message="Request validation failed",
        errors=errors
    )
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "detail": "Validation error",
            "errors": errors
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    Handle unexpected exceptions.
    """
    log_error(
        error_type="unexpected_error",
        error_message=str(exc),
        path=str(request.url)
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error"
        }
    )


# Include routers
app.include_router(health.router)
app.include_router(turn.router)


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint with API information.
    """
    return {
        "name": "Turn Engine",
        "version": "1.0.0",
        "description": "Stateless HTTP API for ACME's Dynamic Feedback Assistant",
        "endpoints": {
            "health": "/healthz",
            "turn": "/turn",
            "session": "/session/{session_id}"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "development"
    )

