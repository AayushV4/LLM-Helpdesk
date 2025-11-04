#!/bin/bash

# Start script for LLM Helpdesk

echo "Starting LLM Helpdesk..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Warning: .env file not found. Using environment variables."
fi

# Initialize database if needed
if [ ! -f data/helpdesk.db ]; then
    echo "Initializing database..."
    python scripts/setup_data.py
fi

# Start the application based on SERVICE environment variable
if [ "$SERVICE" = "api" ]; then
    echo "Starting API server..."
    python -m app.api.main
elif [ "$SERVICE" = "chat" ]; then
    echo "Starting chat interface..."
    streamlit run dashboards/chat_interface.py --server.port 8501 --server.address 0.0.0.0
elif [ "$SERVICE" = "dashboard" ]; then
    echo "Starting analytics dashboard..."
    streamlit run dashboards/main_dashboard.py --server.port 8502 --server.address 0.0.0.0
else
    # Default: start API server
    echo "Starting API server (default)..."
    python -m app.api.main
fi
