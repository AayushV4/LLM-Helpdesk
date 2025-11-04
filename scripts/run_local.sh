#!/bin/bash

# Local development startup script

echo "🚀 Starting LLM Helpdesk (Local Development)"
echo "=============================================="

# Check Python version
python_version=$(python --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  Warning: Virtual environment not activated!"
    echo "Run: source venv/bin/activate"
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo "Run: cp .env.example .env"
    echo "Then edit .env with your OpenAI API key"
    exit 1
fi

# Initialize data if needed
if [ ! -f data/helpdesk.db ]; then
    echo "📊 Initializing database and loading sample data..."
    python scripts/setup_data.py
fi

echo ""
echo "Starting services..."
echo "===================="
echo ""

# Function to kill background processes on exit
cleanup() {
    echo ""
    echo "Shutting down services..."
    kill $API_PID $CHAT_PID $DASHBOARD_PID 2>/dev/null
    exit 0
}

trap cleanup SIGINT SIGTERM

# Start API server
echo "▶️  Starting API server on http://localhost:8000"
python -m app.api.main &
API_PID=$!

# Wait for API to be ready
sleep 3

# Start Chat Interface
echo "▶️  Starting Chat Interface on http://localhost:8501"
streamlit run dashboards/chat_interface.py --server.port 8501 &
CHAT_PID=$!

# Start Analytics Dashboard
echo "▶️  Starting Analytics Dashboard on http://localhost:8502"
streamlit run dashboards/main_dashboard.py --server.port 8502 &
DASHBOARD_PID=$!

echo ""
echo "✅ All services started!"
echo "======================="
echo ""
echo "Access points:"
echo "  • API:        http://localhost:8000"
echo "  • API Docs:   http://localhost:8000/docs"
echo "  • Chat:       http://localhost:8501"
echo "  • Dashboard:  http://localhost:8502"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Wait for all background processes
wait
