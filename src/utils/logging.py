"""
Structured JSON logging for Turn Engine.
"""
import logging
import sys
from pythonjsonlogger import jsonlogger
from typing import Optional, Dict, Any
from datetime import datetime
import uuid


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter with additional fields."""
    
    def add_fields(self, log_record: Dict[str, Any], record: logging.LogRecord, message_dict: Dict[str, Any]) -> None:
        """Add custom fields to log record."""
        super().add_fields(log_record, record, message_dict)
        
        # Add timestamp
        log_record['timestamp'] = datetime.utcnow().isoformat() + 'Z'
        
        # Add level
        log_record['level'] = record.levelname
        
        # Add logger name
        log_record['logger'] = record.name


def setup_logging(log_level: str = "INFO") -> None:
    """
    Configure structured JSON logging.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Create logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers
    logger.handlers = []
    
    # Create console handler
    handler = logging.StreamHandler(sys.stdout)
    
    # Create JSON formatter
    formatter = CustomJsonFormatter(
        '%(timestamp)s %(level)s %(logger)s %(message)s'
    )
    handler.setFormatter(formatter)
    
    # Add handler to logger
    logger.addHandler(handler)


def log_request(
    session_id: str,
    customer_id: str,
    request_id: Optional[str] = None,
    **kwargs
) -> None:
    """
    Log an API request with structured data.
    
    Args:
        session_id: Session identifier
        customer_id: Customer identifier
        request_id: Optional request identifier
        **kwargs: Additional fields to log
    """
    logger = logging.getLogger(__name__)
    
    log_data = {
        "event": "request",
        "session_id": session_id,
        "customer_id": customer_id,
        "request_id": request_id or str(uuid.uuid4()),
        **kwargs
    }
    
    logger.info("API request", extra=log_data)


def log_response(
    session_id: str,
    customer_id: str,
    done: bool,
    actions: list,
    latency_ms: float,
    request_id: Optional[str] = None,
    **kwargs
) -> None:
    """
    Log an API response with structured data.
    
    Args:
        session_id: Session identifier
        customer_id: Customer identifier
        done: Whether session is complete
        actions: Actions computed
        latency_ms: Request latency in milliseconds
        request_id: Optional request identifier
        **kwargs: Additional fields to log
    """
    logger = logging.getLogger(__name__)
    
    log_data = {
        "event": "response",
        "session_id": session_id,
        "customer_id": customer_id,
        "done": done,
        "actions": actions,
        "latency_ms": latency_ms,
        "request_id": request_id or str(uuid.uuid4()),
        **kwargs
    }
    
    logger.info("API response", extra=log_data)


def log_llm_call(
    session_id: str,
    customer_id: str,
    tokens_in: int,
    tokens_out: int,
    latency_ms: float,
    success: bool,
    **kwargs
) -> None:
    """
    Log an LLM API call with structured data.
    
    Args:
        session_id: Session identifier
        customer_id: Customer identifier
        tokens_in: Input tokens
        tokens_out: Output tokens
        latency_ms: LLM call latency in milliseconds
        success: Whether call was successful
        **kwargs: Additional fields to log
    """
    logger = logging.getLogger(__name__)
    
    log_data = {
        "event": "llm_call",
        "session_id": session_id,
        "customer_id": customer_id,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "latency_ms": latency_ms,
        "success": success,
        **kwargs
    }
    
    logger.info("LLM call", extra=log_data)


def log_error(
    error_type: str,
    error_message: str,
    session_id: Optional[str] = None,
    customer_id: Optional[str] = None,
    **kwargs
) -> None:
    """
    Log an error with structured data.
    
    Args:
        error_type: Type of error
        error_message: Error message
        session_id: Optional session identifier
        customer_id: Optional customer identifier
        **kwargs: Additional fields to log
    """
    logger = logging.getLogger(__name__)
    
    log_data = {
        "event": "error",
        "error_type": error_type,
        "error_message": error_message,
        **kwargs
    }
    
    if session_id:
        log_data["session_id"] = session_id
    if customer_id:
        log_data["customer_id"] = customer_id
    
    logger.error("Error occurred", extra=log_data)

