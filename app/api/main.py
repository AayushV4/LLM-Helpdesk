"""
FastAPI backend for the LLM Helpdesk system.
"""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict
from app.agents.helpdesk_agent import get_agent
from app.guardrails.content_filter import get_content_filter
from app.monitoring.metrics import get_metrics_collector
from app.models.database import init_db, get_db, Conversation
from sqlalchemy.orm import Session
import uuid
from datetime import datetime

# Initialize FastAPI app
app = FastAPI(
    title="LLM Helpdesk API",
    description="Customer service chatbot for Events & Tourism",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database and services on startup."""
    init_db()
    print("✅ Database initialized")
    print("✅ LLM Helpdesk API is ready!")


# Request/Response models
class ChatRequest(BaseModel):
    """Chat request model."""
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Chat response model."""
    response: str
    session_id: str
    intent: str
    response_time: float
    needs_escalation: bool
    metadata: Optional[Dict] = None


class FeedbackRequest(BaseModel):
    """Feedback request model."""
    conversation_id: int
    score: int  # 1-5
    text: Optional[str] = None


class MetricsResponse(BaseModel):
    """Metrics response model."""
    resolution_rate: float
    deflection_rate: float
    average_response_time: float
    intent_distribution: Dict[str, int]
    feedback_stats: Dict


# API Endpoints
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "LLM Helpdesk API",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    """
    Process a chat message and return response.

    Args:
        request: Chat request with message and optional session_id
        db: Database session

    Returns:
        ChatResponse with bot reply and metadata
    """
    # Generate session ID if not provided
    session_id = request.session_id or f"session_{uuid.uuid4().hex[:12]}"

    # Get services
    content_filter = get_content_filter()
    agent = get_agent()
    metrics = get_metrics_collector()

    # Check input safety
    is_safe, warning, filter_metadata = content_filter.check_input(request.message)

    if not is_safe:
        return ChatResponse(
            response=warning,
            session_id=session_id,
            intent="blocked",
            response_time=0.0,
            needs_escalation=False,
            metadata=filter_metadata
        )

    # Add PII warning to response if needed
    pii_warning = warning if warning else None

    # Process message with agent
    result = agent.process_message(request.message, session_id)

    # Check output safety
    is_output_safe, filtered_response = content_filter.check_output(result['response'])

    if pii_warning:
        filtered_response = pii_warning + "\n\n" + filtered_response

    # Check if escalation needed
    needs_escalation = content_filter.should_escalate(request.message, result['intent'])

    if needs_escalation:
        filtered_response += "\n\n⚠️ This conversation requires human assistance. A support agent will be with you shortly."

    # Determine if query was resolved
    resolved = result['success'] and not needs_escalation
    deflected = resolved  # If resolved by bot, it's deflected from human

    # Log conversation
    metrics.log_conversation(
        session_id=session_id,
        user_message=request.message,
        bot_response=filtered_response,
        intent=result['intent'],
        response_time=result['response_time'],
        resolved=resolved,
        deflected=deflected,
        metadata={**filter_metadata, **result}
    )

    return ChatResponse(
        response=filtered_response,
        session_id=session_id,
        intent=result['intent'],
        response_time=result['response_time'],
        needs_escalation=needs_escalation,
        metadata=filter_metadata
    )


@app.post("/feedback")
async def submit_feedback(request: FeedbackRequest):
    """
    Submit feedback for a conversation.

    Args:
        request: Feedback request with conversation_id, score, and optional text

    Returns:
        Success message
    """
    if request.score < 1 or request.score > 5:
        raise HTTPException(status_code=400, detail="Score must be between 1 and 5")

    metrics = get_metrics_collector()
    metrics.add_feedback(request.conversation_id, request.score, request.text)

    return {"message": "Feedback submitted successfully", "conversation_id": request.conversation_id}


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics(days: int = 7):
    """
    Get system metrics for the dashboard.

    Args:
        days: Number of days to look back (default 7)

    Returns:
        MetricsResponse with all metrics
    """
    metrics = get_metrics_collector()
    data = metrics.get_dashboard_metrics(days)

    return MetricsResponse(**data)


@app.get("/conversations/{session_id}")
async def get_conversation_history(session_id: str, db: Session = Depends(get_db)):
    """
    Get conversation history for a session.

    Args:
        session_id: Session identifier
        db: Database session

    Returns:
        List of conversations
    """
    conversations = db.query(Conversation).filter(
        Conversation.session_id == session_id
    ).order_by(Conversation.created_at).all()

    return {
        "session_id": session_id,
        "count": len(conversations),
        "conversations": [
            {
                "id": c.id,
                "user_message": c.user_message,
                "bot_response": c.bot_response,
                "intent": c.intent,
                "resolved": c.resolved,
                "response_time": c.response_time,
                "timestamp": c.created_at.isoformat()
            }
            for c in conversations
        ]
    }


if __name__ == "__main__":
    import uvicorn
    from config.settings import settings

    uvicorn.run(
        "app.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )
