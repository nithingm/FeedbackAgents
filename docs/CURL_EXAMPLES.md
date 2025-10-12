# Turn Engine - cURL Examples

This document provides comprehensive cURL examples for interacting with the Turn Engine API.

## Setup

Set your API key and base URL:

```bash
export API_KEY="your_api_key_here"
export BASE_URL="http://localhost:8000"
```

## Health Check

Check if the service is healthy:

```bash
curl -X GET "$BASE_URL/healthz" | jq '.'
```

Expected response:
```json
{
  "status": "healthy",
  "redis": true,
  "timestamp": "2024-01-01T12:00:00Z"
}
```

## Root Endpoint

Get API information:

```bash
curl -X GET "$BASE_URL/" | jq '.'
```

## Complete Session Example

### 1. Start Session

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "start"
  }' | jq '.'
```

### 2. Describe Task

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "I was trying to export my customer data to CSV"
  }' | jq '.'
```

### 3. Describe Issue

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "The export kept timing out after 30 seconds"
  }' | jq '.'
```

### 4. Describe Impact

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "It is completely blocking my work. I cannot proceed without this data."
  }' | jq '.'
```

### 5. Time Cost

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "I have spent about 2 hours trying different approaches"
  }' | jq '.'
```

### 6. Workarounds

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "I tried exporting smaller batches but that did not work either"
  }' | jq '.'
```

### 7. NPS Score

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "I would give it a 4 out of 10"
  }' | jq '.'
```

### 8. NPS Reason

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "The product is good but this export issue is really frustrating"
  }' | jq '.'
```

### 9. Resolution Preference

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "I need this fixed ASAP. Can someone call me back in 15 minutes?"
  }' | jq '.'
```

### 10. Contact Email

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "My email is john.doe@example.com"
  }' | jq '.'
```

### 11. Consent

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "demo-session-001",
    "customer_id": "customer-123",
    "user_message": "Yes, you can contact me at that email"
  }' | jq '.'
```

## Session Management

### Get Session State

```bash
curl -X GET "$BASE_URL/session/demo-session-001" \
  -H "X-Api-Key: $API_KEY" | jq '.'
```

Expected response:
```json
{
  "session_id": "demo-session-001",
  "customer_id": "customer-123",
  "coverage": {
    "top_task": "Export customer data to CSV",
    "primary_issue": "performance",
    "impact_level": "blocker",
    "time_cost": "2 hours",
    "workarounds": "Tried smaller batches",
    "nps_score": 4,
    "nps_why": "Export issue is frustrating",
    "resolution_pref": "callback_15min",
    "contact_email": "john.doe@example.com",
    "consent_contact": true
  },
  "history": [...],
  "started_at": "2024-01-01T12:00:00Z",
  "updated_at": "2024-01-01T12:15:00Z",
  "actions": ["create_ticket", "email_summary"],
  "done": true
}
```

### Delete Session

```bash
curl -X DELETE "$BASE_URL/session/demo-session-001" \
  -H "X-Api-Key: $API_KEY" | jq '.'
```

Expected response:
```json
{
  "message": "Session deleted: demo-session-001"
}
```

## Advanced Examples

### With Affect Data

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "affect-session-001",
    "customer_id": "customer-456",
    "user_message": "This is really frustrating!",
    "affect": {
      "arousal": "high",
      "valence": "neg"
    }
  }' | jq '.'
```

### Different Modes

```bash
# Text mode (default)
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "text-session",
    "customer_id": "customer-789",
    "mode": "text",
    "user_message": "Hello"
  }' | jq '.'

# Audio mode (placeholder for future)
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "audio-session",
    "customer_id": "customer-789",
    "mode": "audio",
    "user_message": "Hello"
  }' | jq '.'
```

## Error Examples

### Missing API Key

```bash
curl -X POST "$BASE_URL/turn" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test",
    "customer_id": "test",
    "user_message": "test"
  }' | jq '.'
```

Expected response (401):
```json
{
  "detail": "Missing X-Api-Key header"
}
```

### Invalid API Key

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: invalid-key" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test",
    "customer_id": "test",
    "user_message": "test"
  }' | jq '.'
```

Expected response (401):
```json
{
  "detail": "Invalid API key"
}
```

### Missing Required Fields

```bash
curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "test"
  }' | jq '.'
```

Expected response (400):
```json
{
  "detail": "Validation error",
  "errors": [
    {
      "field": "body.customer_id",
      "message": "field required"
    },
    {
      "field": "body.user_message",
      "message": "field required"
    }
  ]
}
```

### Session Not Found

```bash
curl -X GET "$BASE_URL/session/nonexistent-session" \
  -H "X-Api-Key: $API_KEY" | jq '.'
```

Expected response (404):
```json
{
  "detail": "Session not found: nonexistent-session"
}
```

## Batch Testing

Create multiple sessions:

```bash
for i in {1..5}; do
  curl -X POST "$BASE_URL/turn" \
    -H "X-Api-Key: $API_KEY" \
    -H "Content-Type: application/json" \
    -d "{
      \"session_id\": \"batch-session-$i\",
      \"customer_id\": \"customer-$i\",
      \"user_message\": \"start\"
    }" | jq '.assistant_text'
  sleep 1
done
```

## Performance Testing

Measure response time:

```bash
time curl -X POST "$BASE_URL/turn" \
  -H "X-Api-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "perf-test",
    "customer_id": "customer-perf",
    "user_message": "start"
  }' | jq '.'
```

## Monitoring

Watch logs in real-time:

```bash
docker-compose logs -f turn-engine | jq '.'
```

Check Redis keys:

```bash
docker exec -it turn-engine-redis redis-cli KEYS "session:*"
```

## Tips

1. **Use jq for pretty printing**: Pipe responses through `jq '.'`
2. **Save responses**: Use `-o response.json` to save responses
3. **Verbose mode**: Add `-v` flag to see request/response headers
4. **Silent mode**: Add `-s` flag to hide progress meter
5. **Follow redirects**: Add `-L` flag if needed

## Troubleshooting

### Connection Refused

```bash
# Check if service is running
docker-compose ps

# Check logs
docker-compose logs turn-engine
```

### Timeout

```bash
# Increase timeout
curl --max-time 60 -X POST "$BASE_URL/turn" ...
```

### SSL/TLS Issues

```bash
# Skip SSL verification (development only)
curl -k -X POST "$BASE_URL/turn" ...
```

