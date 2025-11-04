# 🚀 Quick Start Guide

Get up and running with the LLM Helpdesk in 5 minutes!

## Prerequisites

- Python 3.9 or higher
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd LLM-helpdesk
```

### 2. Set Up Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env file and add your OpenAI API key
# OPENAI_API_KEY=sk-your-key-here
```

### 5. Initialize Data

```bash
python scripts/setup_data.py
```

## Running the Application

### Option 1: All-in-One Script (Recommended)

```bash
./scripts/run_local.sh
```

This starts:
- API server at http://localhost:8000
- Chat interface at http://localhost:8501
- Analytics dashboard at http://localhost:8502

### Option 2: Individual Services

**Terminal 1 - API Server:**
```bash
python -m app.api.main
```

**Terminal 2 - Chat Interface:**
```bash
streamlit run dashboards/chat_interface.py
```

**Terminal 3 - Analytics Dashboard:**
```bash
streamlit run dashboards/main_dashboard.py --server.port 8502
```

## Testing

### 1. Test the API

```bash
# Health check
curl http://localhost:8000/health

# Send a message
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What events are happening this weekend?"}'
```

### 2. Test the Chat Interface

1. Open http://localhost:8501
2. Try these sample queries:
   - "What's your refund policy?"
   - "Show me upcoming events"
   - "I want to buy 2 VIP tickets for the music festival"

### 3. View Analytics

Open http://localhost:8502 to see:
- Resolution rate
- Deflection rate
- Average response time
- Intent distribution
- Feedback stats

## Next Steps

- **Customize**: Edit `data/sample_faqs.json` with your own FAQs
- **Add Events**: Update `data/sample_events.json` with your events
- **Deploy**: See [DEPLOYMENT.md](DEPLOYMENT.md) for deployment options
- **Learn More**: Read the full [README.md](../README.md)

## Troubleshooting

### "No module named 'app'"
```bash
# Make sure you're in the project root directory
pwd  # Should show .../LLM-helpdesk

# Reinstall dependencies
pip install -r requirements.txt
```

### "OpenAI API key not found"
```bash
# Check your .env file
cat .env | grep OPENAI_API_KEY

# Make sure the key starts with 'sk-'
```

### "Port already in use"
```bash
# Find the process using the port
lsof -i :8000  # Or :8501, :8502

# Kill the process
kill -9 <PID>
```

### "ChromaDB error"
```bash
# Delete and recreate the vector database
rm -rf data/vector_db
python scripts/setup_data.py
```

## Getting Help

- **Documentation**: See [docs/](.) for detailed guides
- **Issues**: Report bugs on GitHub
- **Discussions**: Ask questions in GitHub Discussions

---

Happy chatting! 🤖
