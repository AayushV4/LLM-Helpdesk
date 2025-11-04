# 🎫 LLM Helpdesk for Events & Tourism

A production-ready AI-powered customer service chatbot for events and tourism, built with LangChain, FastAPI, and Streamlit. Features FAQ retrieval, event scheduling, ticket purchasing, and comprehensive monitoring - all deployable on free/low-cost platforms.

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 🌟 Features

### Core Functionality
- **🤖 Intelligent Agent**: LangChain-powered agent with multiple specialized tools
- **📚 FAQ Retrieval**: Vector database (ChromaDB) for semantic search of policies and information
- **📅 Event Calendar**: Smart event search by date, name, or category
- **🎟️ Ticket Purchasing**: Mock Stripe integration for handling ticket transactions
- **🛡️ Content Safety**: Guardrails for PII detection and inappropriate content filtering
- **📊 Real-time Monitoring**: Track resolution rates, deflection %, and response times

### Analytics Dashboard
- **Resolution Rate**: % of queries successfully resolved
- **Deflection Rate**: % handled without human intervention
- **Average Response Time**: First response latency tracking
- **Intent Distribution**: Breakdown of query types
- **Feedback Analysis**: User satisfaction ratings and trends

### Cost Optimization
- Uses **free/low-cost** services throughout
- Estimated monthly cost: **$10-15 USD** for moderate usage
- Can run **100% locally** for $0 operational cost

## 🏗️ Architecture

```
┌─────────────────┐
│  User Interface │
│   (Streamlit)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   FastAPI API   │
│   + Guardrails  │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌──────────┐
│LangChain│ │ Vector DB│
│ Agent   │ │(ChromaDB)│
└────┬───┘ └──────────┘
     │
  ┌──┴──────────┬──────────┐
  ▼             ▼          ▼
┌─────┐    ┌────────┐  ┌────────┐
│ FAQ │    │Calendar│  │Tickets │
│Tool │    │  Tool  │  │  Tool  │
└─────┘    └────────┘  └────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.9 or higher
- OpenAI API key (get one at https://platform.openai.com/)

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd LLM-helpdesk
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

5. **Initialize the database and load sample data**
```bash
python scripts/setup_data.py
```

### Running the System

#### Option 1: All-in-One (Recommended for Testing)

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
streamlit run dashboards/main_dashboard.py
```

#### Option 2: Access via API

```python
import requests

response = requests.post(
    "http://localhost:8000/chat",
    json={"message": "What events are happening this weekend?"}
)
print(response.json()['response'])
```

### Access Points

- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Chat Interface**: http://localhost:8501
- **Analytics Dashboard**: http://localhost:8502

## 📁 Project Structure

```
LLM-helpdesk/
├── app/
│   ├── agents/          # LangChain agent implementation
│   │   └── helpdesk_agent.py
│   ├── tools/           # Agent tools (FAQ, Calendar, Tickets)
│   │   ├── faq_tool.py
│   │   ├── calendar_tool.py
│   │   └── ticketing_tool.py
│   ├── models/          # Database and vector store models
│   │   ├── database.py
│   │   └── vector_store.py
│   ├── api/             # FastAPI application
│   │   └── main.py
│   ├── guardrails/      # Content filtering and safety
│   │   └── content_filter.py
│   └── monitoring/      # Metrics and analytics
│       └── metrics.py
├── config/              # Configuration management
│   └── settings.py
├── dashboards/          # Streamlit dashboards
│   ├── chat_interface.py
│   └── main_dashboard.py
├── data/                # Data files and vector DB
│   ├── sample_faqs.json
│   └── sample_events.json
├── scripts/             # Utility scripts
│   └── setup_data.py
├── tests/               # Test files
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variables template
└── README.md
```

## 🔧 Configuration

### Environment Variables

```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-...           # Your OpenAI API key
OPENAI_MODEL=gpt-3.5-turbo      # Model to use

# Vector DB
VECTOR_DB_PATH=./data/vector_db
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# API Settings
API_HOST=0.0.0.0
API_PORT=8000

# Monitoring
LOG_LEVEL=INFO
ENABLE_FEEDBACK=true
```

### Customizing for Your Data

1. **FAQs**: Edit `data/sample_faqs.json` or create your own JSON file
2. **Events**: Update `data/sample_events.json` with your event data
3. **Policies**: Modify the system prompt in `app/agents/helpdesk_agent.py`

## 📊 Monitoring & Metrics

### Key Metrics Tracked

| Metric | Description | Target |
|--------|-------------|--------|
| Resolution Rate | % of queries marked as resolved | >70% |
| Deflection Rate | % handled without human intervention | >60% |
| Avg Response Time | Time to first response | <2s |
| Feedback Score | User satisfaction rating | >4.0/5.0 |

### Accessing Metrics

- **Dashboard**: View real-time metrics at http://localhost:8502
- **API**: GET `/metrics?days=7` for programmatic access
- **Database**: Query SQLite database directly for custom analytics

## 🎯 Use Cases

### Visitor Queries
- "What events are happening this weekend?"
- "What's your refund policy?"
- "Is parking available?"
- "Are children allowed?"

### Vendor Support
- "How do I become a vendor?"
- "What are the booth rental fees?"
- "When do I need to setup?"

### Ticket Purchases
- "I want to buy 2 VIP tickets for the music festival"
- "Can I upgrade my ticket?"
- "Do you offer group discounts?"

## 💰 Cost Breakdown

### Monthly Costs (Moderate Usage)

| Service | Tier | Cost |
|---------|------|------|
| OpenAI API | Pay-as-you-go | ~$10-15/month* |
| ChromaDB | Self-hosted | $0 |
| FastAPI | Self-hosted | $0 |
| Streamlit | Local/Community Cloud | $0 |
| SQLite | Local | $0 |
| **Total** | | **~$10-15/month** |

*Based on ~1000 conversations/month with gpt-3.5-turbo

### Free Deployment Options

1. **Hugging Face Spaces**: Free hosting for Streamlit apps
2. **Railway**: Free tier includes 500 hours/month
3. **Render**: Free tier for web services
4. **Fly.io**: Free tier includes shared CPU

### Running 100% Free

- Use **Ollama** with local models (Llama 2, Mistral)
- Host on your own hardware or free tiers
- Total operational cost: **$0**

## 🧪 Testing

### Run Tests
```bash
pytest tests/ -v
```

### Manual Testing
Use the chat interface to test various scenarios:
1. FAQ queries
2. Event searches
3. Ticket purchases
4. Edge cases (PII, escalations)

## 🚢 Deployment

### Deploy to Hugging Face Spaces

1. Create a new Space on Hugging Face
2. Push your code to the Space repository
3. Add your `OPENAI_API_KEY` to Space secrets
4. The app will automatically deploy

### Deploy to Railway

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and initialize
railway login
railway init

# Add environment variables
railway variables set OPENAI_API_KEY=sk-...

# Deploy
railway up
```

### Deploy with Docker

```dockerfile
# Dockerfile provided in repository
docker build -t llm-helpdesk .
docker run -p 8000:8000 -p 8501:8501 llm-helpdesk
```

## 🔐 Security & Privacy

- **PII Detection**: Automatically warns users about sharing sensitive data
- **Content Filtering**: Blocks inappropriate content
- **Input Validation**: Sanitizes user inputs
- **Rate Limiting**: Prevents abuse (configurable)
- **No Data Retention**: Conversations can be configured to expire

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## 📝 License

MIT License - see LICENSE file for details

## 🆘 Support

- **Issues**: GitHub Issues
- **Discussions**: GitHub Discussions
- **Email**: support@example.com

## 🎓 Learning Resources

- [LangChain Documentation](https://python.langchain.com/)
- [FastAPI Tutorial](https://fastapi.tiangolo.com/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [ChromaDB Guide](https://docs.trychroma.com/)

## 🙏 Acknowledgments

Built for the Vector Digital Talent Hub initiative.

## 📈 Roadmap

- [ ] Multi-language support
- [ ] Voice interface integration
- [ ] SMS/WhatsApp integration
- [ ] Advanced analytics with LangSmith
- [ ] A/B testing framework
- [ ] Custom model fine-tuning

---

**Made with ❤️ for the Events & Tourism Industry**
