#!/usr/bin/env python3
"""
Script to set up sample data for the LLM Helpdesk system.
"""
import sys
import os
import json

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.vector_store import get_vector_store
from app.models.database import init_db
from config.settings import settings

def load_faqs():
    """Load FAQ data into vector database."""
    print("📚 Loading FAQs into vector database...")

    faq_file = "./data/sample_faqs.json"

    if not os.path.exists(faq_file):
        print(f"❌ FAQ file not found: {faq_file}")
        return

    vector_store = get_vector_store()

    try:
        vector_store.load_faqs_from_file(faq_file)
        print(f"✅ Successfully loaded FAQs from {faq_file}")
    except Exception as e:
        print(f"❌ Error loading FAQs: {str(e)}")


def load_events():
    """Verify events data file exists."""
    print("📅 Checking events data...")

    events_file = "./data/sample_events.json"

    if os.path.exists(events_file):
        with open(events_file, 'r') as f:
            events = json.load(f)
            print(f"✅ Found {len(events)} sample events")
    else:
        print(f"❌ Events file not found: {events_file}")


def setup_database():
    """Initialize the database."""
    print("🗄️  Initializing database...")

    try:
        init_db()
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Error initializing database: {str(e)}")


def main():
    """Main setup function."""
    print("\n" + "="*60)
    print("LLM Helpdesk - Data Setup")
    print("="*60 + "\n")

    # Create data directory if it doesn't exist
    os.makedirs("./data", exist_ok=True)

    # Setup database
    setup_database()

    # Load FAQs
    load_faqs()

    # Check events
    load_events()

    print("\n" + "="*60)
    print("✅ Setup complete!")
    print("="*60 + "\n")

    print("Next steps:")
    print("1. Make sure you have created a .env file with your OpenAI API key")
    print("2. Run the API server: python -m app.api.main")
    print("3. Run the dashboard: streamlit run dashboards/main_dashboard.py")
    print("4. Run the chat interface: streamlit run dashboards/chat_interface.py")


if __name__ == "__main__":
    main()
