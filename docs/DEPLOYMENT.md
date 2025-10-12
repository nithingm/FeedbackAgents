# Deployment Guide

This guide covers deploying Turn Engine to various cloud platforms.

## Prerequisites

- Docker installed
- Cloud platform account (Google Cloud, Railway, Render, or AWS)
- OpenAI API key
- Redis instance (or use managed Redis)

## Environment Variables

All platforms require these environment variables:

```env
OPENAI_API_KEY=your_openai_api_key
TURN_API_KEY=your_secure_api_key
REDIS_URL=redis://host:port/db
MODEL=gpt-4o-mini
TEMPERATURE=0.7
MAX_TOKENS=500
SESSION_TTL=7200
LOG_LEVEL=INFO
ENVIRONMENT=production
```

## Google Cloud Run

### 1. Install Google Cloud SDK

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
```

### 2. Set up Redis (Cloud Memorystore)

```bash
gcloud redis instances create turn-engine-redis \
    --size=1 \
    --region=us-central1 \
    --redis-version=redis_7_0
```

Get the Redis host:
```bash
gcloud redis instances describe turn-engine-redis --region=us-central1
```

### 3. Build and push Docker image

```bash
# Build image
docker build -t gcr.io/YOUR_PROJECT_ID/turn-engine .

# Push to Google Container Registry
docker push gcr.io/YOUR_PROJECT_ID/turn-engine
```

### 4. Deploy to Cloud Run

```bash
gcloud run deploy turn-engine \
    --image gcr.io/YOUR_PROJECT_ID/turn-engine \
    --platform managed \
    --region us-central1 \
    --allow-unauthenticated \
    --set-env-vars "OPENAI_API_KEY=your_key,TURN_API_KEY=your_key,REDIS_URL=redis://REDIS_HOST:6379/0,ENVIRONMENT=production" \
    --memory 512Mi \
    --cpu 1 \
    --max-instances 10
```

### 5. Get the service URL

```bash
gcloud run services describe turn-engine --region us-central1 --format 'value(status.url)'
```

## Railway

### 1. Install Railway CLI

```bash
npm install -g @railway/cli
railway login
```

### 2. Initialize project

```bash
railway init
```

### 3. Add Redis

```bash
railway add redis
```

### 4. Set environment variables

```bash
railway variables set OPENAI_API_KEY=your_key
railway variables set TURN_API_KEY=your_key
railway variables set MODEL=gpt-4o-mini
railway variables set ENVIRONMENT=production
```

Railway automatically sets `REDIS_URL` when you add Redis.

### 5. Deploy

```bash
railway up
```

### 6. Get the deployment URL

```bash
railway domain
```

## Render

### 1. Create account at render.com

### 2. Create Redis instance

- Go to Dashboard → New → Redis
- Name: `turn-engine-redis`
- Plan: Free or Starter
- Note the Internal Redis URL

### 3. Create Web Service

- Go to Dashboard → New → Web Service
- Connect your Git repository
- Configure:
  - **Name**: turn-engine
  - **Environment**: Docker
  - **Region**: Choose closest to your users
  - **Instance Type**: Starter or higher

### 4. Set environment variables

In the Render dashboard, add:
```
OPENAI_API_KEY=your_key
TURN_API_KEY=your_key
REDIS_URL=<internal_redis_url>
MODEL=gpt-4o-mini
ENVIRONMENT=production
```

### 5. Deploy

Render automatically deploys on git push.

## AWS ECS/Fargate

### 1. Create ECR repository

```bash
aws ecr create-repository --repository-name turn-engine
```

### 2. Build and push image

```bash
# Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com

# Build and tag
docker build -t turn-engine .
docker tag turn-engine:latest YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/turn-engine:latest

# Push
docker push YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/turn-engine:latest
```

### 3. Create ElastiCache Redis

```bash
aws elasticache create-cache-cluster \
    --cache-cluster-id turn-engine-redis \
    --engine redis \
    --cache-node-type cache.t3.micro \
    --num-cache-nodes 1
```

### 4. Create ECS Task Definition

Create `task-definition.json`:

```json
{
  "family": "turn-engine",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "256",
  "memory": "512",
  "containerDefinitions": [
    {
      "name": "turn-engine",
      "image": "YOUR_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/turn-engine:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {"name": "OPENAI_API_KEY", "value": "your_key"},
        {"name": "TURN_API_KEY", "value": "your_key"},
        {"name": "REDIS_URL", "value": "redis://your-redis-endpoint:6379/0"},
        {"name": "ENVIRONMENT", "value": "production"}
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/turn-engine",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

Register task:
```bash
aws ecs register-task-definition --cli-input-json file://task-definition.json
```

### 5. Create ECS Service

```bash
aws ecs create-service \
    --cluster your-cluster \
    --service-name turn-engine \
    --task-definition turn-engine \
    --desired-count 2 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}"
```

## Local Development with Docker Compose

```bash
# Create .env file
cp .env.example .env

# Edit .env with your keys
nano .env

# Start services
docker-compose up -d

# View logs
docker-compose logs -f turn-engine

# Stop services
docker-compose down
```

## Health Checks

All platforms should configure health checks:

- **Endpoint**: `/healthz`
- **Interval**: 30 seconds
- **Timeout**: 10 seconds
- **Healthy threshold**: 2
- **Unhealthy threshold**: 3

## Monitoring

### Logs

All platforms support log aggregation. Configure to collect:
- Application logs (JSON structured)
- Error logs
- LLM call logs

### Metrics

Monitor these key metrics:
- Request latency (P50, P95, P99)
- Error rate
- LLM token usage
- Redis connection health
- Session completion rate

### Alerts

Set up alerts for:
- Error rate > 5%
- P95 latency > 3s
- Redis connection failures
- LLM API failures

## Scaling

### Horizontal Scaling

- **Cloud Run**: Auto-scales based on requests (0-10 instances)
- **Railway**: Configure replicas in settings
- **Render**: Upgrade plan for auto-scaling
- **ECS**: Set desired count and auto-scaling policies

### Vertical Scaling

Adjust based on load:
- **Memory**: 512MB minimum, 1GB recommended
- **CPU**: 0.5 vCPU minimum, 1 vCPU recommended

## Security

1. **API Keys**: Use secrets management
   - Google Cloud: Secret Manager
   - Railway: Built-in secrets
   - Render: Environment variables (encrypted)
   - AWS: Secrets Manager or Parameter Store

2. **Network**: Configure VPC/firewall rules
   - Allow HTTPS (443) inbound
   - Allow Redis connection from app only
   - Deny all other inbound traffic

3. **HTTPS**: All platforms provide automatic HTTPS

## Cost Optimization

1. **Redis**: Use smallest instance that meets needs
2. **Compute**: Start small, scale based on metrics
3. **LLM**: Monitor token usage, adjust max_tokens if needed
4. **Logs**: Set retention policies (7-30 days)

## Troubleshooting

### Service won't start

Check logs for:
- Missing environment variables
- Redis connection failures
- Invalid OpenAI API key

### High latency

- Check Redis latency
- Monitor LLM response times
- Verify network connectivity
- Scale up compute resources

### Redis connection errors

- Verify REDIS_URL is correct
- Check network security groups
- Ensure Redis is running
- Verify Redis version compatibility (7+)

## Support

For deployment issues, check:
1. Application logs
2. Health check endpoint
3. Redis connectivity
4. Environment variables

