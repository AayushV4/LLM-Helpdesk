# 🚀 Deployment Guide

This guide covers multiple deployment options for the LLM Helpdesk system, from local development to production deployment.

## 📋 Prerequisites

- Python 3.9+
- OpenAI API key
- Git
- (Optional) Docker
- (Optional) Cloud platform account

---

## 🏠 Local Development

### Standard Setup

```bash
# Clone repository
git clone <repository-url>
cd LLM-helpdesk

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your OpenAI API key

# Initialize data
python scripts/setup_data.py

# Run services
python -m app.api.main  # Terminal 1
streamlit run dashboards/chat_interface.py  # Terminal 2
streamlit run dashboards/main_dashboard.py  # Terminal 3
```

### Using Docker

```bash
# Build image
docker build -t llm-helpdesk .

# Run container
docker run -p 8000:8000 -p 8501:8501 -p 8502:8502 \
  -e OPENAI_API_KEY=your_key_here \
  llm-helpdesk
```

---

## ☁️ Cloud Deployment

### Option 1: Hugging Face Spaces (Recommended - Free)

**Best for**: Demo apps, small-scale deployments

1. **Create a new Space**
   - Go to https://huggingface.co/spaces
   - Click "Create new Space"
   - Choose "Streamlit" as the SDK

2. **Configure Space**
   ```bash
   # Clone your space
   git clone https://huggingface.co/spaces/<username>/<space-name>
   cd <space-name>

   # Copy files
   cp -r ../LLM-helpdesk/* .

   # Add to git
   git add .
   git commit -m "Initial deployment"
   git push
   ```

3. **Add Secrets**
   - Go to Space settings
   - Add `OPENAI_API_KEY` as a secret

4. **Create app.py** (Hugging Face entry point)
   ```python
   import subprocess
   import os

   # Start API in background
   subprocess.Popen(["python", "-m", "app.api.main"])

   # Start Streamlit
   os.system("streamlit run dashboards/chat_interface.py")
   ```

### Option 2: Railway (Free tier available)

**Best for**: Full-stack deployments with database

1. **Install Railway CLI**
   ```bash
   npm install -g @railway/cli
   ```

2. **Initialize project**
   ```bash
   railway login
   railway init
   ```

3. **Configure service**
   ```bash
   # Add environment variables
   railway variables set OPENAI_API_KEY=sk-...

   # Deploy
   railway up
   ```

4. **railway.json** (configuration)
   ```json
   {
     "build": {
       "builder": "NIXPACKS"
     },
     "deploy": {
       "startCommand": "python -m app.api.main",
       "healthcheckPath": "/health",
       "restartPolicyType": "ON_FAILURE"
     }
   }
   ```

### Option 3: Render (Free tier available)

**Best for**: Web services with free SSL

1. **Create render.yaml**
   ```yaml
   services:
     - type: web
       name: llm-helpdesk-api
       env: python
       buildCommand: "pip install -r requirements.txt"
       startCommand: "python -m app.api.main"
       envVars:
         - key: OPENAI_API_KEY
           sync: false
         - key: DATABASE_URL
           fromDatabase:
             name: helpdesk-db
             property: connectionString

     - type: web
       name: llm-helpdesk-chat
       env: python
       buildCommand: "pip install -r requirements.txt"
       startCommand: "streamlit run dashboards/chat_interface.py"

   databases:
     - name: helpdesk-db
       databaseName: helpdesk
       user: helpdesk
   ```

2. **Deploy**
   - Connect GitHub repository
   - Render auto-deploys on push

### Option 4: Fly.io (Free tier available)

**Best for**: Low-latency global deployment

1. **Install Fly CLI**
   ```bash
   curl -L https://fly.io/install.sh | sh
   ```

2. **Initialize app**
   ```bash
   fly launch
   ```

3. **fly.toml** (configuration)
   ```toml
   app = "llm-helpdesk"

   [build]
     builder = "paketobuildpacks/builder:base"

   [[services]]
     internal_port = 8000
     protocol = "tcp"

     [[services.ports]]
       handlers = ["http"]
       port = 80

     [[services.ports]]
       handlers = ["tls", "http"]
       port = 443
   ```

4. **Set secrets**
   ```bash
   fly secrets set OPENAI_API_KEY=sk-...
   ```

5. **Deploy**
   ```bash
   fly deploy
   ```

---

## 🐳 Docker Deployment

### Dockerfile

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Initialize data
RUN python scripts/setup_data.py

# Expose ports
EXPOSE 8000 8501 8502

# Start services
CMD ["sh", "-c", "python -m app.api.main & streamlit run dashboards/chat_interface.py --server.port 8501 & streamlit run dashboards/main_dashboard.py --server.port 8502"]
```

### Docker Compose

```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    volumes:
      - ./data:/app/data

  chat:
    build: .
    ports:
      - "8501:8501"
    command: streamlit run dashboards/chat_interface.py
    depends_on:
      - api

  dashboard:
    build: .
    ports:
      - "8502:8502"
    command: streamlit run dashboards/main_dashboard.py
    depends_on:
      - api
```

---

## 🔧 Production Considerations

### Environment Variables

**Required:**
- `OPENAI_API_KEY`: Your OpenAI API key

**Optional:**
- `OPENAI_MODEL`: Model to use (default: gpt-3.5-turbo)
- `API_HOST`: API host (default: 0.0.0.0)
- `API_PORT`: API port (default: 8000)
- `DATABASE_URL`: Database connection string

### Performance Optimization

1. **Use a production ASGI server**
   ```bash
   pip install gunicorn
   gunicorn app.api.main:app -w 4 -k uvicorn.workers.UvicornWorker
   ```

2. **Enable caching**
   - Cache vector store queries
   - Cache frequently accessed FAQs
   - Use Redis for session management

3. **Database optimization**
   - Upgrade from SQLite to PostgreSQL for production
   - Add indexes for common queries
   - Regular backups

### Security

1. **API Key Management**
   - Use environment variables, never commit keys
   - Rotate keys regularly
   - Use separate keys for dev/prod

2. **Rate Limiting**
   ```python
   from slowapi import Limiter

   limiter = Limiter(key_func=get_remote_address)
   app.state.limiter = limiter

   @app.post("/chat")
   @limiter.limit("10/minute")
   async def chat(...):
       ...
   ```

3. **HTTPS**
   - Always use HTTPS in production
   - Most cloud platforms provide free SSL

4. **Input Validation**
   - Already implemented via Pydantic
   - Add custom validators as needed

### Monitoring

1. **Application Monitoring**
   - Use built-in metrics dashboard
   - Consider adding Sentry for error tracking
   - Set up alerts for downtime

2. **Cost Monitoring**
   - Track OpenAI API usage
   - Set up billing alerts
   - Monitor token consumption

3. **Performance Monitoring**
   - Track response times
   - Monitor database query performance
   - Set up uptime checks

---

## 📊 Scaling

### Horizontal Scaling

```yaml
# Kubernetes deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: llm-helpdesk
spec:
  replicas: 3
  selector:
    matchLabels:
      app: llm-helpdesk
  template:
    metadata:
      labels:
        app: llm-helpdesk
    spec:
      containers:
      - name: api
        image: llm-helpdesk:latest
        ports:
        - containerPort: 8000
```

### Database Migration

When scaling beyond SQLite:

```python
# config/settings.py
DATABASE_URL = "postgresql://user:pass@host/db"

# Or use environment variable
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/helpdesk.db")
```

### Load Balancing

Use a load balancer (nginx, Traefik) for multiple instances:

```nginx
upstream llm_helpdesk {
    server api1:8000;
    server api2:8000;
    server api3:8000;
}

server {
    listen 80;

    location / {
        proxy_pass http://llm_helpdesk;
    }
}
```

---

## 🧪 Testing Deployment

### Health Checks

```bash
# API health
curl https://your-domain.com/health

# Expected response
{"status": "healthy", "timestamp": "2024-01-01T00:00:00"}
```

### Load Testing

```bash
# Install locust
pip install locust

# Run load test
locust -f tests/load_test.py --host https://your-domain.com
```

### Smoke Tests

```bash
# Test chat endpoint
curl -X POST https://your-domain.com/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!"}'

# Test metrics
curl https://your-domain.com/metrics?days=7
```

---

## 🆘 Troubleshooting

### Common Issues

**1. API key not found**
```bash
# Check environment
echo $OPENAI_API_KEY

# Set if missing
export OPENAI_API_KEY=sk-...
```

**2. ChromaDB persistence issues**
```python
# Ensure path exists
os.makedirs(settings.vector_db_path, exist_ok=True)

# Check permissions
ls -la data/vector_db
```

**3. Port already in use**
```bash
# Find process
lsof -i :8000

# Kill process
kill -9 <PID>
```

**4. Module not found**
```bash
# Verify installation
pip list | grep langchain

# Reinstall
pip install -r requirements.txt --force-reinstall
```

---

## 📞 Support

For deployment issues:
1. Check logs: `docker logs <container-id>`
2. Review documentation
3. Open an issue on GitHub
4. Contact: support@example.com

---

*Last updated: [Date]*
