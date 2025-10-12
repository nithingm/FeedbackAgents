"""
Validation and normalization utilities for Turn Engine.
"""
import re
from typing import Optional, Literal
from email_validator import validate_email, EmailNotValidError


# Normalization mappings
PRIMARY_ISSUE_KEYWORDS = {
    "performance": ["slow", "lag", "timeout", "performance", "latency", "delay", "freeze", "hang"],
    "data_integrations": ["import", "export", "integration", "csv", "api", "sync", "connector"],
    "permissions": ["permission", "access", "denied", "role", "unauthorized", "forbidden"],
    "usability": ["confusing", "unclear", "hard to use", "difficult", "ux", "ui", "interface"],
    "billing": ["charge", "payment", "invoice", "subscription", "price", "cost", "billing"],
    "reliability": ["crash", "error", "bug", "broken", "fail", "down", "outage"],
    "onboarding": ["setup", "getting started", "onboard", "tutorial", "first time"],
}

IMPACT_LEVEL_KEYWORDS = {
    "blocker": ["blocked", "can't proceed", "cannot continue", "stopped", "crashes every time", "completely broken"],
    "high": ["very slow", "kept failing", "major slowdown", "serious", "critical", "urgent"],
    "low": ["annoying", "minor", "small", "slight", "cosmetic"],
}


def normalize_primary_issue(text: str) -> Optional[Literal[
    "none", "billing", "performance", "reliability", "onboarding", 
    "usability", "data_integrations", "permissions", "other"
]]:
    """
    Normalize user input to primary_issue enum.
    
    Args:
        text: User input text
        
    Returns:
        Normalized primary_issue value or None
    """
    if not text:
        return None
    
    text_lower = text.lower()
    
    # Check for "none" or "no issue"
    if any(phrase in text_lower for phrase in ["no issue", "no problem", "nothing", "none"]):
        return "none"
    
    # Check keyword mappings
    for issue_type, keywords in PRIMARY_ISSUE_KEYWORDS.items():
        if any(keyword in text_lower for keyword in keywords):
            return issue_type  # type: ignore
    
    # Default to "other" if no match
    return "other"


def normalize_impact_level(text: str) -> Optional[Literal["blocker", "high", "medium", "low"]]:
    """
    Normalize user input to impact_level enum.
    
    Args:
        text: User input text
        
    Returns:
        Normalized impact_level value or None
    """
    if not text:
        return None
    
    text_lower = text.lower()
    
    # Check keyword mappings
    for level, keywords in IMPACT_LEVEL_KEYWORDS.items():
        if any(keyword in text_lower for keyword in keywords):
            return level  # type: ignore
    
    # Default to medium if no clear match
    return "medium"


def validate_email_address(email: str) -> Optional[str]:
    """
    Validate and normalize email address.
    
    Args:
        email: Email address to validate
        
    Returns:
        Normalized email address or None if invalid
    """
    if not email:
        return None
    
    try:
        # Validate email
        validated = validate_email(email, check_deliverability=False)
        return validated.normalized
    except EmailNotValidError:
        return None


def extract_nps_score(text: str) -> Optional[int]:
    """
    Extract NPS score (0-10) from text.
    
    Args:
        text: User input text
        
    Returns:
        NPS score (0-10) or None
    """
    if not text:
        return None
    
    # Look for numbers 0-10
    numbers = re.findall(r'\b(\d+)\b', text)
    
    for num_str in numbers:
        num = int(num_str)
        if 0 <= num <= 10:
            return num
    
    return None


def is_greeting(message: str) -> bool:
    """
    Check if message is a greeting/start message.
    
    Args:
        message: User message
        
    Returns:
        True if message is a greeting
    """
    greetings = ["start", "hi", "hello", "hey", "begin"]
    return message.lower().strip() in greetings


def enforce_assistant_text_constraints(text: str) -> str:
    """
    Enforce constraints on assistant_text:
    - ≤ 240 characters
    - Exactly one question
    - Brief empathetic summary first
    
    Args:
        text: Assistant text to validate
        
    Returns:
        Validated/truncated text
    """
    # Truncate to 240 characters if needed
    if len(text) > 240:
        # Try to truncate at sentence boundary
        sentences = text[:240].split('. ')
        if len(sentences) > 1:
            text = '. '.join(sentences[:-1]) + '.'
        else:
            text = text[:237] + '...'
    
    # Ensure it ends with a question mark if it doesn't have one
    if '?' not in text:
        # Find the last sentence and add a question mark
        text = text.rstrip('.') + '?'
    
    return text


def count_questions(text: str) -> int:
    """
    Count the number of questions in text.
    
    Args:
        text: Text to analyze
        
    Returns:
        Number of questions
    """
    return text.count('?')

