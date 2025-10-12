# Turn Engine - Quick Reference

## 🚀 Getting Started (30 seconds)

```bash
# 1. Setup
cp .env.example .env
# Edit .env: Add OPENAI_API_KEY and TURN_API_KEY

# 2. Run
docker-compose up -d

# 3. Test
curl http://localhost:8000/healthz
```

## 📡 API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/healthz` | No | Health check |
| POST | `/turn` | Yes | Process turn |
| GET | `/session/{id}` | Yes | Get session |
| DELETE | `/session/{id}` | Yes | Delete session |

## 🔑 Authentication

All endpoints (except `/healthz`) require:
```bash
-H "X-Api-Key: your_api_key_here"
```

## 📝 POST /turn Request

```json
{
  "session_id": "uuid-123",
  "customer_id": "customer-456",
  "user_message": "I have a problem",
  "mode": "text",  // optional: text|audio|video
  "affect": {      // optional
    "arousal": "high",
    "valence": "neg"
  }
}
```

## 📤 POST /turn Response

```json
{
  "assistant_text": "I understand. What were you trying to do?",
  "done": false,
  "coverage": {
    "top_task": null,
    "primary_issue": null,
    "impact_level": null,
    "time_cost": null,
    "workarounds": null,
    "nps_score": null,
    "nps_why": null,
    "resolution_pref": null,
    "contact_email": null,
    "consent_contact": null
  },
  "actions": [],
  "policy_mask": {
    "escalate": false
  }
}
```

## 🎯 Coverage Fields (10 Required)

1. **top_task** - What user tried to do
2. **primary_issue** - none | billing | performance | reliability | onboarding | usability | data_integrations | permissions | other
3. **impact_level** - blocker | high | medium | low
4. **time_cost** - e.g., "2 hours"
5. **workarounds** - What they tried
6. **nps_score** - 0-10
7. **nps_why** - Reason for score
8. **resolution_pref** - fix_now | callback_15min | email_followup | leave_feedback_only
9. **contact_email** - Valid email
10. **consent_contact** - true | false

## ⚡ Actions

- **create_ticket** - When impact_level ∈ {blocker, high} OR nps_score ≤ 6
- **email_summary** - When resolution_pref ∈ {callback_15min, email_followup} AND consent_contact == true

## 🔧 Environment Variables

```env
OPENAI_API_KEY=sk-...           # Required
TURN_API_KEY=your-key           # Required
REDIS_URL=redis://localhost:6379/0
MODEL=gpt-4o-mini
TEMPERATURE=0.7
MAX_TOKENS=500
SESSION_TTL=7200
LOG_LEVEL=INFO
```

## 🐳 Docker Commands

```bash
# Start
docker-compose up -d

# Stop
docker-compose down

# Logs
docker-compose logs -f turn-engine

# Restart
docker-compose restart turn-engine

# Rebuild
docker-compose up -d --build
```

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=src --cov-report=html

# Specific test
pytest tests/test_validation.py -v
```

## 📊 Example Session Flow

```bash
# 1. Start
curl -X POST http://localhost:8000/turn \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "s1", "customer_id": "c1", "user_message": "start"}'

# 2. Describe task
curl -X POST http://localhost:8000/turn \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "s1", "customer_id": "c1", "user_message": "Export data"}'

# 3. Continue until done=true...

# 4. Get session
curl -X GET http://localhost:8000/session/s1 \
  -H "X-Api-Key: $API_KEY"

# 5. Delete session
curl -X DELETE http://localhost:8000/session/s1 \
  -H "X-Api-Key: $API_KEY"
```

## 🔍 Debugging

```bash
# Check health
curl http://localhost:8000/healthz | jq '.'

# View logs
docker-compose logs -f turn-engine | jq '.'

# Check Redis
docker exec -it turn-engine-redis redis-cli KEYS "session:*"

# Enable debug logging
export LOG_LEVEL=DEBUG
```

## 📈 Monitoring

**Key Metrics:**
- Request latency (target: P95 < 2s)
- Error rate
- LLM token usage
- Session completion rate

**Log Events:**
- `request` - API request received
- `response` - API response sent
- `llm_call` - LLM API call
- `error` - Error occurred

## 🚨 Common Issues

**Service won't start:**
```bash
# Check logs
docker-compose logs turn-engine

# Verify environment variables
docker-compose config
```

**Redis connection error:**
```bash
# Check Redis is running
docker-compose ps redis

# Test connection
docker exec -it turn-engine-redis redis-cli ping
```

**401 Unauthorized:**
- Check X-Api-Key header is set
- Verify TURN_API_KEY in .env matches

**422 LLM Error:**
- Check OPENAI_API_KEY is valid
- Check OpenAI API status
- Review logs for details

## 📚 Documentation

- **README.md** - Main documentation
- **DEPLOYMENT.md** - Deployment guides
- **CURL_EXAMPLES.md** - API examples
- **CONTRIBUTING.md** - Development guide
- **IMPLEMENTATION_SUMMARY.md** - Technical details

## 🔗 Useful Links

- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/healthz
- OpenAPI JSON: http://localhost:8000/openapi.json

## 💡 Tips

1. Use `jq` for pretty JSON: `curl ... | jq '.'`
2. Save API key: `export API_KEY="your-key"`
3. Use api-examples.http with REST Client extension
4. Run example_session.sh for full demo
5. Check IMPLEMENTATION_SUMMARY.md for architecture details

## 🎯 Production Checklist

- [ ] Set strong TURN_API_KEY
- [ ] Configure OPENAI_API_KEY
- [ ] Set up managed Redis
- [ ] Configure monitoring/alerting
- [ ] Set LOG_LEVEL=INFO
- [ ] Enable HTTPS
- [ ] Set up backups
- [ ] Configure auto-scaling
- [ ] Test health checks
- [ ] Review security settings

## 📞 Support

For issues:
1. Check logs: `docker-compose logs -f`
2. Verify health: `curl /healthz`
3. Review documentation
4. Check environment variables
5. Test Redis connection

