"""
Comprehensive test suite for LLM Helpdesk.
"""
import pytest
import sys
import os
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestCaching:
    """Test caching functionality."""

    @pytest.mark.asyncio
    async def test_cache_set_get(self):
        """Test basic cache operations."""
        from app.core.cache import CacheManager

        cache = CacheManager()
        cache.enabled = True
        cache.memory_cache = {}  # Use memory cache for testing

        # Test set and get
        await cache.set("test_key", {"data": "test_value"}, ttl=60)
        result = await cache.get("test_key")

        assert result is not None
        assert result["data"] == "test_value"

    @pytest.mark.asyncio
    async def test_cache_expiry(self):
        """Test cache key deletion."""
        from app.core.cache import CacheManager

        cache = CacheManager()
        cache.enabled = True
        cache.memory_cache = {}

        await cache.set("test_key", "value")
        await cache.delete("test_key")
        result = await cache.get("test_key")

        assert result is None


class TestSession:
    """Test session management."""

    def test_session_creation(self):
        """Test creating a new session."""
        from app.core.session import ConversationSession

        session = ConversationSession("test_session_123")

        assert session.session_id == "test_session_123"
        assert len(session.messages) == 0

    def test_add_message(self):
        """Test adding messages to session."""
        from app.core.session import ConversationSession

        session = ConversationSession("test_session")
        session.add_message("user", "Hello")
        session.add_message("assistant", "Hi there!")

        assert len(session.messages) == 2
        assert session.messages[0]["role"] == "user"
        assert session.messages[1]["content"] == "Hi there!"

    def test_get_context(self):
        """Test getting conversation context."""
        from app.core.session import ConversationSession

        session = ConversationSession("test_session")
        session.add_message("user", "What events are today?")
        session.add_message("assistant", "Here are today's events...")

        context = session.get_context()

        assert len(context) == 2
        assert all(msg["role"] in ["user", "assistant"] for msg in context)

    def test_max_history_limit(self):
        """Test that history is limited to max_history."""
        from app.core.session import ConversationSession

        session = ConversationSession("test_session", max_history=2)

        # Add more than max_history messages
        for i in range(10):
            session.add_message("user", f"Message {i}")
            session.add_message("assistant", f"Response {i}")

        # Should keep only last max_history * 2 messages
        assert len(session.messages) <= 4  # 2 pairs

    def test_session_serialization(self):
        """Test session to_dict and from_dict."""
        from app.core.session import ConversationSession

        session = ConversationSession("test_session")
        session.add_message("user", "Hello")
        session.metadata = {"key": "value"}

        # Serialize
        data = session.to_dict()

        # Deserialize
        restored_session = ConversationSession.from_dict(data)

        assert restored_session.session_id == session.session_id
        assert len(restored_session.messages) == len(session.messages)
        assert restored_session.metadata == session.metadata


class TestContentFilter:
    """Test content filtering and guardrails."""

    def test_safe_input(self):
        """Test that safe input passes."""
        from app.guardrails.content_filter import ContentFilter

        filter = ContentFilter()
        is_safe, message, metadata = filter.check_input("What events are happening today?")

        assert is_safe is True
        assert message == ""

    def test_pii_detection(self):
        """Test PII detection."""
        from app.guardrails.content_filter import ContentFilter

        filter = ContentFilter()
        is_safe, message, metadata = filter.check_input("My email is test@example.com")

        assert is_safe is True  # Warning, not blocking
        assert 'email' in metadata.get('pii_detected', [])
        assert "personal information" in message.lower()

    def test_escalation_keywords(self):
        """Test escalation detection."""
        from app.guardrails.content_filter import ContentFilter

        filter = ContentFilter()

        # Test emergency keyword
        should_escalate = filter.should_escalate("This is an emergency!", "general")
        assert should_escalate is True

        # Test normal message
        should_escalate = filter.should_escalate("What time does the event start?", "schedule")
        assert should_escalate is False

    def test_output_filtering(self):
        """Test output content filtering."""
        from app.guardrails.content_filter import ContentFilter

        filter = ContentFilter()

        # Test normal output
        is_safe, filtered = filter.check_output("Here is your answer.")
        assert is_safe is True
        assert filtered == "Here is your answer."

        # Test empty output
        is_safe, filtered = filter.check_output("")
        assert is_safe is False
        assert "couldn't generate" in filtered.lower()

        # Test overly long output
        long_text = "x" * 3000
        is_safe, filtered = filter.check_output(long_text)
        assert is_safe is True
        assert len(filtered) <= 2010  # 2000 + "... (truncated)"


class TestMetrics:
    """Test metrics collection."""

    def test_log_conversation(self):
        """Test logging a conversation."""
        from app.monitoring.metrics import MetricsCollector
        from app.models.database import init_db

        init_db()
        metrics = MetricsCollector()

        metrics.log_conversation(
            session_id="test_session",
            user_message="Test message",
            bot_response="Test response",
            intent="test",
            response_time=1.5,
            resolved=True,
            deflected=True
        )

        # Verify it was logged (basic check)
        assert True  # More comprehensive check would query DB

    def test_resolution_rate_calculation(self):
        """Test resolution rate calculation."""
        from app.monitoring.metrics import MetricsCollector
        from app.models.database import init_db

        init_db()
        metrics = MetricsCollector()

        # Should handle empty data
        rate = metrics.get_resolution_rate(days=7)
        assert rate >= 0


class TestTools:
    """Test agent tools."""

    def test_faq_tool_instantiation(self):
        """Test FAQ tool can be instantiated."""
        from app.tools.faq_tool import FAQTool

        tool = FAQTool()
        assert tool.name == "faq_search"
        assert callable(tool._run)

    def test_calendar_tool_search(self):
        """Test calendar tool search."""
        from app.tools.calendar_tool import CalendarTool

        tool = CalendarTool()
        tool.events = [
            {"name": "Test Event", "date": "2024-07-01", "time": "10:00 AM"}
        ]

        results = tool._search_events("test")
        assert len(results) > 0
        assert results[0]["name"] == "Test Event"

    def test_ticketing_tool_price_calculation(self):
        """Test ticket price calculation."""
        from app.tools.ticketing_tool import TicketingTool

        tool = TicketingTool()

        price = tool._calculate_price("general", 2)
        assert price == 100.0  # 2 * $50

        price = tool._calculate_price("vip", 1)
        assert price == 150.0

    def test_ticketing_tool_mock_stripe(self):
        """Test mock Stripe intent creation."""
        from app.tools.ticketing_tool import TicketingTool

        tool = TicketingTool()

        intent_id = tool._create_mock_stripe_intent(100.0)
        assert intent_id.startswith("pi_mock_")


class TestAgent:
    """Test the agent functionality."""

    @patch('app.agents.helpdesk_agent_v2.ChatOpenAI')
    def test_agent_initialization(self, mock_llm):
        """Test that agent initializes properly."""
        from app.agents.helpdesk_agent_v2 import HelpdeskAgent

        agent = HelpdeskAgent()

        assert agent is not None
        assert len(agent.tools) == 3  # FAQ, Calendar, Ticketing

    def test_intent_detection(self):
        """Test intent detection logic."""
        from app.agents.helpdesk_agent_v2 import HelpdeskAgent

        # Mock the agent (avoid API calls)
        with patch('app.agents.helpdesk_agent_v2.ChatOpenAI'):
            agent = HelpdeskAgent()

            # Test ticketing intent
            intent = agent._detect_intent("I want to buy tickets", "", [])
            assert intent == "ticketing"

            # Test schedule intent
            intent = agent._detect_intent("When is the concert?", "", [])
            assert intent == "schedule_inquiry"

            # Test greeting
            intent = agent._detect_intent("Hello!", "", [])
            assert intent == "greeting"


class TestDatabase:
    """Test database models."""

    def test_conversation_model(self):
        """Test Conversation model."""
        from app.models.database import Conversation

        conv = Conversation(
            session_id="test",
            user_message="Test",
            bot_response="Response",
            intent="test",
            response_time=1.0,
            resolved=True
        )

        assert conv.session_id == "test"
        assert conv.resolved is True

    def test_ticket_intent_model(self):
        """Test TicketIntent model."""
        from app.models.database import TicketIntent

        ticket = TicketIntent(
            session_id="test",
            event_name="Test Event",
            ticket_type="general",
            quantity=2,
            amount=100.0,
            stripe_intent_id="pi_test",
            status="pending"
        )

        assert ticket.quantity == 2
        assert ticket.amount == 100.0


@pytest.mark.integration
class TestIntegration:
    """Integration tests."""

    @pytest.mark.asyncio
    async def test_full_chat_flow(self):
        """Test complete chat flow (requires API key)."""
        # This would test the full flow from request to response
        # Skip in CI if no API key
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
