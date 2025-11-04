"""
Admin dashboard for managing the LLM Helpdesk system.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import requests
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.database import SessionLocal, Conversation, TicketIntent
from app.monitoring.metrics import get_metrics_collector
from config.settings import settings
from sqlalchemy import func

# Page config
st.set_page_config(
    page_title="Admin Panel - LLM Helpdesk",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Simple authentication (enhance in production)
def check_password():
    """Returns `True` if the user has the correct password."""
    def password_entered():
        """Checks whether a password entered by the user is correct."""
        if (st.session_state["username"] == settings.admin_username and
            st.session_state["password"] == settings.admin_password):
            st.session_state["password_correct"] = True
            del st.session_state["password"]  # Don't store password
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        # First run, show inputs
        st.text_input("Username", key="username")
        st.text_input("Password", type="password", on_change=password_entered, key="password")
        return False
    elif not st.session_state["password_correct"]:
        # Password incorrect
        st.text_input("Username", key="username")
        st.text_input("Password", type="password", on_change=password_entered, key="password")
        st.error("😕 User or password incorrect")
        return False
    else:
        # Password correct
        return True

if not check_password():
    st.stop()

# Main app
st.title("⚙️ Admin Panel - LLM Helpdesk")
st.markdown("---")

# Sidebar
with st.sidebar:
    st.header("Admin Tools")
    page = st.radio(
        "Navigate",
        ["Dashboard", "Conversations", "Users & Sessions", "System Health", "Configuration"]
    )

    st.markdown("---")
    st.markdown(f"**Logged in as:** {settings.admin_username}")
    st.markdown(f"**Environment:** {settings.environment}")

# Database session
db = SessionLocal()

# Dashboard Page
if page == "Dashboard":
    st.header("📊 System Overview")

    # Time range selector
    col1, col2 = st.columns([3, 1])
    with col1:
        time_range = st.selectbox(
            "Time Range",
            ["Last 24 Hours", "Last 7 Days", "Last 30 Days", "All Time"],
            index=1
        )
    with col2:
        if st.button("🔄 Refresh"):
            st.rerun()

    # Calculate time filter
    if time_range == "Last 24 Hours":
        cutoff = datetime.utcnow() - timedelta(days=1)
    elif time_range == "Last 7 Days":
        cutoff = datetime.utcnow() - timedelta(days=7)
    elif time_range == "Last 30 Days":
        cutoff = datetime.utcnow() - timedelta(days=30)
    else:
        cutoff = datetime(2020, 1, 1)

    # Metrics
    total_conversations = db.query(Conversation).filter(
        Conversation.created_at >= cutoff
    ).count()

    resolved_count = db.query(Conversation).filter(
        Conversation.created_at >= cutoff,
        Conversation.resolved == True
    ).count()

    avg_response_time = db.query(func.avg(Conversation.response_time)).filter(
        Conversation.created_at >= cutoff
    ).scalar() or 0

    unique_sessions = db.query(func.count(func.distinct(Conversation.session_id))).filter(
        Conversation.created_at >= cutoff
    ).scalar() or 0

    # Display metrics
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Conversations", f"{total_conversations:,}")
    col2.metric("Unique Sessions", f"{unique_sessions:,}")
    col3.metric("Resolution Rate", f"{(resolved_count/total_conversations*100 if total_conversations > 0 else 0):.1f}%")
    col4.metric("Avg Response Time", f"{avg_response_time:.2f}s")

    # Charts
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Conversations Over Time")
        # Query conversations by date
        conversations_by_date = db.query(
            func.date(Conversation.created_at).label('date'),
            func.count(Conversation.id).label('count')
        ).filter(
            Conversation.created_at >= cutoff
        ).group_by('date').all()

        if conversations_by_date:
            df = pd.DataFrame(conversations_by_date, columns=['date', 'count'])
            fig = px.line(df, x='date', y='count', markers=True)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No data available")

    with col2:
        st.subheader("Intent Distribution")
        intent_data = db.query(
            Conversation.intent,
            func.count(Conversation.id).label('count')
        ).filter(
            Conversation.created_at >= cutoff
        ).group_by(Conversation.intent).all()

        if intent_data:
            df = pd.DataFrame(intent_data, columns=['intent', 'count'])
            fig = px.pie(df, names='intent', values='count', hole=0.4)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No data available")

    # Recent activity
    st.subheader("Recent Conversations")
    recent = db.query(Conversation).order_by(
        Conversation.created_at.desc()
    ).limit(10).all()

    if recent:
        data = [{
            'Time': c.created_at.strftime('%Y-%m-%d %H:%M'),
            'Session': c.session_id[:12] + '...',
            'Intent': c.intent,
            'Resolved': '✅' if c.resolved else '❌',
            'Response Time': f"{c.response_time:.2f}s"
        } for c in recent]
        st.dataframe(pd.DataFrame(data), use_container_width=True)
    else:
        st.info("No conversations yet")

# Conversations Page
elif page == "Conversations":
    st.header("💬 Conversation Management")

    # Search and filter
    col1, col2, col3 = st.columns(3)
    with col1:
        search_session = st.text_input("Search by Session ID")
    with col2:
        filter_intent = st.selectbox("Filter by Intent", ["All"] + list(set([c.intent for c in db.query(Conversation.intent).distinct()])))
    with col3:
        filter_resolved = st.selectbox("Filter by Status", ["All", "Resolved", "Unresolved"])

    # Build query
    query = db.query(Conversation)

    if search_session:
        query = query.filter(Conversation.session_id.contains(search_session))

    if filter_intent != "All":
        query = query.filter(Conversation.intent == filter_intent)

    if filter_resolved == "Resolved":
        query = query.filter(Conversation.resolved == True)
    elif filter_resolved == "Unresolved":
        query = query.filter(Conversation.resolved == False)

    conversations = query.order_by(Conversation.created_at.desc()).limit(50).all()

    st.write(f"Showing {len(conversations)} conversations")

    # Display conversations
    for conv in conversations:
        with st.expander(f"🗨️ {conv.created_at.strftime('%Y-%m-%d %H:%M')} - {conv.intent} - Session: {conv.session_id[:16]}..."):
            col1, col2 = st.columns([2, 1])

            with col1:
                st.markdown("**User:**")
                st.info(conv.user_message)
                st.markdown("**Assistant:**")
                st.success(conv.bot_response)

            with col2:
                st.markdown("**Details:**")
                st.write(f"ID: {conv.id}")
                st.write(f"Intent: {conv.intent}")
                st.write(f"Resolved: {'✅ Yes' if conv.resolved else '❌ No'}")
                st.write(f"Response Time: {conv.response_time:.2f}s")
                if conv.feedback_score:
                    st.write(f"Feedback: {'⭐' * conv.feedback_score}")

# Users & Sessions Page
elif page == "Users & Sessions":
    st.header("👥 Users & Sessions")

    # Session statistics
    st.subheader("Session Statistics")

    sessions = db.query(
        Conversation.session_id,
        func.count(Conversation.id).label('message_count'),
        func.min(Conversation.created_at).label('first_message'),
        func.max(Conversation.created_at).label('last_message'),
        func.avg(Conversation.response_time).label('avg_response_time')
    ).group_by(Conversation.session_id).order_by(
        func.max(Conversation.created_at).desc()
    ).limit(20).all()

    if sessions:
        data = [{
            'Session ID': s.session_id[:20] + '...',
            'Messages': s.message_count,
            'First Message': s.first_message.strftime('%Y-%m-%d %H:%M'),
            'Last Message': s.last_message.strftime('%Y-%m-%d %H:%M'),
            'Avg Response': f"{s.avg_response_time:.2f}s"
        } for s in sessions]
        st.dataframe(pd.DataFrame(data), use_container_width=True)
    else:
        st.info("No sessions yet")

    # Session duration distribution
    st.subheader("Session Duration Distribution")
    # Calculate session durations
    session_durations = []
    for s in sessions:
        duration = (s.last_message - s.first_message).total_seconds() / 60
        session_durations.append(duration)

    if session_durations:
        fig = px.histogram(x=session_durations, nbins=20, labels={'x': 'Duration (minutes)'})
        st.plotly_chart(fig, use_container_width=True)

# System Health Page
elif page == "System Health":
    st.header("🏥 System Health")

    # API Health Check
    st.subheader("API Status")
    try:
        response = requests.get(f"http://{settings.api_host}:{settings.api_port}/health", timeout=2)
        if response.status_code == 200:
            st.success("✅ API is healthy")
            st.json(response.json())
        else:
            st.error(f"❌ API returned status {response.status_code}")
    except Exception as e:
        st.error(f"❌ Cannot reach API: {str(e)}")

    # Database stats
    st.subheader("Database Statistics")
    col1, col2, col3 = st.columns(3)

    total_conversations = db.query(Conversation).count()
    total_tickets = db.query(TicketIntent).count()
    db_size = "N/A"  # Calculate actual DB size if needed

    col1.metric("Total Conversations", f"{total_conversations:,}")
    col2.metric("Total Ticket Intents", f"{total_tickets:,}")
    col3.metric("Database Size", db_size)

    # Cache status
    st.subheader("Cache Status")
    st.info(f"Cache Enabled: {settings.enable_cache}")
    st.info(f"Redis URL: {settings.redis_url}")

# Configuration Page
elif page == "Configuration":
    st.header("⚙️ System Configuration")

    st.warning("⚠️ Changing configuration requires restart to take effect.")

    # Display current config
    st.subheader("Current Configuration")

    config_data = {
        "Application": {
            "Name": settings.app_name,
            "Version": settings.app_version,
            "Environment": settings.environment,
            "Debug Mode": settings.debug
        },
        "LLM": {
            "Model": settings.openai_model,
            "Temperature": settings.temperature,
            "Max Tokens": settings.max_tokens,
            "Max Retries": settings.openai_max_retries
        },
        "API": {
            "Host": settings.api_host,
            "Port": settings.api_port,
            "Rate Limiting": settings.enable_rate_limiting,
            "Requests/Min": settings.rate_limit_per_minute
        },
        "Features": {
            "Cache": settings.enable_cache,
            "Prometheus": settings.enable_prometheus,
            "Email Notifications": settings.enable_email_notifications,
            "Admin Panel": settings.enable_admin_panel
        }
    }

    for category, config in config_data.items():
        with st.expander(f"📋 {category}"):
            for key, value in config.items():
                st.write(f"**{key}:** {value}")

# Close DB session
db.close()
