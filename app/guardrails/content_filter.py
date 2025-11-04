"""
Content filtering and guardrails for the helpdesk system.
"""
from typing import Dict, Tuple
import re


class ContentFilter:
    """Filters and validates user inputs and bot responses."""

    def __init__(self):
        """Initialize content filter with rules."""
        # Blocked patterns (basic example)
        self.blocked_patterns = [
            r'\b(spam|scam|fraud)\b',
            r'\b(hack|exploit|bypass)\b',
        ]

        # Sensitive topics that should be escalated
        self.escalation_keywords = [
            'emergency', 'urgent', 'complaint', 'refund', 'legal',
            'injured', 'accident', 'medical', 'police'
        ]

        # PII patterns to warn about
        self.pii_patterns = {
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
            'credit_card': r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b'
        }

    def check_input(self, text: str) -> Tuple[bool, str, Dict]:
        """
        Check if user input is safe and appropriate.

        Args:
            text: User input text

        Returns:
            Tuple of (is_safe, message, metadata)
        """
        text_lower = text.lower()

        # Check for blocked content
        for pattern in self.blocked_patterns:
            if re.search(pattern, text_lower):
                return False, "Your message contains inappropriate content.", {'reason': 'blocked_pattern'}

        # Check for PII (warn but don't block)
        pii_found = []
        for pii_type, pattern in self.pii_patterns.items():
            if re.search(pattern, text):
                pii_found.append(pii_type)

        # Check for escalation keywords
        needs_escalation = any(keyword in text_lower for keyword in self.escalation_keywords)

        metadata = {
            'pii_detected': pii_found,
            'needs_escalation': needs_escalation,
            'length': len(text)
        }

        if pii_found:
            warning = (
                "⚠️ Warning: I detected what might be personal information in your message. "
                "For your security, please don't share sensitive details like credit card numbers, "
                "SSN, or passwords in this chat. "
            )
            return True, warning, metadata

        return True, "", metadata

    def check_output(self, text: str) -> Tuple[bool, str]:
        """
        Check if bot output is appropriate.

        Args:
            text: Bot output text

        Returns:
            Tuple of (is_safe, filtered_text)
        """
        # Basic sanity checks
        if not text or len(text) == 0:
            return False, "I apologize, but I couldn't generate a proper response."

        if len(text) > 2000:
            # Truncate overly long responses
            text = text[:2000] + "... (truncated)"

        return True, text

    def should_escalate(self, message: str, intent: str) -> bool:
        """
        Determine if conversation should be escalated to human agent.

        Args:
            message: User message
            intent: Detected intent

        Returns:
            Boolean indicating if escalation is needed
        """
        message_lower = message.lower()

        # Escalate on certain keywords
        if any(keyword in message_lower for keyword in self.escalation_keywords):
            return True

        # Escalate if user explicitly asks for human
        if any(phrase in message_lower for phrase in ['human agent', 'speak to person', 'talk to someone']):
            return True

        return False


# Singleton instance
_filter = None


def get_content_filter() -> ContentFilter:
    """Get or create content filter singleton."""
    global _filter
    if _filter is None:
        _filter = ContentFilter()
    return _filter
