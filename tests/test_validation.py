"""
Tests for validation and normalization utilities.
"""
import pytest
from src.utils.validation import (
    normalize_primary_issue,
    normalize_impact_level,
    validate_email_address,
    extract_nps_score,
    is_greeting,
    enforce_assistant_text_constraints,
    count_questions
)


class TestNormalizePrimaryIssue:
    """Tests for normalize_primary_issue function."""
    
    def test_performance_keywords(self):
        assert normalize_primary_issue("The app is very slow") == "performance"
        assert normalize_primary_issue("experiencing timeout issues") == "performance"
        assert normalize_primary_issue("lag when loading") == "performance"
    
    def test_data_integrations_keywords(self):
        assert normalize_primary_issue("can't import CSV file") == "data_integrations"
        assert normalize_primary_issue("integration broke") == "data_integrations"
        assert normalize_primary_issue("API sync failed") == "data_integrations"
    
    def test_permissions_keywords(self):
        assert normalize_primary_issue("permission denied error") == "permissions"
        assert normalize_primary_issue("access forbidden") == "permissions"
        assert normalize_primary_issue("role issue") == "permissions"
    
    def test_usability_keywords(self):
        assert normalize_primary_issue("confusing screen") == "usability"
        assert normalize_primary_issue("hard to use interface") == "usability"
    
    def test_billing_keywords(self):
        assert normalize_primary_issue("wrong charge on invoice") == "billing"
        assert normalize_primary_issue("subscription price") == "billing"
    
    def test_reliability_keywords(self):
        assert normalize_primary_issue("app crashes") == "reliability"
        assert normalize_primary_issue("error message") == "reliability"
    
    def test_none_keywords(self):
        assert normalize_primary_issue("no issue") == "none"
        assert normalize_primary_issue("nothing wrong") == "none"
    
    def test_other_default(self):
        assert normalize_primary_issue("something weird happened") == "other"
    
    def test_empty_input(self):
        assert normalize_primary_issue("") is None
        assert normalize_primary_issue(None) is None


class TestNormalizeImpactLevel:
    """Tests for normalize_impact_level function."""
    
    def test_blocker_keywords(self):
        assert normalize_impact_level("can't proceed at all") == "blocker"
        assert normalize_impact_level("completely blocked") == "blocker"
        assert normalize_impact_level("crashes every time") == "blocker"
    
    def test_high_keywords(self):
        assert normalize_impact_level("very slow performance") == "high"
        assert normalize_impact_level("kept failing") == "high"
        assert normalize_impact_level("major slowdown") == "high"
    
    def test_low_keywords(self):
        assert normalize_impact_level("annoying but works") == "low"
        assert normalize_impact_level("minor issue") == "low"
    
    def test_medium_default(self):
        assert normalize_impact_level("somewhat problematic") == "medium"
    
    def test_empty_input(self):
        assert normalize_impact_level("") is None
        assert normalize_impact_level(None) is None


class TestValidateEmailAddress:
    """Tests for validate_email_address function."""
    
    def test_valid_emails(self):
        assert validate_email_address("user@example.com") == "user@example.com"
        assert validate_email_address("test.user@company.co.uk") is not None
    
    def test_invalid_emails(self):
        assert validate_email_address("not-an-email") is None
        assert validate_email_address("missing@domain") is None
        assert validate_email_address("@example.com") is None
    
    def test_empty_input(self):
        assert validate_email_address("") is None
        assert validate_email_address(None) is None


class TestExtractNpsScore:
    """Tests for extract_nps_score function."""
    
    def test_extract_valid_scores(self):
        assert extract_nps_score("I'd give it a 7") == 7
        assert extract_nps_score("10 out of 10") == 10
        assert extract_nps_score("0") == 0
        assert extract_nps_score("My score is 5") == 5
    
    def test_ignore_invalid_numbers(self):
        # 15 is out of range, should return None
        assert extract_nps_score("I waited 15 minutes") is None
        assert extract_nps_score("100 problems") is None
        # But if there's a valid number, it should extract it
        assert extract_nps_score("I waited 15 minutes but rate it 7") == 7
    
    def test_empty_input(self):
        assert extract_nps_score("") is None
        assert extract_nps_score(None) is None


class TestIsGreeting:
    """Tests for is_greeting function."""
    
    def test_greetings(self):
        assert is_greeting("start") is True
        assert is_greeting("hi") is True
        assert is_greeting("hello") is True
        assert is_greeting("hey") is True
        assert is_greeting("START") is True  # Case insensitive
    
    def test_non_greetings(self):
        assert is_greeting("I have a problem") is False
        assert is_greeting("help me") is False


class TestEnforceAssistantTextConstraints:
    """Tests for enforce_assistant_text_constraints function."""
    
    def test_within_limit(self):
        text = "This is a short message. What can I help you with?"
        result = enforce_assistant_text_constraints(text)
        assert len(result) <= 240
        assert '?' in result
    
    def test_truncate_long_text(self):
        text = "A" * 300 + ". What is your question?"
        result = enforce_assistant_text_constraints(text)
        assert len(result) <= 240
    
    def test_add_question_mark(self):
        text = "This has no question"
        result = enforce_assistant_text_constraints(text)
        assert '?' in result


class TestCountQuestions:
    """Tests for count_questions function."""
    
    def test_count_questions(self):
        assert count_questions("What is your name?") == 1
        assert count_questions("How are you? What's new?") == 2
        assert count_questions("No questions here.") == 0

