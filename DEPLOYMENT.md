# Emobot Deployment Guide

## Overview

Emobot is now a production-ready emotional AI system with comprehensive integration of all components. This guide covers deployment, configuration, and monitoring.

## Prerequisites

- Python 3.11+
- Docker & Docker Compose
- 2GB+ RAM
- 1GB+ disk space

## Quick Start

### 1. Environment Setup

```bash
# Clone the repository
git clone <repository-url>
cd emotion

# Copy environment configuration
cp .env.example .env

# Edit .env with your configuration
nano .env
```

### 2. Docker Deployment (Recommended)

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f emobot-backend

# Stop services
docker-compose down
```

### 3. Manual Deployment

```bash
# Install dependencies
pip install -r emobot/requirements.txt

# Start backend
python -m uvicorn emobot.api:app --host 0.0.0.0 --port 8000

# Start frontend (new terminal)
cd frontend
npm install
npm run dev
```

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `GROQ_API_KEY` | Groq API key for LLM | None | Yes |
| `EMOBOT_DB_PATH` | Runtime data directory | `./data` | No |
| `EMOBOT_LOG_LEVEL` | Logging level | `INFO` | No |
| `EMOBOT_LOG_FILE` | Optional log file path | None | No |
| `EMOBOT_SESSION_TIMEOUT` | Session timeout in seconds | `3600` | No |
| `EMOBOT_MAX_SESSIONS` | Maximum concurrent sessions | `100` | No |
| `EMOBOT_RATE_LIMIT_MESSAGES` | Messages per rate-limit window | `10` | No |
| `EMOBOT_RATE_LIMIT_WINDOW` | Rate-limit window in seconds | `60` | No |

### Developmental System Settings

| Variable | Description | Default |
|----------|-------------|---------|
| `EMOBOT_TICK_INTERVAL` | Background emotion tick interval in seconds | `5` |
| `EMOBOT_COOLDOWN_LONELY` | Lonely spontaneous-response cooldown in seconds | `60` |
| `EMOBOT_COOLDOWN_PANIC` | Panic spontaneous-response cooldown in seconds | `45` |

## Services

### Backend Service (Port 8000)

- **API Endpoints**:
  - `GET /api/health` - Health check
  - `GET /api/health/detailed` - Detailed health
  - `POST /api/session/create` - Create session
  - `GET /api/developmental/{session_id}/state` - Developmental state
  - `POST /api/developmental/{session_id}/sleep` - Trigger sleep cycle
  - `WebSocket /ws/chat` - Real-time communication

### Frontend Service (Port 3000)

- React-based UI with real-time emotion visualization
- WebSocket connection for live updates
- Developmental progress dashboard

### Database Service

- SQLite with connection pooling
- Automatic migrations
- Backup and recovery support

### Redis Service (Port 6379)

- Message queuing and caching
- Session state management
- Rate limiting support

## Monitoring

### Health Checks

```bash
# Backend health
curl http://localhost:8000/api/health

# Detailed health
curl http://localhost:8000/api/health/detailed

# Container health
docker-compose ps
```

### Logs

```bash
# Application logs
docker-compose logs -f emobot-backend

# Database logs
docker-compose logs -f postgres

# Redis logs
docker-compose logs -f redis
```

### Performance Monitoring

The system includes comprehensive monitoring:

- **Memory Usage**: Automatic cleanup when >80% of limit
- **Database Performance**: Connection pooling with health checks
- **WebSocket Stats**: Message queue monitoring
- **Error Tracking**: Categorized error handling with recovery
- **Developmental Progress**: Learning effectiveness metrics

## Security

### Input Validation

- SQL injection prevention
- XSS protection
- Command injection blocking
- Path traversal detection
- Rate limiting per connection
- IP blocking for malicious activity

### Data Protection

- Encrypted session IDs
- Secure WebSocket connections
- Input sanitization
- CORS configuration
- Environment variable protection

## Scaling

### Horizontal Scaling

```yaml
# docker-compose.yml - Multiple backend instances
services:
  emobot-backend-1:
    build: .
    environment:
      - INSTANCE_ID=1
  
  emobot-backend-2:
    build: .
    environment:
      - INSTANCE_ID=2
  
  nginx:
    image: nginx:alpine
    ports:
      - "8000:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
```

### Performance Optimization

- **Database**: Connection pooling (2-20 connections)
- **Memory**: Automatic cleanup at 80% threshold
- **WebSocket**: Message queuing with 4 workers
- **Caching**: Redis for session state
- **Rate Limiting**: 100 messages/minute per connection

## Troubleshooting

### Common Issues

#### High Memory Usage
```bash
# Check memory usage
docker stats emobot-backend

# Force cleanup
curl -X POST http://localhost:8000/api/developmental/{session_id}/sleep
```

#### Database Connection Issues
```bash
# Check database health
curl http://localhost:8000/api/health/detailed

# Restart database
docker-compose restart postgres
```

#### WebSocket Connection Problems
```bash
# Check WebSocket status
curl -I -N -H "Connection: Upgrade" http://localhost:8000/ws/chat

# Check logs
docker-compose logs emobot-backend | grep WebSocket
```

### Debug Mode

```bash
# Enable debug logging
export EMOBOT_LOG_LEVEL=DEBUG

# Run with debug
python -m uvicorn emobot.api:app --host 0.0.0.0 --port 8000
```

## Development

### Running Tests

```bash
# Unit tests
python emobot/tests/comprehensive_tests.py

# Integration tests
python emobot/integration_tests.py

# Performance tests
python emobot/tests/performance_tests.py
```

### Code Quality

```bash
# Linting
flake8 emobot/

# Type checking
mypy emobot/

# Security scanning
bandit -r emobot/
```

## Backup and Recovery

### Database Backup

```bash
# Manual backup
docker exec emobot-postgres pg_dump -U emobot emobot > backup.sql

# Automated backup (add to crontab)
0 2 * * * docker exec emobot-postgres pg_dump -U emobot emobot > /backups/emobot_$(date +\%Y\%m\%d).sql
```

### Configuration Backup

```bash
# Backup environment
cp .env .env.backup.$(date +%Y%m%d)

# Backup data
docker run --rm -v emotion_emobot_data:/data -v $(pwd):/backup alpine tar czf /backup/data_$(date +%Y%m%d).tar.gz -C /data .
```

## Production Considerations

### Security

1. **Change default passwords** in production
2. **Use HTTPS** with SSL certificates
3. **Configure firewall** to only expose necessary ports
4. **Regular updates** of all dependencies
5. **Monitor logs** for suspicious activity

### Performance

1. **Monitor memory usage** and set appropriate limits
2. **Use Redis** for caching in high-traffic scenarios
3. **Configure database** for production workload
4. **Enable compression** for WebSocket messages
5. **Load balance** multiple backend instances

### Reliability

1. **Health checks** for all services
2. **Automatic restarts** on failure
3. **Graceful shutdown** handling
4. **Data backups** on regular schedule
5. **Monitoring alerts** for critical issues

## Support

### Getting Help

- Check logs: `docker-compose logs emobot-backend`
- Health check: `curl http://localhost:8000/api/health`
- Debug mode: Set `EMOBOT_LOG_LEVEL=DEBUG`
- Performance: Monitor `docker stats emobot-backend`

### Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit pull request

## Version History

- **v3.0.0**: Complete system integration with enhanced stability
- **v2.5.0**: Developmental learning system
- **v2.0.0**: Basic emotion engine
- **v1.0.0**: Initial prototype

---

For additional support, see the [GitHub Issues](link-to-issues) or check the [API Documentation](link-to-api-docs).
