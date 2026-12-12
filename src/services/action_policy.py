"""Conservative evidence extraction for email contact in a conversation.

This deliberately accepts a small set of explicit phrases; it is not an NLP
consent classifier and must not be treated as a complete safety boundary.
"""
import re
from typing import Iterable, Optional, Tuple

from src.models.session import ConversationTurn
from src.utils.validation import validate_email_address

_EMAIL = re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_NEGATION = re.compile(r"\b(?:no|not|never|don['’]t|dont|do not|cannot|can['’]t|cant|stop|revoke|withdraw|without|unsubscribe|opt\s+out)\b", re.I)
_CONTACT = re.compile(
    r"\b(?:e-?mail(?:s|ing)?|contact(?:ing|ed)?|follow(?:ing)?[ -]?up|messag(?:es?|ing)|"
    r"reach(?:ing)?|send(?:ing)?|consent|permission)\b", re.I
)
_AFFIRMATIVE = re.compile(
    r"^\s*(?:please\s+(?:email|contact|message)\s+me|"
    r"(?:you\s+(?:may|can|have permission to)|i\s+(?:agree|consent|give permission)\s+to)\s+"
    r"(?:email|contact|message)\s+me)(?:\s+at)?\s*$", re.I
)
_ADDRESS_INVALIDATION = re.compile(
    r"\b(?:wrong|incorrect|invalid|old|remove|delete|change|changed|new|different)\b.*\b(?:email|address)\b|"
    r"\b(?:email|address)\b.*\b(?:wrong|incorrect|invalid|old|remove|delete|change|changed|new|different)\b", re.I
)


def contact_evidence(history: Iterable[ConversationTurn]) -> Tuple[Optional[str], Optional[bool]]:
    """Replay user statements; consent is reset when an existing address changes."""
    email = None
    consent = None
    for turn in history:
        if turn.role != "user":
            continue
        text = turn.content
        candidates = {value for match in _EMAIL.findall(text)
                      if (value := validate_email_address(match))}
        # Do not let words inside an address count as instructions.
        instruction = _EMAIL.sub(" ", text)
        removal = re.search(r"\b(?:remove|delete)\b", instruction, re.I) and (
            candidates or re.search(r"\b(?:email|address)\b", instruction, re.I)
        )
        if removal:
            email, consent = None, None
        elif len(candidates) > 1:
            email, consent = None, None
        elif candidates and re.search(r"\b(?:address|email)\b", instruction, re.I) and re.search(
                r"\b(?:wrong|incorrect|invalid|outdated|old)\b", instruction, re.I):
            email, consent = None, None
            continue
        elif candidates:
            new_email = next(iter(candidates))
            if email is not None and new_email != email:
                consent = None
            email = new_email
        elif _ADDRESS_INVALIDATION.search(instruction):
            email, consent = None, None
        # Keep a product complaint in one sentence from negating a separate
        # request. A refusal anywhere in this turn still wins.
        statements = re.split(r"[.!\n]+", instruction)
        negative = any(
            re.search(r"\b(?:unsubscribe|opt[ -]?out|revoke|withdraw)\b", s, re.I)
            or re.fullmatch(r"\s*(?:please\s+)?(?:no|nope|never|stop)(?:,?\s+(?:thanks|please))?\s*", s, re.I)
            or (_NEGATION.search(s) and _CONTACT.search(s)) for s in statements
        )
        if negative:
            consent = False
        elif not removal and len(candidates) <= 1 and any(
            _AFFIRMATIVE.search(s) and not _NEGATION.search(s) for s in statements
        ):
            consent = True
    return email, consent
