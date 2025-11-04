"""
Enhanced FastAPI backend for LLM Helpdesk with production features.
"""
from fastapi import FastAPI, HTTPException, Depends, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, validator
from typing import Optional, Dict, List
from datetime import datetime
import time
import uuid
import io
import csv

# Prometheus and monitoring
from prometheus_client import make_asgi_app
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# App modules
from app.agents.helpdesk_agent import get_agent
from app.guardrails.content_filter import get_content_filter
from app.monitoring.metrics import get_metrics_collector
from app.models.database import init_db, get_db, Conversation
from app.core.cache import get_cache_manager
from app.core.session import get_session_manager
from app.core.logging import get_logger, RequestLogger
from app.core import metrics as prom_metrics
from config.settings import settings
from sqlalchemy.orm import Session

# Initialize logger
logger = get_logger(__name__)
request_logger = RequestLogger()

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

# Initialize FastAPI app
app = FastAPI(
    title="LLM Helpdesk API",
    description="Production-grade customer service chatbot for Events & Tourism",
    version=settings.app_version,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

# Add rate limiter to app state
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Prometheus metrics endpoint
if settings.enable_prometheus:
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)


# Middleware for request logging and metrics
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests and track metrics."""
    start_time = time.time()

    # Process request
    try:
        response = await call_next(request)
        duration = time.time() - start_time

        # Log request
        request_logger.log_request(
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration=duration,
            client=get_remote_address(request)
        )

        # Track metrics
        prom_metrics.http_requests_total.labels(
            method=request.method,
            endpoint=request.url.path,
            status_code=response.status_code
        ).inc()

        prom_metrics.http_request_duration_seconds.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(duration)

        return response
    except Exception as e:
        duration = time.time() - start_time
        request_logger.log_error(
            method=request.method,
            path=request.url.path,
            error=e
        )
        raise


# Custom exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors."""
    logger.warning("validation_error", errors=exc.errors(), body=exc.body)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors(), "body": exc.body},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors."""
    logger.error("unexpected_error", error=str(exc), exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error. Please try again later."},
    )


# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("app_startup", version=settings.app_version, environment=settings.environment)

    # Initialize database
    init_db()
    logger.info("database_initialized")

    # Initialize cache
    cache = await get_cache_manager()
    logger.info("cache_initialized", enabled=settings.enable_cache)

    logger.info("app_ready", message="🚀 LLM Helpdesk API is ready!")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("app_shutdown")
    cache = await get_cache_manager()
    await cache.disconnect()


# Request/Response models
class ChatRequest(BaseModel):
    """Chat request model with validation."""
    message: str
    session_id: Optional[str] = None

    @validator('message')
    def message_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Message cannot be empty')
        if len(v) > 2000:
            raise ValueError('Message too long (max 2000 characters)')
        return v.strip()


class ChatResponse(BaseModel):
    """Chat response model."""
    response: str
    session_id: str
    intent: str
    response_time: float
    needs_escalation: bool
    conversation_id: Optional[int] = None
    metadata: Optional[Dict] = None


class FeedbackRequest(BaseModel):
    """Feedback request model."""
    conversation_id: int
    score: int
    text: Optional[str] = None

    @validator('score')
    def score_in_range(cls, v):
        if not 1 <= v <= 5:
            raise ValueError('Score must be between 1 and 5')
        return v


class MetricsResponse(BaseModel):
    """Metrics response model."""
    resolution_rate: float
    deflection_rate: float
    average_response_time: float
    intent_distribution: Dict[str, int]
    feedback_stats: Dict


class ConversationExportRequest(BaseModel):
    """Export request model."""
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    format: str = "csv"  # csv or json

    @validator('format')
    def valid_format(cls, v):
        if v not in ['csv', 'json']:
            raise ValueError('Format must be csv or json')
        return v


# API Endpoints
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "status": "operational",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for load balancers."""
    return {
        "status": "healthy",
        "version": settings.app_version,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/ready")
async def readiness_check():
    """Readiness check for Kubernetes."""
    # Check if critical services are ready
    try:
        cache = await get_cache_manager()
        # Add more checks as needed
        return {
            "ready": True,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error("readiness_check_failed", error=str(e))
        raise HTTPException(status_code=503, detail="Service not ready")


@app.post("/chat", response_model=ChatResponse)
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def chat(request: ChatRequest, req: Request, db: Session = Depends(get_db)):
    """
    Process a chat message with rate limiting and caching.

    - **message**: User's message (required, max 2000 chars)
    - **session_id**: Optional session ID for conversation tracking

    Returns the bot's response with metadata.
    """
    start_time = time.time()

    # Generate session ID if not provided
    session_id = request.session_id or f"session_{uuid.uuid4().hex[:12]}"

    logger.info("chat_request", session_id=session_id, message_length=len(request.message))

    # Get services
    content_filter = get_content_filter()
    agent = get_agent()
    metrics_collector = get_metrics_collector()
    session_manager = get_session_manager()

    # Get or create session
    session = await session_manager.get_session(session_id)

    # Check cache for similar recent query
    cache = await get_cache_manager()
    cache_key = f"chat:{session_id}:{request.message[:100]}"
    cached_response = await cache.get(cache_key)

    if cached_response and settings.enable_cache:
        prom_metrics.cache_hits_total.inc()
        logger.info("cache_hit", session_id=session_id)
        return ChatResponse(**cached_response)

    prom_metrics.cache_misses_total.inc()

    # Check input safety
    is_safe, warning, filter_metadata = content_filter.check_input(request.message)

    if not is_safe:
        logger.warning("unsafe_input", session_id=session_id, reason=filter_metadata)
        return ChatResponse(
            response=warning,
            session_id=session_id,
            intent="blocked",
            response_time=time.time() - start_time,
            needs_escalation=False,
            metadata=filter_metadata
        )

    # Add PII warning if needed
    pii_warning = warning if warning else None

    # Add message to session
    session.add_message("user", request.message)

    # Process message with agent (with context)
    context = session.get_context()
    result = agent.process_message(request.message, session_id, context=context)

    # Add assistant response to session
    session.add_message("assistant", result['response'])
    await session_manager.update_session(session)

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
    deflected = resolved

    response_time = time.time() - start_time

    # Log conversation to database
    conversation = Conversation(
        session_id=session_id,
        user_message=request.message,
        bot_response=filtered_response,
        intent=result['intent'],
        response_time=response_time,
        resolved=resolved,
        deflected=deflected,
        metadata={**filter_metadata, **result}
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    # Track Prometheus metrics
    prom_metrics.chat_requests_total.labels(
        intent=result['intent'],
        resolved=str(resolved)
    ).inc()

    prom_metrics.chat_response_time_seconds.labels(
        intent=result['intent']
    ).observe(response_time)

    # Build response
    chat_response = ChatResponse(
        response=filtered_response,
        session_id=session_id,
        intent=result['intent'],
        response_time=response_time,
        needs_escalation=needs_escalation,
        conversation_id=conversation.id,
        metadata=filter_metadata
    )

    # Cache response
    await cache.set(cache_key, chat_response.dict(), ttl=300)  # 5 minutes

    logger.info("chat_complete",
                session_id=session_id,
                intent=result['intent'],
                response_time=response_time,
                resolved=resolved)

    return chat_response


@app.post("/feedback")
@limiter.limit("10/minute")
async def submit_feedback(request: FeedbackRequest, req: Request):
    """Submit feedback for a conversation."""
    logger.info("feedback_received", conversation_id=request.conversation_id, score=request.score)

    metrics_collector = get_metrics_collector()
    metrics_collector.add_feedback(request.conversation_id, request.score, request.text)

    # Track in Prometheus
    prom_metrics.feedback_score.observe(request.score)

    return {"message": "Feedback submitted successfully", "conversation_id": request.conversation_id}


@app.get("/metrics-data", response_model=MetricsResponse)
async def get_metrics_data(days: int = 7):
    """Get system metrics for the dashboard."""
    logger.info("metrics_requested", days=days)

    metrics_collector = get_metrics_collector()
    data = metrics_collector.get_dashboard_metrics(days)

    return MetricsResponse(**data)


@app.get("/conversations/{session_id}")
async def get_conversation_history(session_id: str, db: Session = Depends(get_db)):
    """Get conversation history for a session."""
    logger.info("history_requested", session_id=session_id)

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


@app.post("/export/conversations")
async def export_conversations(
    export_request: ConversationExportRequest,
    db: Session = Depends(get_db)
):
    """Export conversations to CSV or JSON."""
    logger.info("export_requested", format=export_request.format)

    query = db.query(Conversation)

    # Apply date filters if provided
    if export_request.start_date:
        start = datetime.fromisoformat(export_request.start_date)
        query = query.filter(Conversation.created_at >= start)

    if export_request.end_date:
        end = datetime.fromisoformat(export_request.end_date)
        query = query.filter(Conversation.created_at <= end)

    conversations = query.all()

    if export_request.format == "csv":
        # Create CSV
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'id', 'session_id', 'user_message', 'bot_response',
            'intent', 'resolved', 'response_time', 'created_at'
        ])
        writer.writeheader()

        for c in conversations:
            writer.writerow({
                'id': c.id,
                'session_id': c.session_id,
                'user_message': c.user_message,
                'bot_response': c.bot_response,
                'intent': c.intent,
                'resolved': c.resolved,
                'response_time': c.response_time,
                'created_at': c.created_at.isoformat()
            })

        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=conversations.csv"}
        )

    else:  # JSON
        data = [
            {
                'id': c.id,
                'session_id': c.session_id,
                'user_message': c.user_message,
                'bot_response': c.bot_response,
                'intent': c.intent,
                'resolved': c.resolved,
                'response_time': c.response_time,
                'created_at': c.created_at.isoformat()
            }
            for c in conversations
        ]

        return JSONResponse(content={"conversations": data})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.api.main_v2:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
