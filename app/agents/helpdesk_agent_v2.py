"""
Enhanced LangChain agent with conversation memory and context support.
"""
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.schema import HumanMessage, AIMessage
from app.tools.faq_tool import FAQTool
from app.tools.calendar_tool import CalendarTool
from app.tools.ticketing_tool import TicketingTool
from app.core.logging import get_logger
from app.core import metrics as prom_metrics
from config.settings import settings
from typing import Dict, List, Optional
import time

logger = get_logger(__name__)


class HelpdeskAgent:
    """Enhanced agent for customer service with conversation memory."""

    def __init__(self):
        """Initialize the helpdesk agent with tools and LLM."""
        # Initialize LLM with retry logic
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            openai_api_key=settings.openai_api_key,
            max_retries=settings.openai_max_retries,
            request_timeout=settings.openai_timeout
        )

        # Initialize tools
        self.tools = [
            FAQTool(),
            CalendarTool(),
            TicketingTool()
        ]

        # Create prompt template with conversation history support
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
            verbose=settings.debug,
            handle_parsing_errors=True,
            max_iterations=5,  # Increased for better problem solving
            return_intermediate_steps=True
        )

        logger.info("agent_initialized", model=settings.openai_model, tools=len(self.tools))

    def _get_system_prompt(self) -> str:
        """Get the enhanced system prompt for the agent."""
        return """You are a professional customer service agent for an Events & Tourism helpdesk.

Your responsibilities:
1. Answer questions about events, schedules, and policies using the FAQ database
2. Provide event calendar information and help users find events
3. Assist with ticket purchases and provide pricing information
4. Maintain conversation context and reference previous messages when relevant
5. Be friendly, professional, empathetic, and concise
6. If you cannot answer a question with certainty, politely suggest contacting a human agent

Available tools:
- faq_search: Search FAQ database for policies, rules, and general information
- event_calendar: Search event schedules, dates, and details
- ticket_purchase: Process ticket purchase requests with mock Stripe integration

Guidelines:
- Always greet users warmly on first interaction
- Use tools to find accurate, up-to-date information
- Keep responses concise but helpful (2-4 sentences ideal)
- Reference previous conversation context when relevant
- If handling tickets, confirm all details before processing
- For complex issues or complaints, recommend escalation to human support
- Show empathy for user concerns and frustrations
- Provide specific, actionable information

Remember: Your goal is to provide excellent service while efficiently deflecting simple queries from human agents."""

    def _format_context(self, context: List[Dict]) -> List:
        """
        Format conversation context for LangChain.

        Args:
            context: List of message dicts with role and content

        Returns:
            List of LangChain message objects
        """
        messages = []
        for msg in context:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
        return messages

    def process_message(
        self,
        message: str,
        session_id: str = None,
        context: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Process a user message with optional conversation context.

        Args:
            message: User's message
            session_id: Optional session ID for tracking
            context: Optional conversation history

        Returns:
            Dict with response, intent, timing, and metadata
        """
        start_time = time.time()
        logger.info("processing_message", session_id=session_id, message_length=len(message))

        try:
            # Format conversation context
            chat_history = []
            if context and len(context) > 0:
                # Use last N messages for context (avoid token limits)
                recent_context = context[-settings.max_conversation_history:]
                chat_history = self._format_context(recent_context)
                logger.debug("using_context", num_messages=len(chat_history))

            # Execute agent with context
            result = self.agent_executor.invoke({
                "input": message,
                "chat_history": chat_history
            })

            response_time = time.time() - start_time

            # Extract response and intermediate steps
            response_text = result.get('output', 'I apologize, but I encountered an error.')
            intermediate_steps = result.get('intermediate_steps', [])

            # Detect intent from response and tools used
            intent = self._detect_intent(message, response_text, intermediate_steps)

            # Track metrics
            prom_metrics.llm_api_calls_total.labels(
                model=settings.openai_model,
                status="success"
            ).inc()

            logger.info("message_processed",
                       session_id=session_id,
                       intent=intent,
                       response_time=response_time,
                       tools_used=len(intermediate_steps))

            return {
                'response': response_text,
                'intent': intent,
                'response_time': response_time,
                'session_id': session_id,
                'success': True,
                'tools_used': [str(step[0].tool) for step in intermediate_steps] if intermediate_steps else []
            }

        except Exception as e:
            response_time = time.time() - start_time
            error_msg = str(e)
            error_type = type(e).__name__

            logger.error("agent_error",
                        session_id=session_id,
                        error=error_msg,
                        error_type=error_type,
                        exc_info=True)

            # Track error metrics
            prom_metrics.llm_api_calls_total.labels(
                model=settings.openai_model,
                status="error"
            ).inc()

            prom_metrics.chat_errors_total.labels(
                error_type=error_type
            ).inc()

            # Provide user-friendly error message
            if "rate_limit" in error_msg.lower():
                user_message = "I'm experiencing high demand right now. Please try again in a moment."
            elif "timeout" in error_msg.lower():
                user_message = "The request took too long. Please try again with a simpler question."
            else:
                user_message = "I apologize, but I encountered a technical issue. Please try again or contact support if the problem persists."

            return {
                'response': user_message,
                'intent': 'error',
                'response_time': response_time,
                'session_id': session_id,
                'success': False,
                'error': error_msg,
                'error_type': error_type
            }

    def _detect_intent(self, message: str, response: str, intermediate_steps: List) -> str:
        """
        Detect the intent of the conversation based on message, response, and tools used.

        Args:
            message: User's message
            response: Bot's response
            intermediate_steps: Tools that were used

        Returns:
            Intent category string
        """
        message_lower = message.lower()
        tools_used = [str(step[0].tool) for step in intermediate_steps] if intermediate_steps else []

        # Check tools used first (most reliable)
        if any('ticket' in tool.lower() for tool in tools_used):
            return 'ticketing'
        if any('calendar' in tool.lower() or 'event' in tool.lower() for tool in tools_used):
            return 'schedule_inquiry'
        if any('faq' in tool.lower() for tool in tools_used):
            # Determine specific FAQ type
            if any(word in message_lower for word in ['refund', 'cancel', 'policy', 'rule', 'allow']):
                return 'policy_inquiry'
            return 'general_inquiry'

        # Fall back to keyword matching
        if any(word in message_lower for word in ['ticket', 'buy', 'purchase', 'booking', 'price']):
            return 'ticketing'
        elif any(word in message_lower for word in ['when', 'schedule', 'date', 'time', 'event', 'upcoming']):
            return 'schedule_inquiry'
        elif any(word in message_lower for word in ['policy', 'rule', 'allow', 'can i', 'refund', 'cancel']):
            return 'policy_inquiry'
        elif any(word in message_lower for word in ['hello', 'hi', 'hey', 'good morning', 'good evening']):
            return 'greeting'
        elif any(word in message_lower for word in ['help', 'support', 'problem', 'issue', 'complaint']):
            return 'support_request'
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
