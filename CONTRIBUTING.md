# Contributing to Turn Engine

Thank you for your interest in contributing to Turn Engine! This document provides guidelines and instructions for contributing.

## Development Setup

### Prerequisites

- Python 3.11 or higher
- Redis 7 or higher
- Git
- Docker (optional, for containerized development)

### Local Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd FeedbackInsights
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

5. **Start Redis**
   ```bash
   # Using Docker
   docker run -d -p 6379:6379 redis:7-alpine
   
   # Or using local Redis
   redis-server
   ```

6. **Run the application**
   ```bash
   make dev
   # Or: uvicorn src.main:app --reload
   ```

## Code Style

### Python Style Guide

- Follow PEP 8
- Use type hints for function parameters and return values
- Maximum line length: 100 characters
- Use docstrings for all public functions and classes

### Example

```python
def process_turn(request: TurnRequest) -> TurnResponse:
    """
    Process a conversational turn.
    
    Args:
        request: Turn request with session and user message
        
    Returns:
        Turn response with assistant text and coverage
        
    Raises:
        ValueError: If LLM returns invalid JSON
    """
    # Implementation
```

## Testing

### Running Tests

```bash
# Run all tests
make test

# Run with coverage
make test-cov

# Run specific test file
pytest tests/test_validation.py -v

# Run specific test
pytest tests/test_validation.py::TestNormalizePrimaryIssue::test_performance_keywords -v
```

### Writing Tests

- Place tests in the `tests/` directory
- Name test files `test_*.py`
- Name test functions `test_*`
- Use descriptive test names
- Include docstrings for test classes and complex tests

Example:

```python
class TestTurnService:
    """Tests for TurnService."""
    
    def test_coverage_complete_all_fields_filled(self):
        """Test that coverage is complete when all fields are filled."""
        coverage = Coverage(
            top_task="Export data",
            primary_issue="performance",
            # ... all other fields
        )
        assert turn_service._is_coverage_complete(coverage) is True
```

## Project Structure

```
src/
├── main.py              # FastAPI application entry point
├── config.py            # Configuration management
├── models/              # Pydantic models
│   ├── requests.py      # Request models
│   ├── responses.py     # Response models
│   └── session.py       # Session state models
├── services/            # Business logic
│   ├── llm_service.py   # OpenAI integration
│   ├── session_service.py # Redis session management
│   └── turn_service.py  # Core turn processing
├── middleware/          # Middleware
│   └── auth.py          # Authentication
├── utils/               # Utilities
│   ├── logging.py       # Structured logging
│   └── validation.py    # Validation and normalization
└── routers/             # API routes
    ├── turn.py          # Turn endpoints
    └── health.py        # Health check
```

## Making Changes

### Workflow

1. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes**
   - Write code
   - Add tests
   - Update documentation

3. **Test your changes**
   ```bash
   make test
   ```

4. **Commit your changes**
   ```bash
   git add .
   git commit -m "feat: add new feature"
   ```

5. **Push to your branch**
   ```bash
   git push origin feature/your-feature-name
   ```

6. **Create a Pull Request**

### Commit Message Format

Use conventional commits:

- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation changes
- `test:` - Test changes
- `refactor:` - Code refactoring
- `chore:` - Maintenance tasks

Examples:
```
feat: add support for audio mode
fix: correct NPS score validation
docs: update deployment guide
test: add integration tests for session lifecycle
```

## Adding New Features

### Adding a New Coverage Field

1. Update `Coverage` model in `src/models/responses.py`
2. Update system prompt in `src/services/llm_service.py`
3. Update `_is_coverage_complete` in `src/services/turn_service.py`
4. Add validation/normalization in `src/utils/validation.py`
5. Add tests
6. Update documentation

### Adding a New Action Rule

1. Update `_compute_actions` in `src/services/turn_service.py`
2. Update system prompt in `src/services/llm_service.py`
3. Add tests
4. Update documentation

### Adding a New Endpoint

1. Create router in `src/routers/`
2. Add authentication if needed
3. Add request/response models
4. Add tests
5. Update `src/main.py` to include router
6. Update API documentation

## Documentation

### Code Documentation

- Add docstrings to all public functions and classes
- Use Google-style docstrings
- Include type hints

### API Documentation

- FastAPI automatically generates OpenAPI docs at `/docs`
- Update README.md for user-facing changes
- Update DEPLOYMENT.md for deployment-related changes

## Common Tasks

### Adding a New Dependency

1. Add to `requirements.txt`
2. Update Docker image if needed
3. Document why the dependency is needed

### Updating Environment Variables

1. Add to `src/config.py`
2. Update `.env.example`
3. Update README.md and DEPLOYMENT.md
4. Update Docker Compose if needed

### Debugging

Enable debug logging:
```bash
export LOG_LEVEL=DEBUG
python -m uvicorn src.main:app --reload
```

View structured logs:
```bash
docker-compose logs -f turn-engine | jq '.'
```

## Performance Considerations

- Keep P95 latency < 2s
- Minimize LLM token usage
- Use Redis efficiently (batch operations when possible)
- Profile code for bottlenecks

## Security

- Never commit API keys or secrets
- Use environment variables for sensitive data
- Validate all user inputs
- Sanitize error messages (no sensitive data in responses)
- Keep dependencies updated

## Getting Help

- Check existing issues and PRs
- Review documentation
- Ask questions in discussions
- Contact the development team

## Code Review

All changes require code review. Reviewers will check:

- Code quality and style
- Test coverage
- Documentation
- Performance impact
- Security considerations

## Release Process

1. Update version in relevant files
2. Update CHANGELOG.md
3. Create release branch
4. Run full test suite
5. Deploy to staging
6. Test in staging
7. Deploy to production
8. Tag release
9. Update documentation

## License

By contributing, you agree that your contributions will be licensed under the same license as the project.

