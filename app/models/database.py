"""
Database models for conversation tracking, monitoring, and feedback.
"""
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config.settings import settings

Base = declarative_base()


class Conversation(Base):
    """Track all conversations for monitoring and analytics."""
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    user_message = Column(Text)
    bot_response = Column(Text)
    intent = Column(String, nullable=True)
    resolved = Column(Boolean, default=False)
    deflected = Column(Boolean, default=False)  # Deflected from human agent
    response_time = Column(Float)  # in seconds
    feedback_score = Column(Integer, nullable=True)  # 1-5 rating
    feedback_text = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    metadata = Column(JSON, nullable=True)


class TicketIntent(Base):
    """Track ticketing intents and mock transactions."""
    __tablename__ = "ticket_intents"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    event_name = Column(String)
    ticket_type = Column(String)
    quantity = Column(Integer)
    amount = Column(Float)
    stripe_intent_id = Column(String)  # Mock Stripe ID
    status = Column(String)  # pending, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)


class SystemMetrics(Base):
    """Track system-level metrics for monitoring."""
    __tablename__ = "system_metrics"

    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String, index=True)
    metric_value = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)


# Database setup
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Initialize database tables."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
