"""
Basic tests for LLM Helpdesk system.
"""
import pytest
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_imports():
    """Test that all core modules can be imported."""
    try:
        from app.agents.helpdesk_agent import HelpdeskAgent
        from app.tools.faq_tool import FAQTool
        from app.tools.calendar_tool import CalendarTool
        from app.tools.ticketing_tool import TicketingTool
        from app.models.database import Conversation
        from app.models.vector_store import VectorStore
        from app.guardrails.content_filter import ContentFilter
        from app.monitoring.metrics import MetricsCollector
        from config.settings import settings
    except ImportError as e:
        pytest.fail(f"Failed to import module: {e}")


def test_settings():
    """Test that settings can be loaded."""
    from config.settings import settings

    # Check required attributes exist
    assert hasattr(settings, 'openai_model')
    assert hasattr(settings, 'vector_db_path')
    assert hasattr(settings, 'api_host')
    assert hasattr(settings, 'api_port')


def test_content_filter():
    """Test content filter functionality."""
    from app.guardrails.content_filter import ContentFilter

    filter = ContentFilter()

    # Test safe input
    is_safe, message, metadata = filter.check_input("Hello, how are you?")
    assert is_safe is True

    # Test PII detection
    is_safe, message, metadata = filter.check_input("My email is test@example.com")
    assert is_safe is True  # PII warnings don't block
    assert 'email' in metadata.get('pii_detected', [])

    # Test escalation detection
    should_escalate = filter.should_escalate("This is an emergency!", "general")
    assert should_escalate is True


def test_database_models():
    """Test database model creation."""
    from app.models.database import Conversation, TicketIntent, SystemMetrics

    # Test Conversation model
    conv = Conversation(
        session_id="test_session",
        user_message="Test message",
        bot_response="Test response",
        intent="test",
        response_time=1.0
    )
    assert conv.session_id == "test_session"

    # Test TicketIntent model
    ticket = TicketIntent(
        session_id="test_session",
        event_name="Test Event",
        ticket_type="general",
        quantity=2,
        amount=100.0,
        stripe_intent_id="pi_test",
        status="pending"
    )
    assert ticket.amount == 100.0


def test_faq_tool():
    """Test FAQ tool instantiation."""
    from app.tools.faq_tool import FAQTool

    tool = FAQTool()
    assert tool.name == "faq_search"
    assert tool.description is not None


def test_calendar_tool():
    """Test calendar tool instantiation."""
    from app.tools.calendar_tool import CalendarTool

    tool = CalendarTool()
    assert tool.name == "event_calendar"
    assert tool.description is not None


def test_ticketing_tool():
    """Test ticketing tool functionality."""
    from app.tools.ticketing_tool import TicketingTool

    tool = TicketingTool()
    assert tool.name == "ticket_purchase"
    assert tool.description is not None

    # Test price calculation
    price = tool._calculate_price("general", 2)
    assert price == 100.0  # 2 * $50


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
