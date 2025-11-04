"""
Load testing with Locust for LLM Helpdesk API.
"""
from locust import HttpUser, task, between
import random


class HelpdeskUser(HttpUser):
    """Simulated user for load testing."""

    wait_time = between(1, 3)  # Wait 1-3 seconds between requests

    # Sample messages for testing
    messages = [
        "What events are happening this weekend?",
        "What's your refund policy?",
        "I want to buy 2 tickets for the music festival",
        "Is parking available?",
        "When does the gate open?",
        "Can I bring food?",
        "Do you offer group discounts?",
        "How do I contact support?",
        "What's the cancellation policy?",
        "Are children allowed?"
    ]

    def on_start(self):
        """Called when a simulated user starts."""
        self.session_id = f"load_test_{random.randint(1000, 9999)}"

    @task(10)
    def send_chat_message(self):
        """Send a chat message (weighted 10x)."""
        message = random.choice(self.messages)
        self.client.post("/chat", json={
            "message": message,
            "session_id": self.session_id
        })

    @task(2)
    def get_metrics(self):
        """Get metrics (weighted 2x)."""
        self.client.get("/metrics-data?days=7")

    @task(1)
    def health_check(self):
        """Health check (weighted 1x)."""
        self.client.get("/health")

    @task(1)
    def get_conversation_history(self):
        """Get conversation history (weighted 1x)."""
        self.client.get(f"/conversations/{self.session_id}")
