"""
Streamlit chat interface for testing the helpdesk chatbot.
"""
import streamlit as st
import requests
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import settings

# Page configuration
st.set_page_config(
    page_title="LLM Helpdesk Chat",
    page_icon="💬",
    layout="centered"
)

# API endpoint
API_URL = f"http://{settings.api_host}:{settings.api_port}"

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "session_id" not in st.session_state:
    import uuid
    st.session_state.session_id = f"session_{uuid.uuid4().hex[:12]}"

# Header
st.title("💬 Events & Tourism Helpdesk")
st.markdown("Ask me anything about events, schedules, policies, or tickets!")

# Sidebar
with st.sidebar:
    st.header("Chat Information")
    st.write(f"**Session ID:** {st.session_state.session_id[:20]}...")

    if st.button("🔄 New Conversation"):
        st.session_state.messages = []
        import uuid
        st.session_state.session_id = f"session_{uuid.uuid4().hex[:12]}"
        st.rerun()

    st.markdown("---")
    st.markdown("### Quick Actions")
    st.markdown("Try asking:")
    st.markdown("- What events are upcoming?")
    st.markdown("- What's your refund policy?")
    st.markdown("- I want to buy tickets for...")
    st.markdown("- When is the music festival?")

    st.markdown("---")
    st.markdown("### System Status")
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        if response.status_code == 200:
            st.success("✅ System Online")
        else:
            st.error("❌ System Error")
    except:
        st.warning("⚠️ API Not Reachable")

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        # Show metadata for assistant messages
        if message["role"] == "assistant" and message.get("metadata"):
            with st.expander("Message Details"):
                st.json(message["metadata"])

# Chat input
if prompt := st.chat_input("Type your message here..."):
    # Add user message to chat
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    # Get bot response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                # Call API
                response = requests.post(
                    f"{API_URL}/chat",
                    json={
                        "message": prompt,
                        "session_id": st.session_state.session_id
                    },
                    timeout=30
                )

                if response.status_code == 200:
                    data = response.json()
                    bot_response = data['response']
                    st.markdown(bot_response)

                    # Add to message history with metadata
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": bot_response,
                        "metadata": {
                            "intent": data.get('intent'),
                            "response_time": data.get('response_time'),
                            "needs_escalation": data.get('needs_escalation')
                        }
                    })

                    # Show escalation warning
                    if data.get('needs_escalation'):
                        st.warning("⚠️ This conversation requires human assistance.")

                else:
                    error_msg = f"Error: API returned status {response.status_code}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })

            except requests.exceptions.Timeout:
                error_msg = "Request timed out. Please try again."
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })

            except Exception as e:
                error_msg = f"Error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })

# Feedback section
if len(st.session_state.messages) > 0:
    st.markdown("---")
    st.markdown("### 📝 How was your experience?")

    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:
        rating = st.select_slider(
            "Rate your experience",
            options=[1, 2, 3, 4, 5],
            value=3,
            format_func=lambda x: "⭐" * x
        )

    with col2:
        if st.button("Submit Feedback"):
            st.success("Thank you for your feedback!")

    with col3:
        if st.button("Clear Chat"):
            st.session_state.messages = []
            st.rerun()
