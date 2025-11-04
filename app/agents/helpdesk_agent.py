"""
Main LangChain agent for the helpdesk system.
"""
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.memory import ConversationBufferMemory
from app.tools.faq_tool import FAQTool
from app.tools.calendar_tool import CalendarTool
from app.tools.ticketing_tool import TicketingTool
from config.settings import settings
from typing import Dict, List
import time


class HelpdeskAgent:
    """Main agent for handling customer service inquiries."""

    def __init__(self):
        """Initialize the helpdesk agent with tools and LLM."""
        # Initialize LLM
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            openai_api_key=settings.openai_api_key
        )

        # Initialize tools
        self.tools = [
            FAQTool(),
            CalendarTool(),
            TicketingTool()
        ]

        # Create prompt template
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", self._get_system_prompt()),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])

        # Create agent
        self.agent = create_openai_tools_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=self.prompt
        )

        # Create agent executor
        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=3
        )

    def _get_system_prompt(self) -> str:
        """Get the system prompt for the agent."""
        return """You are a helpful customer service agent for an Events & Tourism helpdesk.

Your responsibilities:
1. Answer questions about events, schedules, and policies using the FAQ database
2. Provide event calendar information and schedules
3. Help users purchase tickets for events
4. Be friendly, professional, and concise
5. If you cannot answer a question, politely suggest contacting a human agent

Available tools:
- faq_search: Search FAQ database for policies, rules, and general information
- event_calendar: Search event schedules and dates
- ticket_purchase: Process ticket purchase requests

Guidelines:
- Always greet users warmly
- Use tools to find accurate information
- Keep responses concise but helpful
- If handling tickets, confirm details before processing
- For complex issues, recommend speaking with a human agent

Remember: Your goal is to deflect simple queries from human agents while providing excellent service."""

    def process_message(self, message: str, session_id: str = None) -> Dict:
        """
        Process a user message and return response with metadata.

        Args:
            message: User's message
            session_id: Optional session ID for conversation tracking

        Returns:
            Dict with response, intent, and timing information
        """
        start_time = time.time()

        try:
            # Execute agent
            result = self.agent_executor.invoke({
                "input": message
            })

            response_time = time.time() - start_time

            # Detect intent
            intent = self._detect_intent(message, result.get('output', ''))

            return {
                'response': result.get('output', 'I apologize, but I encountered an error.'),
                'intent': intent,
                'response_time': response_time,
                'session_id': session_id,
                'success': True
            }
        except Exception as e:
            response_time = time.time() - start_time
            return {
                'response': f"I apologize, but I encountered an error: {str(e)}. Please try again or contact support.",
                'intent': 'error',
                'response_time': response_time,
                'session_id': session_id,
                'success': False,
                'error': str(e)
            }

    def _detect_intent(self, message: str, response: str) -> str:
        """Detect the intent of the conversation."""
        message_lower = message.lower()
        response_lower = response.lower()

        if any(word in message_lower for word in ['ticket', 'buy', 'purchase', 'booking']):
            return 'ticketing'
        elif any(word in message_lower for word in ['when', 'schedule', 'date', 'time', 'event']):
            return 'schedule_inquiry'
        elif any(word in message_lower for word in ['policy', 'rule', 'allow', 'can i', 'refund']):
            return 'policy_inquiry'
        elif any(word in message_lower for word in ['hello', 'hi', 'hey']):
            return 'greeting'
        else:
            return 'general_inquiry'


# Singleton instance
_agent = None


def get_agent() -> HelpdeskAgent:
    """Get or create agent singleton."""
    global _agent
    if _agent is None:
        _agent = HelpdeskAgent()
    return _agent
