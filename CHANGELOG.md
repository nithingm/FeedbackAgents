# Changelog

All notable changes to Turn Engine will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-01-01

### Added
- Initial release of Turn Engine
- Stateless HTTP API with FastAPI
- OpenAI GPT-4o-mini integration for conversational AI
- Redis-based session storage with TTL management
- X-Api-Key authentication middleware
- Comprehensive coverage model with 10 required fields
- Automatic action computation (create_ticket, email_summary)
- Structured JSON logging with session tracking
- LLM retry logic and circuit breaker
- Input validation and normalization
- Docker and Docker Compose support
- Health check endpoint
- Complete API documentation
- Integration and unit tests
- Deployment guides for Cloud Run, Railway, Render, and AWS

### API Endpoints
- `POST /turn` - Process conversational turn
- `GET /session/{session_id}` - Retrieve session state
- `DELETE /session/{session_id}` - Delete session
- `GET /healthz` - Health check

### Coverage Fields
1. top_task - User's primary task
2. primary_issue - Issue category
3. impact_level - Severity level
4. time_cost - Time spent on issue
5. workarounds - Attempted workarounds
6. nps_score - Net Promoter Score (0-10)
7. nps_why - Reason for NPS score
8. resolution_pref - Preferred resolution method
9. contact_email - Contact email address
10. consent_contact - Contact consent

### Action Rules
- create_ticket: Triggered when impact_level ∈ {blocker, high} OR nps_score ≤ 6
- email_summary: Triggered when resolution_pref ∈ {callback_15min, email_followup} AND consent_contact == true

### Configuration
- Configurable via environment variables
- Support for multiple OpenAI models
- Adjustable temperature and max tokens
- Configurable session TTL (default 2 hours)
- Redis connection configuration

### Security
- API key authentication on all endpoints (except /healthz)
- Input validation with Pydantic
- Secure error handling (no sensitive data in responses)
- Environment-based secrets management

### Observability
- Structured JSON logging
- Request/response tracking
- LLM call metrics (tokens, latency)
- Session lifecycle tracking
- Error logging with context

### Testing
- Unit tests for validation and models
- Integration tests for API endpoints
- Test coverage reporting
- Pytest configuration

### Documentation
- Comprehensive README
- Deployment guide for multiple platforms
- Contributing guidelines
- API examples (.http file)
- Example session script
- Quick start script

### Performance
- P95 latency < 2s target
- Concurrent request handling
- Redis connection pooling
- Efficient session serialization

### Deployment
- Docker support with health checks
- Docker Compose with Redis
- Cloud Run ready
- Railway ready
- Render ready
- AWS ECS/Fargate ready

## [Unreleased]

### Planned
- Audio mode support
- Video mode support
- Prometheus metrics endpoint
- Rate limiting
- Session analytics
- Multi-language support
- Webhook notifications
- Advanced policy rules

