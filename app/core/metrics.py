"""
Prometheus metrics for monitoring.
"""
from prometheus_client import Counter, Histogram, Gauge, Info
from config.settings import settings

# Application info
app_info = Info('llm_helpdesk_app', 'Application information')
app_info.info({
    'version': settings.app_version,
    'environment': settings.environment
})

# Request metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status_code']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

# Chat metrics
chat_requests_total = Counter(
    'chat_requests_total',
    'Total chat requests',
    ['intent', 'resolved']
)

chat_response_time_seconds = Histogram(
    'chat_response_time_seconds',
    'Chat response time in seconds',
    ['intent']
)

chat_errors_total = Counter(
    'chat_errors_total',
    'Total chat errors',
    ['error_type']
)

# LLM metrics
llm_api_calls_total = Counter(
    'llm_api_calls_total',
    'Total LLM API calls',
    ['model', 'status']
)

llm_tokens_used_total = Counter(
    'llm_tokens_used_total',
    'Total tokens used',
    ['model', 'type']  # type: prompt or completion
)

# Vector database metrics
vector_search_duration_seconds = Histogram(
    'vector_search_duration_seconds',
    'Vector search duration in seconds'
)

vector_search_results = Histogram(
    'vector_search_results',
    'Number of results from vector search'
)

# Session metrics
active_sessions = Gauge(
    'active_sessions',
    'Number of active sessions'
)

session_duration_seconds = Histogram(
    'session_duration_seconds',
    'Session duration in seconds'
)

# Feedback metrics
feedback_score = Histogram(
    'feedback_score',
    'User feedback scores',
    buckets=[1, 2, 3, 4, 5]
)

# Cache metrics
cache_hits_total = Counter(
    'cache_hits_total',
    'Total cache hits'
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total cache misses'
)
