"""
Monitoring and metrics tracking for the helpdesk system.
"""
from app.models.database import SessionLocal, Conversation, SystemMetrics
from sqlalchemy import func
from datetime import datetime, timedelta
from typing import Dict, List


class MetricsCollector:
    """Collects and calculates system metrics."""

    def __init__(self):
        """Initialize metrics collector."""
        self.db = SessionLocal()

    def log_conversation(self, session_id: str, user_message: str, bot_response: str,
                        intent: str, response_time: float, resolved: bool = False,
                        deflected: bool = False, metadata: Dict = None):
        """
        Log a conversation to the database.

        Args:
            session_id: Unique session identifier
            user_message: User's message
            bot_response: Bot's response
            intent: Detected intent
            response_time: Response time in seconds
            resolved: Whether the query was resolved
            deflected: Whether query was deflected from human agent
            metadata: Additional metadata
        """
        conversation = Conversation(
            session_id=session_id,
            user_message=user_message,
            bot_response=bot_response,
            intent=intent,
            response_time=response_time,
            resolved=resolved,
            deflected=deflected,
            metadata=metadata
        )
        self.db.add(conversation)
        self.db.commit()

    def add_feedback(self, conversation_id: int, score: int, text: str = None):
        """
        Add user feedback to a conversation.

        Args:
            conversation_id: ID of the conversation
            score: Feedback score (1-5)
            text: Optional feedback text
        """
        conversation = self.db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()

        if conversation:
            conversation.feedback_score = score
            conversation.feedback_text = text
            self.db.commit()

    def get_resolution_rate(self, days: int = 7) -> float:
        """
        Calculate resolution rate (% of queries marked as resolved).

        Args:
            days: Number of days to look back

        Returns:
            Resolution rate as percentage
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        total = self.db.query(Conversation).filter(
            Conversation.created_at >= cutoff_date
        ).count()

        if total == 0:
            return 0.0

        resolved = self.db.query(Conversation).filter(
            Conversation.created_at >= cutoff_date,
            Conversation.resolved == True
        ).count()

        return (resolved / total) * 100

    def get_deflection_rate(self, days: int = 7) -> float:
        """
        Calculate deflection rate (% of queries handled without human intervention).

        Args:
            days: Number of days to look back

        Returns:
            Deflection rate as percentage
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        total = self.db.query(Conversation).filter(
            Conversation.created_at >= cutoff_date
        ).count()

        if total == 0:
            return 0.0

        deflected = self.db.query(Conversation).filter(
            Conversation.created_at >= cutoff_date,
            Conversation.deflected == True
        ).count()

        return (deflected / total) * 100

    def get_average_response_time(self, days: int = 7) -> float:
        """
        Calculate average first response time.

        Args:
            days: Number of days to look back

        Returns:
            Average response time in seconds
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        avg_time = self.db.query(func.avg(Conversation.response_time)).filter(
            Conversation.created_at >= cutoff_date
        ).scalar()

        return avg_time or 0.0

    def get_intent_distribution(self, days: int = 7) -> Dict[str, int]:
        """
        Get distribution of intents.

        Args:
            days: Number of days to look back

        Returns:
            Dict mapping intent to count
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        results = self.db.query(
            Conversation.intent,
            func.count(Conversation.id)
        ).filter(
            Conversation.created_at >= cutoff_date
        ).group_by(Conversation.intent).all()

        return {intent: count for intent, count in results}

    def get_feedback_stats(self, days: int = 7) -> Dict:
        """
        Get feedback statistics.

        Args:
            days: Number of days to look back

        Returns:
            Dict with feedback stats
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        conversations_with_feedback = self.db.query(Conversation).filter(
            Conversation.created_at >= cutoff_date,
            Conversation.feedback_score.isnot(None)
        ).all()

        if not conversations_with_feedback:
            return {
                'average_score': 0.0,
                'total_feedback': 0,
                'distribution': {}
            }

        scores = [c.feedback_score for c in conversations_with_feedback]
        avg_score = sum(scores) / len(scores)

        distribution = {}
        for score in range(1, 6):
            distribution[score] = scores.count(score)

        return {
            'average_score': avg_score,
            'total_feedback': len(conversations_with_feedback),
            'distribution': distribution
        }

    def get_dashboard_metrics(self, days: int = 7) -> Dict:
        """
        Get all metrics for dashboard.

        Args:
            days: Number of days to look back

        Returns:
            Dict with all metrics
        """
        return {
            'resolution_rate': self.get_resolution_rate(days),
            'deflection_rate': self.get_deflection_rate(days),
            'average_response_time': self.get_average_response_time(days),
            'intent_distribution': self.get_intent_distribution(days),
            'feedback_stats': self.get_feedback_stats(days)
        }


# Singleton instance
_metrics = None


def get_metrics_collector() -> MetricsCollector:
    """Get or create metrics collector singleton."""
    global _metrics
    if _metrics is None:
        _metrics = MetricsCollector()
    return _metrics
