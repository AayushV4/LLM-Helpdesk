"""
Session management with conversation history and context.
"""
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from app.core.cache import get_cache_manager
import json
import logging

logger = logging.getLogger(__name__)


class ConversationSession:
    """Manages conversation sessions with memory."""

    def __init__(self, session_id: str, max_history: int = 10):
        """
        Initialize conversation session.

        Args:
            session_id: Unique session identifier
            max_history: Maximum number of messages to keep in context
        """
        self.session_id = session_id
        self.max_history = max_history
        self.messages: List[Dict] = []
        self.metadata: Dict = {}
        self.created_at = datetime.utcnow()
        self.last_activity = datetime.utcnow()

    def add_message(self, role: str, content: str, metadata: Optional[Dict] = None):
        """
        Add a message to the conversation.

        Args:
            role: Message role (user, assistant, system)
            content: Message content
            metadata: Optional metadata
        """
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {}
        }
        self.messages.append(message)

        # Keep only max_history messages
        if len(self.messages) > self.max_history * 2:  # *2 for user+assistant pairs
            self.messages = self.messages[-self.max_history * 2:]

        self.last_activity = datetime.utcnow()

    def get_context(self, include_system: bool = False) -> List[Dict]:
        """
        Get conversation context for LLM.

        Args:
            include_system: Whether to include system messages

        Returns:
            List of messages formatted for LLM
        """
        if include_system:
            return self.messages
        return [m for m in self.messages if m["role"] != "system"]

    def get_summary(self) -> Dict:
        """Get session summary."""
        return {
            "session_id": self.session_id,
            "message_count": len(self.messages),
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "duration_minutes": (datetime.utcnow() - self.created_at).total_seconds() / 60,
            "metadata": self.metadata
        }

    def to_dict(self) -> Dict:
        """Serialize session to dict."""
        return {
            "session_id": self.session_id,
            "messages": self.messages,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat()
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'ConversationSession':
        """Deserialize session from dict."""
        session = cls(data["session_id"])
        session.messages = data.get("messages", [])
        session.metadata = data.get("metadata", {})
        session.created_at = datetime.fromisoformat(data["created_at"])
        session.last_activity = datetime.fromisoformat(data["last_activity"])
        return session


class SessionManager:
    """Manages conversation sessions with persistence."""

    def __init__(self, ttl: int = 3600):
        """
        Initialize session manager.

        Args:
            ttl: Session time-to-live in seconds (default 1 hour)
        """
        self.ttl = ttl
        self.sessions: Dict[str, ConversationSession] = {}

    async def get_session(self, session_id: str) -> ConversationSession:
        """
        Get or create a session.

        Args:
            session_id: Session identifier

        Returns:
            ConversationSession instance
        """
        # Try to get from memory
        if session_id in self.sessions:
            return self.sessions[session_id]

        # Try to get from cache
        cache = await get_cache_manager()
        cached_data = await cache.get(f"session:{session_id}")

        if cached_data:
            session = ConversationSession.from_dict(cached_data)
            self.sessions[session_id] = session
            return session

        # Create new session
        session = ConversationSession(session_id)
        self.sessions[session_id] = session
        await self._save_session(session)
        return session

    async def _save_session(self, session: ConversationSession):
        """Save session to cache."""
        cache = await get_cache_manager()
        await cache.set(
            f"session:{session.session_id}",
            session.to_dict(),
            ttl=self.ttl
        )

    async def update_session(self, session: ConversationSession):
        """Update session in cache."""
        self.sessions[session.session_id] = session
        await self._save_session(session)

    async def delete_session(self, session_id: str):
        """Delete a session."""
        self.sessions.pop(session_id, None)
        cache = await get_cache_manager()
        await cache.delete(f"session:{session_id}")

    async def cleanup_expired(self):
        """Clean up expired sessions from memory."""
        cutoff = datetime.utcnow() - timedelta(seconds=self.ttl)
        expired = [
            sid for sid, session in self.sessions.items()
            if session.last_activity < cutoff
        ]
        for sid in expired:
            self.sessions.pop(sid, None)


# Singleton instance
_session_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    """Get or create session manager singleton."""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
