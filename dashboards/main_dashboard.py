"""
Streamlit dashboard for LLM Helpdesk monitoring and analytics.
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.monitoring.metrics import get_metrics_collector
from app.models.database import init_db

# Initialize database
init_db()

# Page configuration
st.set_page_config(
    page_title="LLM Helpdesk Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main {
        padding: 0rem 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .big-font {
        font-size: 32px !important;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)


def create_gauge_chart(value, title, max_value=100):
    """Create a gauge chart for metrics."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=value,
        title={'text': title},
        delta={'reference': max_value * 0.7},
        gauge={
            'axis': {'range': [None, max_value]},
            'bar': {'color': "darkblue"},
            'steps': [
                {'range': [0, max_value * 0.3], 'color': "lightgray"},
                {'range': [max_value * 0.3, max_value * 0.7], 'color': "gray"},
                {'range': [max_value * 0.7, max_value], 'color': "lightgreen"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': max_value * 0.9
            }
        }
    ))
    fig.update_layout(height=250, margin=dict(l=20, r=20, t=40, b=20))
    return fig


def create_intent_distribution_chart(intent_data):
    """Create a pie chart for intent distribution."""
    if not intent_data:
        return None

    df = pd.DataFrame(list(intent_data.items()), columns=['Intent', 'Count'])

    fig = px.pie(
        df,
        values='Count',
        names='Intent',
        title='Intent Distribution',
        hole=0.4,
        color_discrete_sequence=px.colors.qualitative.Set3
    )
    fig.update_layout(height=350)
    return fig


def create_feedback_distribution_chart(feedback_stats):
    """Create a bar chart for feedback distribution."""
    if not feedback_stats or not feedback_stats.get('distribution'):
        return None

    df = pd.DataFrame(
        list(feedback_stats['distribution'].items()),
        columns=['Rating', 'Count']
    )

    fig = px.bar(
        df,
        x='Rating',
        y='Count',
        title='Feedback Rating Distribution',
        color='Count',
        color_continuous_scale='Blues'
    )
    fig.update_layout(height=300, showlegend=False)
    return fig


def main():
    """Main dashboard function."""
    # Header
    st.title("📊 LLM Helpdesk Dashboard")
    st.markdown("### Events & Tourism Customer Service Analytics")

    # Sidebar
    st.sidebar.header("Settings")
    days = st.sidebar.selectbox(
        "Time Range",
        options=[1, 7, 14, 30, 90],
        index=1,
        format_func=lambda x: f"Last {x} day{'s' if x > 1 else ''}"
    )

    refresh = st.sidebar.button("🔄 Refresh Data")

    st.sidebar.markdown("---")
    st.sidebar.markdown("### About")
    st.sidebar.info(
        "This dashboard monitors the performance of the LLM Helpdesk system, "
        "tracking key metrics like resolution rate, deflection rate, and response times."
    )

    # Get metrics
    try:
        metrics = get_metrics_collector()
        data = metrics.get_dashboard_metrics(days)

        # Key Metrics Row
        st.markdown("## 📈 Key Performance Indicators")
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                label="Resolution Rate",
                value=f"{data['resolution_rate']:.1f}%",
                delta=f"{data['resolution_rate'] - 70:.1f}% vs target",
                help="Percentage of queries successfully resolved"
            )

        with col2:
            st.metric(
                label="Deflection Rate",
                value=f"{data['deflection_rate']:.1f}%",
                delta=f"{data['deflection_rate'] - 60:.1f}% vs target",
                help="Percentage of queries handled without human intervention"
            )

        with col3:
            st.metric(
                label="Avg Response Time",
                value=f"{data['average_response_time']:.2f}s",
                delta=f"{2.0 - data['average_response_time']:.2f}s vs target",
                delta_color="inverse",
                help="Average time to first response"
            )

        with col4:
            avg_feedback = data['feedback_stats'].get('average_score', 0)
            st.metric(
                label="Avg Feedback Score",
                value=f"{avg_feedback:.2f}/5.0",
                delta=f"{avg_feedback - 4.0:.2f} vs target",
                help="Average user satisfaction rating"
            )

        # Gauge Charts Row
        st.markdown("## 🎯 Performance Targets")
        col1, col2, col3 = st.columns(3)

        with col1:
            fig = create_gauge_chart(
                data['resolution_rate'],
                "Resolution Rate (%)",
                max_value=100
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = create_gauge_chart(
                data['deflection_rate'],
                "Deflection Rate (%)",
                max_value=100
            )
            st.plotly_chart(fig, use_container_width=True)

        with col3:
            # Response time gauge (inverse - lower is better)
            response_score = max(0, 100 - (data['average_response_time'] * 20))
            fig = create_gauge_chart(
                response_score,
                "Response Time Score",
                max_value=100
            )
            st.plotly_chart(fig, use_container_width=True)

        # Charts Row
        st.markdown("## 📊 Detailed Analytics")
        col1, col2 = st.columns(2)

        with col1:
            # Intent Distribution
            intent_fig = create_intent_distribution_chart(data['intent_distribution'])
            if intent_fig:
                st.plotly_chart(intent_fig, use_container_width=True)
            else:
                st.info("No intent data available yet")

        with col2:
            # Feedback Distribution
            feedback_fig = create_feedback_distribution_chart(data['feedback_stats'])
            if feedback_fig:
                st.plotly_chart(feedback_fig, use_container_width=True)
            else:
                st.info("No feedback data available yet")

        # Detailed Stats
        st.markdown("## 📋 Detailed Statistics")
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### Intent Breakdown")
            if data['intent_distribution']:
                intent_df = pd.DataFrame(
                    list(data['intent_distribution'].items()),
                    columns=['Intent', 'Count']
                )
                intent_df = intent_df.sort_values('Count', ascending=False)
                st.dataframe(intent_df, use_container_width=True, hide_index=True)
            else:
                st.info("No intent data available")

        with col2:
            st.markdown("### Feedback Summary")
            feedback_stats = data['feedback_stats']
            st.write(f"**Total Feedback Received:** {feedback_stats['total_feedback']}")
            st.write(f"**Average Score:** {feedback_stats['average_score']:.2f}/5.0")

            if feedback_stats['distribution']:
                st.write("**Rating Distribution:**")
                for rating in range(5, 0, -1):
                    count = feedback_stats['distribution'].get(rating, 0)
                    st.write(f"{'⭐' * rating}: {count}")

        # Footer
        st.markdown("---")
        st.markdown(
            f"*Last updated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')} | "
            f"Showing data from last {days} day{'s' if days > 1 else ''}*"
        )

    except Exception as e:
        st.error(f"Error loading metrics: {str(e)}")
        st.info("Make sure the database is initialized and the API has processed some conversations.")


if __name__ == "__main__":
    main()
