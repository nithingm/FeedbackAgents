"""
Turn processing router for Turn Engine.
"""
import time
from fastapi import APIRouter, Depends, HTTPException, status
from src.models.requests import TurnRequest
from src.models.responses import TurnResponse, SessionResponse
from src.services.turn_service import turn_service, SessionCustomerConflict
from src.services.llm_service import LLMServiceError, LLMResponseError
from src.services.session_service import session_service
from src.middleware.auth import verify_api_key
from src.utils.logging import log_request, log_response, log_error
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/turn", response_model=TurnResponse, tags=["Turn"],
             responses={409: {"description": "Session conflict. Start a new session."}})
async def process_turn(
    request: TurnRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    Process a conversational turn.
    
    Args:
        request: Turn request with session_id, customer_id, user_message, etc.
        api_key: Validated API key from header
        
    Returns:
        Turn response with assistant_text, coverage, actions, and done flag
        
    Raises:
        400: Validation errors
        401: Missing/invalid API key
        422: LLM output invalid after retry
        502: Provider rejected the request
        503: Provider unavailable after retry
        500: Internal server error
    """
    start_time = time.time()
    
    try:
        # Log request
        log_request(
            session_id=request.session_id,
            customer_id=request.customer_id,
            mode=request.mode,
            user_message_length=len(request.user_message)
        )
        
        # Process turn
        response = await turn_service.process_turn(request)
        
        # Calculate latency
        latency_ms = (time.time() - start_time) * 1000
        
        # Log response
        log_response(
            session_id=request.session_id,
            customer_id=request.customer_id,
            done=response.done,
            actions=response.actions,
            latency_ms=latency_ms,
            turns=len((await session_service.get_session(request.session_id)).history) if await session_service.session_exists(request.session_id) else 0
        )
        
        return response
        
    except SessionCustomerConflict:
        raise HTTPException(status_code=409, detail="Session conflict. Start a new session.") from None
    except LLMServiceError as e:
        temporary = e.reason == "provider_unavailable"
        raise HTTPException(
            status_code=503 if temporary else 502,
            detail="Model temporarily unavailable" if temporary else "Model request failed",
        ) from None
    except LLMResponseError as e:
        # LLM validation error
        log_error(
            error_type="llm_validation_error",
            error_message=str(e),
            session_id=request.session_id,
            customer_id=request.customer_id
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid model response"
        ) from None
    except Exception as e:
        # Internal server error
        log_error(
            error_type="internal_error",
            error_message=str(e),
            session_id=request.session_id,
            customer_id=request.customer_id
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/session/{session_id}", response_model=SessionResponse, tags=["Session"])
async def get_session(
    session_id: str,
    api_key: str = Depends(verify_api_key)
):
    """
    Get session state.
    
    Args:
        session_id: Session identifier
        api_key: Validated API key from header
        
    Returns:
        Complete session state
        
    Raises:
        401: Missing/invalid API key
        404: Session not found
        500: Internal server error
    """
    try:
        # Get session
        session = await session_service.get_session(session_id)
        
        if session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session not found: {session_id}"
            )
        
        # Convert history to dict list
        history = [turn.model_dump() for turn in session.history]
        
        return SessionResponse(
            session_id=session.session_id,
            customer_id=session.customer_id,
            coverage=session.coverage,
            history=history,
            started_at=session.started_at,
            updated_at=session.updated_at,
            actions=session.actions,
            done=session.done
        )
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(
            error_type="internal_error",
            error_message=str(e),
            session_id=session_id
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/session/{session_id}", tags=["Session"])
async def delete_session(
    session_id: str,
    api_key: str = Depends(verify_api_key)
):
    """
    Delete session.
    
    Args:
        session_id: Session identifier
        api_key: Validated API key from header
        
    Returns:
        Success message
        
    Raises:
        401: Missing/invalid API key
        404: Session not found
        500: Internal server error
    """
    try:
        # Delete session
        deleted = await session_service.delete_session(session_id)
        
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session not found: {session_id}"
            )
        
        return {"message": f"Session deleted: {session_id}"}
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(
            error_type="internal_error",
            error_message=str(e),
            session_id=session_id
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

