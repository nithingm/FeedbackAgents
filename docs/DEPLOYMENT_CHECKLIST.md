# Turn Engine - Deployment Checklist

Use this checklist to ensure a successful deployment to production.

## Pre-Deployment

### 1. Environment Setup
- [ ] Create production environment file (.env)
- [ ] Set OPENAI_API_KEY with valid OpenAI key
- [ ] Set TURN_API_KEY with strong, unique key (min 32 chars)
- [ ] Configure REDIS_URL for production Redis instance
- [ ] Set ENVIRONMENT=production
- [ ] Set LOG_LEVEL=INFO (or WARNING for production)
- [ ] Verify MODEL=gpt-4o-mini (or desired model)
- [ ] Set SESSION_TTL appropriately (default 7200 = 2 hours)

### 2. Infrastructure
- [ ] Provision Redis instance (managed service recommended)
  - [ ] Redis 7+ version
  - [ ] Persistence enabled
  - [ ] Backups configured
  - [ ] Memory: 1GB minimum
- [ ] Set up container registry (if using Docker)
- [ ] Configure networking/VPC
- [ ] Set up load balancer (if needed)
- [ ] Configure DNS/domain

### 3. Security
- [ ] Generate strong TURN_API_KEY
- [ ] Store secrets in secure vault (not in code)
- [ ] Configure HTTPS/TLS
- [ ] Set up firewall rules
  - [ ] Allow HTTPS (443) inbound
  - [ ] Allow Redis connection from app only
  - [ ] Deny all other inbound traffic
- [ ] Review CORS settings (if needed)
- [ ] Enable rate limiting (optional)

### 4. Testing
- [ ] Run all unit tests: `pytest tests/ -v`
- [ ] Run integration tests
- [ ] Test with production-like data
- [ ] Verify Redis connectivity
- [ ] Test OpenAI API connection
- [ ] Verify health check endpoint
- [ ] Test authentication (valid/invalid keys)
- [ ] Test error scenarios

## Deployment

### 5. Build & Deploy

#### Docker Deployment
- [ ] Build Docker image: `docker build -t turn-engine .`
- [ ] Tag image with version
- [ ] Push to container registry
- [ ] Deploy to platform (Cloud Run/Railway/Render/ECS)
- [ ] Set environment variables in platform
- [ ] Configure health check: `/healthz`
- [ ] Set resource limits (CPU/Memory)

#### Platform-Specific

**Google Cloud Run:**
- [ ] Push image to GCR
- [ ] Deploy with `gcloud run deploy`
- [ ] Set min/max instances
- [ ] Configure VPC connector for Redis
- [ ] Set up Cloud Armor (optional)

**Railway:**
- [ ] Connect GitHub repository
- [ ] Add Redis service
- [ ] Set environment variables
- [ ] Deploy from main branch

**Render:**
- [ ] Create Redis instance
- [ ] Create Web Service
- [ ] Link to repository
- [ ] Set environment variables
- [ ] Configure health check

**AWS ECS/Fargate:**
- [ ] Push image to ECR
- [ ] Create task definition
- [ ] Create ECS service
- [ ] Configure ALB
- [ ] Set up ElastiCache Redis

### 6. Verification
- [ ] Check deployment status
- [ ] Verify health check: `curl https://your-domain/healthz`
- [ ] Test API endpoint with valid key
- [ ] Test authentication (should reject invalid key)
- [ ] Run smoke tests
- [ ] Check logs for errors
- [ ] Verify Redis connection
- [ ] Test complete session flow

## Post-Deployment

### 7. Monitoring Setup
- [ ] Configure log aggregation
  - [ ] Application logs
  - [ ] Error logs
  - [ ] LLM call logs
- [ ] Set up metrics collection
  - [ ] Request latency (P50, P95, P99)
  - [ ] Error rate
  - [ ] LLM token usage
  - [ ] Redis connection health
  - [ ] Session completion rate
- [ ] Configure dashboards
- [ ] Set up alerts
  - [ ] Error rate > 5%
  - [ ] P95 latency > 3s
  - [ ] Redis connection failures
  - [ ] LLM API failures
  - [ ] Health check failures

### 8. Documentation
- [ ] Document production URL
- [ ] Share API key with authorized users
- [ ] Update API documentation
- [ ] Create runbook for common issues
- [ ] Document rollback procedure
- [ ] Update team wiki/docs

### 9. Integration
- [ ] Test with n8n (or other workflow tools)
- [ ] Verify webhook endpoints (if applicable)
- [ ] Test end-to-end flow
- [ ] Validate data flow
- [ ] Check action triggers (create_ticket, email_summary)

### 10. Performance Testing
- [ ] Load test with expected traffic
- [ ] Verify P95 latency < 2s
- [ ] Test concurrent requests
- [ ] Monitor resource usage
- [ ] Verify auto-scaling (if configured)
- [ ] Test Redis performance

## Ongoing Maintenance

### 11. Regular Checks
- [ ] Monitor error rates daily
- [ ] Review logs weekly
- [ ] Check LLM token usage
- [ ] Verify Redis health
- [ ] Review session completion rates
- [ ] Check for security updates

### 12. Backup & Recovery
- [ ] Verify Redis backups are running
- [ ] Test restore procedure
- [ ] Document recovery steps
- [ ] Set backup retention policy

### 13. Scaling
- [ ] Monitor resource usage
- [ ] Adjust instance size if needed
- [ ] Configure auto-scaling rules
- [ ] Test scaling behavior

## Rollback Plan

### If Issues Occur
1. [ ] Check health endpoint
2. [ ] Review recent logs
3. [ ] Verify environment variables
4. [ ] Check Redis connectivity
5. [ ] Test OpenAI API
6. [ ] Rollback to previous version if needed
7. [ ] Notify stakeholders

### Rollback Steps
- [ ] Identify last known good version
- [ ] Deploy previous version
- [ ] Verify health check
- [ ] Test critical paths
- [ ] Monitor for issues
- [ ] Document incident

## Security Audit

### Regular Security Checks
- [ ] Rotate API keys quarterly
- [ ] Review access logs
- [ ] Check for vulnerabilities
- [ ] Update dependencies
- [ ] Review firewall rules
- [ ] Audit user access

## Cost Optimization

### Monitor Costs
- [ ] Track LLM token usage
- [ ] Monitor Redis costs
- [ ] Review compute costs
- [ ] Optimize log retention
- [ ] Adjust resource allocation

## Compliance

### If Applicable
- [ ] GDPR compliance (data handling)
- [ ] Data retention policies
- [ ] Privacy policy updates
- [ ] Terms of service
- [ ] User consent tracking

## Success Metrics

### Track These KPIs
- [ ] Average session completion time
- [ ] Session completion rate (done=true)
- [ ] Average turns per session
- [ ] Ticket creation rate
- [ ] Email summary rate
- [ ] User satisfaction (if tracked)
- [ ] API uptime (target: 99.9%)
- [ ] Average response time

## Emergency Contacts

### Document
- [ ] On-call engineer contact
- [ ] Platform support (Cloud Run/Railway/etc.)
- [ ] OpenAI support
- [ ] Redis provider support
- [ ] Escalation path

## Final Verification

Before going live:
- [ ] All environment variables set correctly
- [ ] Health check returns healthy
- [ ] Authentication working
- [ ] Redis connected
- [ ] OpenAI API working
- [ ] Logs flowing correctly
- [ ] Monitoring configured
- [ ] Alerts set up
- [ ] Documentation complete
- [ ] Team trained
- [ ] Rollback plan ready
- [ ] Stakeholders notified

## Go-Live

- [ ] Final smoke test
- [ ] Enable production traffic
- [ ] Monitor closely for first hour
- [ ] Check metrics dashboard
- [ ] Verify no errors in logs
- [ ] Confirm with stakeholders
- [ ] Update status page (if applicable)

## Post-Launch (First 24 Hours)

- [ ] Monitor error rates
- [ ] Check performance metrics
- [ ] Review logs for issues
- [ ] Verify all integrations working
- [ ] Collect initial feedback
- [ ] Document any issues
- [ ] Make minor adjustments if needed

## Post-Launch (First Week)

- [ ] Review weekly metrics
- [ ] Analyze session patterns
- [ ] Optimize based on usage
- [ ] Address any issues
- [ ] Gather user feedback
- [ ] Plan improvements

---

**Deployment Date:** _______________

**Deployed By:** _______________

**Version:** _______________

**Notes:** _______________

