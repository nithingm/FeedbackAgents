# FeedbackAgents · Agent reliability lab

**[Open the live lab](https://nithingm.github.io/FeedbackAgents/)** · [Invented consent](https://nithingm.github.io/FeedbackAgents/?fault=hallucination&case=F001#trace) · [Duplicate ticket](https://nithingm.github.io/FeedbackAgents/?fault=lost_ack&case=F001#trace) · [Model study](https://nithingm.github.io/FeedbackAgents/#study)

A customer reports a double charge and declines contact. A planner invents consent and proposes a ticket and an email. Open **Invented consent** above and switch between **Baseline** and **Guarded**. The guarded workflow blocks the email, requests a corrected plan and keeps the ticket.

![Interactive fault matrix showing the baseline and guarded workflows](docs/lab/preview.png)

## What retries missed

| Simulated workflow | Passing tasks | Extra actions | Model calls | Virtual p95 |
| --- | ---: | ---: | ---: | ---: |
| Single pass | 92/400 (23%) | 84 | 400 | 137 ms |
| Retry only | 212/400 (53%) | 84 | 600 | 301 ms |
| Guarded | 360/400 (90%) | 0 | 960 | 301 ms |

Retries recovered 120 tasks but left every extra action in place. Checking customer evidence, reviewing tools and deduplicating retries recovered another 148. The guarded workflow completed 320 tasks and correctly held 40 conflicting requests. All 40 sustained outages remained unresolved and counted as failures.

The browser runs a **deterministic fault simulation** with scripted agents and synthetic tools. Each workflow sees 40 cases under ten conditions. Faults are intentionally frequent. These rates and virtual timings describe the test design. They do not predict live service performance. Select any matrix cell to inspect its trace or export OpenTelemetry JSON. No email, tickets or external model calls leave the browser.

## Testing the Python service

The [service fault study](https://nithingm.github.io/FeedbackAgents/#service) injects responses at the model client boundary and runs the real parser, retry logic and action policy. Each of 40 synthetic cases runs under eight conditions. An initial timeout or malformed reply permits one retry. Persistent failures return no recommendation and save no turn. Transient provider exhaustion returns HTTP 503, permanent provider rejection returns 502 and repeated invalid output returns 422.

The [recorded runs](docs/lab/service-faults.json) include per-case decisions and provider attempt counts. Local timings exclude retry sleeps, network and Redis. An invented address or permission cannot override the tested user statements. Free-text consent still has [limitations](docs/lab/service.md).

## Recorded model experiment

In a separate CPU run, [FLAN-T5-small](docs/lab/proposals.json) chose the exact action set in **16/40** cases. Replaying its proposals through the [Python service](src/services/turn_service.py) yielded **40/40** matching recommendations. The service recomputes actions using supplied structured facts and contact evidence from synthetic user statements. The result depends on those inputs. The [replay](docs/lab/replay.json) is a regression check for the policy, with no live provider or Redis dependency.

[Evaluation protocol](lab/README.md) · [Fault results](docs/lab/results.json) · [Action policy limitations](docs/lab/service.md) · [Verification and deployment](https://github.com/nithingm/FeedbackAgents/actions/workflows/reliability.yml)

## Reproduce the results

For the dashboard alone, run `python -m http.server 8080 --bind 127.0.0.1 --directory docs` and open http://127.0.0.1:8080/. The following checks use Node 24 and a clean Python 3.11 virtual environment.

```sh
node --test lab_tests/*.test.mjs
node lab/bench.mjs
python -m pip install -r requirements.txt
python -m pytest -p lab.offline
python -m lab.replay
python -m lab.service_faults
python -m pip install playwright==1.64.1
python -m playwright install chromium
python lab/browser.py
```

## Turn Engine API

The original FastAPI service collects feedback using Redis and a model provider. The API now computes actions locally and checks address and consent evidence before recommending email. The browser's fault injector, reviewer fallback and synthetic receipt store are separate experiments. Running the service below requires credentials and Redis.

## Architecture

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│   Client    │─────▶│ Turn Engine  │─────▶│   Redis     │
│  (n8n/API)  │◀─────│   (FastAPI)  │◀─────│  (Session)  │
└─────────────┘      └──────────────┘      └─────────────┘
                            │
                            ▼
                     ┌──────────────┐
                     │   OpenAI     │
                     │ (gpt-4o-mini)│
                     └──────────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- Redis 7+
- OpenAI API key

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/nithingm/FeedbackAgents.git
   cd FeedbackAgents
   ```

2. **Create environment file**
   ```bash
   cp .env.example .env
   ```

3. **Edit `.env` with your credentials**
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   TURN_API_KEY=your_secure_api_key_here
   REDIS_URL=redis://localhost:6379/0
   ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Run with Docker Compose (Recommended)**
   ```bash
   docker-compose up -d
   ```

   Or run locally:
   ```bash
   # Start Redis
   redis-server
   
   # Run the application
   python -m uvicorn src.main:app --host 0.0.0.0 --port 8000
   ```

6. **Verify health**
   ```bash
   curl http://localhost:8000/healthz
   ```

## API Endpoints

### POST /turn

Process a conversational turn.

**Request:**
```json
{
  "session_id": "uuid-123",
  "customer_id": "customer-456",
  "mode": "text",
  "user_message": "The app is very slow",
  "affect": {
    "arousal": "high",
    "valence": "neg"
  }
}
```

**Response:**
```json
{
  "assistant_text": "I understand that's frustrating. How long have you been experiencing this slowness?",
  "done": false,
  "coverage": {
    "top_task": null,
    "primary_issue": "performance",
    "impact_level": "high",
    "time_cost": null,
    "workarounds": null,
    "nps_score": null,
    "nps_why": null,
    "resolution_pref": null,
    "contact_email": null,
    "consent_contact": null
  },
  "actions": ["create_ticket"],
  "policy_mask": {
    "escalate": false
  }
}
```

### GET /session/{session_id}

Retrieve complete session state.

**Response:**
```json
{
  "session_id": "uuid-123",
  "customer_id": "customer-456",
  "coverage": { ... },
  "history": [
    {
      "role": "user",
      "content": "The app is very slow",
      "timestamp": "2024-01-01T12:00:00Z"
    }
  ],
  "started_at": "2024-01-01T12:00:00Z",
  "updated_at": "2024-01-01T12:05:00Z",
  "actions": ["create_ticket"],
  "done": false
}
```

### DELETE /session/{session_id}

Delete a session.

### GET /healthz

Health check endpoint.

## Coverage Model

The system tracks 10 required fields to determine session completion:

1. **top_task** - What the user tried to accomplish
2. **primary_issue** - Category: none, billing, performance, reliability, onboarding, usability, data_integrations, permissions, other
3. **impact_level** - Severity: blocker, high, medium, low
4. **time_cost** - Time spent on the issue
5. **workarounds** - Attempted workarounds
6. **nps_score** - Net Promoter Score (0-10)
7. **nps_why** - Reason for NPS score
8. **resolution_pref** - Preferred resolution: fix_now, callback_15min, email_followup, leave_feedback_only
9. **contact_email** - Valid email address
10. **consent_contact** - Boolean consent

### Action Rules

- **create_ticket**: Triggered when `impact_level ∈ {blocker, high}` OR `nps_score ≤ 6`
- **email_summary** requires a callback or email preference, a validated address from the user and affirmative contact evidence. The model cannot supply consent on its own.

## Configuration

All configuration via environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *required* | OpenAI API key |
| `MODEL` | `gpt-4o-mini` | OpenAI model |
| `TEMPERATURE` | `0.7` | LLM temperature |
| `MAX_TOKENS` | `500` | Max tokens per response |
| `TURN_API_KEY` | *required* | API authentication key |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `SESSION_TTL` | `7200` | Session TTL in seconds (2 hours) |
| `LOG_LEVEL` | `INFO` | Logging level |

## Authentication

All endpoints (except `/healthz`) require the `X-Api-Key` header:

```bash
curl -X POST http://localhost:8000/turn \
  -H "X-Api-Key: your_api_key_here" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "test", "customer_id": "cust1", "user_message": "start"}'
```

## Testing

Run the test suite:

```bash
pytest tests/ -v
```

Run with coverage:

```bash
pytest tests/ --cov=src --cov-report=html
```

## Deployment

### Docker

Build and run:
```bash
docker build -t turn-engine .
docker run -p 8000:8000 --env-file .env turn-engine
```

### Docker Compose

```bash
docker-compose up -d
```

### Cloud Deployment

The service is ready for deployment to:
- **Google Cloud Run**
- **Railway**
- **Render**
- **AWS ECS/Fargate**

Set environment variables in your platform's configuration.

## Observability

### Structured Logging

All logs are JSON-formatted with:
- `timestamp` - ISO 8601 timestamp
- `level` - Log level
- `event` - Event type (request, response, llm_call, error)
- `session_id` - Session identifier
- `customer_id` - Customer identifier
- `latency_ms` - Request latency
- `tokens_in` / `tokens_out` - LLM token usage

### Metrics

Track these metrics for monitoring:
- `turns_total` - Total turns processed
- `sessions_completed_total` - Sessions reaching done=true
- `tickets_created_total` - Tickets created
- `llm_errors_total` - LLM failures

## Example Session Flow

```bash
# 1. Start session
curl -X POST http://localhost:8000/turn \
  -H "X-Api-Key: your_key" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-001",
    "customer_id": "customer-123",
    "user_message": "start"
  }'

# 2. Continue conversation
curl -X POST http://localhost:8000/turn \
  -H "X-Api-Key: your_key" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-001",
    "customer_id": "customer-123",
    "user_message": "I was trying to export my data"
  }'

# 3. Check session state
curl -X GET http://localhost:8000/session/session-001 \
  -H "X-Api-Key: your_key"
```

## Project Structure

```
.
├── src/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration management
│   ├── models/              # Pydantic models
│   │   ├── requests.py
│   │   ├── responses.py
│   │   └── session.py
│   ├── services/            # Business logic
│   │   ├── llm_service.py
│   │   ├── session_service.py
│   │   └── turn_service.py
│   ├── middleware/          # Authentication
│   │   └── auth.py
│   ├── utils/               # Utilities
│   │   ├── logging.py
│   │   └── validation.py
│   └── routers/             # API routes
│       ├── turn.py
│       └── health.py
├── tests/                   # Test suite
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## License

Proprietary - ACME Corporation

## Support

For issues or questions, contact the development team.

