# Turn Engine - Quick Start Guide

## 🚀 Get Started in 5 Minutes

This guide will get you up and running with the Turn Engine in just a few steps.

## Prerequisites Check

Before starting, verify you have:

```bash
# Check Python (need 3.11+)
python --version

# Check Docker (need 20.10+)
docker --version

# Check pip
pip --version
```

If any are missing, install them first.

## Step-by-Step Setup

### 1️⃣ Install Dependencies (1 minute)

```bash
# Navigate to project
cd D:\Projects\Comptivia\FeedbackInsights

# Install Python packages
pip install -r requirements.txt
```

### 2️⃣ Configure API Keys (1 minute)

Edit the `.env` file:

```bash
notepad .env
```

Update these two lines:

```env
OPENAI_API_KEY=sk-your-actual-openai-key-here
TURN_API_KEY=your-secure-random-key-at-least-32-chars
```

**Get OpenAI Key:** https://platform.openai.com/api-keys

**Generate Secure Key:**
```powershell
# PowerShell - generates random 32-char key
-join ((65..90) + (97..122) + (48..57) | Get-Random -Count 32 | % {[char]$_})
```

### 3️⃣ Start Services (1 minute)

**Option A: Docker Compose (Recommended)**

```bash
# Start everything
docker-compose up -d

# Check status
docker-compose ps
```

**Option B: Manual (Development)**

```bash
# Terminal 1: Start Redis
docker run -d --name turn-engine-redis -p 6379:6379 redis:7-alpine

# Terminal 2: Start API
python -m uvicorn src.main:app --reload
```

### 4️⃣ Verify It's Working (30 seconds)

```bash
# Check health
curl http://localhost:8000/healthz
```

Expected response:
```json
{
  "status": "healthy",
  "redis": true,
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### 5️⃣ Make Your First Call (1 minute)

**PowerShell:**
```powershell
$headers = @{
    "X-Api-Key" = "your-secure-random-key-at-least-32-chars"
    "Content-Type" = "application/json"
}

$body = @{
    session_id = "test-session-1"
    customer_id = "customer-123"
    user_message = "start"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/turn" -Method Post -Headers $headers -Body $body
```

**CMD/Bash:**
```bash
curl -X POST http://localhost:8000/turn \
  -H "X-Api-Key: your-secure-random-key-at-least-32-chars" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\":\"test-1\",\"customer_id\":\"cust-1\",\"user_message\":\"start\"}"
```

**Expected Response:**
```json
{
  "assistant_text": "Hi! I'm here to help gather your feedback. What were you trying to accomplish today?",
  "done": false,
  "coverage": {
    "top_task": null,
    "primary_issue": null,
    ...
  },
  "actions": [],
  "policy_mask": {
    "escalate": false
  }
}
```

## ✅ You're Done!

The Turn Engine is now running and ready to use.

## 🎯 What to Do Next

### Explore the API

Open in browser: **http://localhost:8000/docs**

This shows interactive API documentation where you can:
- See all endpoints
- Try them out
- View request/response schemas

### Run a Complete Session

Use the example script:

```bash
# Edit to add your API key
notepad example_session.sh

# Run it (Git Bash or WSL)
bash example_session.sh
```

Or use the HTTP examples:

```bash
# If you have VS Code with REST Client extension
code api-examples.http
```

### Check Session State

```bash
curl -X GET http://localhost:8000/session/test-1 \
  -H "X-Api-Key: your-secure-random-key-at-least-32-chars"
```

### View Logs

```bash
# Docker Compose
docker-compose logs -f turn-engine

# Manual
# Check the terminal where uvicorn is running
```

## 📚 Key Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/healthz` | GET | Check if service is healthy |
| `/` | GET | Get API information |
| `/turn` | POST | Process a conversation turn |
| `/session/{id}` | GET | Get session state |
| `/session/{id}` | DELETE | Delete a session |
| `/docs` | GET | Interactive API docs |

## 🔑 Authentication

All endpoints except `/healthz` and `/` require authentication:

```
X-Api-Key: your-secure-random-key-at-least-32-chars
```

This must match the `TURN_API_KEY` in your `.env` file.

## 💡 Quick Tips

1. **Use unique session IDs** for each conversation
2. **Keep the same session_id** across turns in a conversation
3. **Check the `done` flag** to know when the session is complete
4. **Monitor `coverage`** to see which fields are filled
5. **Review `actions`** to see what should happen next

## 🐛 Troubleshooting

### "Connection refused" Error

**Problem:** Can't connect to Redis

**Solution:**
```bash
# Check if Redis is running
docker ps | grep redis

# If not, start it
docker-compose up -d redis
```

### "Invalid API key" Error

**Problem:** Authentication failed

**Solution:**
- Check your `X-Api-Key` header
- Verify it matches `TURN_API_KEY` in `.env`
- No extra spaces or quotes

### "OpenAI API error"

**Problem:** Can't call OpenAI

**Solution:**
- Verify `OPENAI_API_KEY` in `.env`
- Check you have credits: https://platform.openai.com/account/usage
- Try a test call: https://platform.openai.com/playground

### Docker Desktop Not Running

**Problem:** Docker commands fail

**Solution:**
- Start Docker Desktop
- Wait for it to fully start (whale icon)
- Try again

## 📖 Full Documentation

For more details, see:

- **USAGE_GUIDE.md** - Complete usage instructions
- **TEST_RESULTS.md** - Test results and verification
- **README.md** - Full project documentation
- **DEPLOYMENT.md** - Production deployment guide
- **CURL_EXAMPLES.md** - More API examples

## 🎓 Example Conversation Flow

```
User: "start"
→ Assistant: "What were you trying to accomplish today?"

User: "I was trying to export my data"
→ Assistant: "What issue did you encounter with the export?"

User: "It kept timing out"
→ Assistant: "How much time did this cost you?"

User: "About 30 minutes"
→ Assistant: "On a scale of 0-10, how likely are you to recommend us?"

User: "3"
→ Assistant: "What's the main reason for your score?"

... continues until all 10 fields are collected ...

Final response: { "done": true, "actions": ["create_ticket"] }
```

## 🔄 Common Commands

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# Restart services
docker-compose restart

# View logs
docker-compose logs -f turn-engine

# Check status
docker-compose ps

# Run tests
python -m pytest tests/ -v

# Check health
curl http://localhost:8000/healthz
```

## 📊 Monitoring

Watch the logs to see:
- Incoming requests
- LLM calls and token usage
- Coverage updates
- Actions computed
- Errors and warnings

```bash
docker-compose logs -f turn-engine | grep -E "(INFO|ERROR|WARNING)"
```

## 🎯 Success Indicators

You'll know it's working when:

- ✅ Health check returns `"healthy"`
- ✅ Redis shows `true`
- ✅ API calls return 200 status
- ✅ LLM generates responses
- ✅ Coverage fields fill up
- ✅ Sessions are saved
- ✅ Actions are computed

## 🚀 Ready for Production?

Once you've tested locally:

1. Review **DEPLOYMENT_CHECKLIST.md**
2. Follow **DEPLOYMENT.md** for your platform
3. Set up monitoring and alerts
4. Configure backups for Redis
5. Set up log aggregation

## 💬 Need Help?

1. Check **TROUBLESHOOTING** section in README.md
2. Review logs: `docker-compose logs -f`
3. Verify configuration in `.env`
4. Test health endpoint
5. Check Redis connection

---

**That's it!** You're ready to start collecting feedback with the Turn Engine. 🎉

For questions or issues, refer to the full documentation in the project files.

