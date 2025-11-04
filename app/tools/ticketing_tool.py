"""
Ticketing tool with mock Stripe integration for LangChain agent.
"""
from langchain.tools import BaseTool
from typing import Optional, Type
from pydantic import BaseModel, Field
from app.models.database import SessionLocal, TicketIntent
from datetime import datetime
import uuid


class TicketingInput(BaseModel):
    """Input schema for Ticketing tool."""
    event_name: str = Field(description="Name of the event")
    ticket_type: str = Field(description="Type of ticket (general, vip, etc.)", default="general")
    quantity: int = Field(description="Number of tickets", default=1)


class TicketingTool(BaseTool):
    """Tool for handling ticket purchase intents."""

    name: str = "ticket_purchase"
    description: str = (
        "Handles ticket purchase requests. Use this when users want to buy tickets for an event. "
        "Requires: event name, ticket type (optional), and quantity (optional). "
        "This will initiate a mock payment process."
    )
    args_schema: Type[BaseModel] = TicketingInput

    def _calculate_price(self, ticket_type: str, quantity: int) -> float:
        """Calculate ticket price based on type and quantity."""
        base_prices = {
            'general': 50.0,
            'vip': 150.0,
            'student': 30.0,
            'group': 40.0
        }
        base_price = base_prices.get(ticket_type.lower(), 50.0)
        return base_price * quantity

    def _create_mock_stripe_intent(self, amount: float) -> str:
        """Create a mock Stripe payment intent ID."""
        return f"pi_mock_{uuid.uuid4().hex[:16]}"

    def _run(self, event_name: str, ticket_type: str = "general", quantity: int = 1) -> str:
        """Execute ticket purchase intent."""
        # Calculate price
        amount = self._calculate_price(ticket_type, quantity)

        # Create mock Stripe intent
        stripe_intent_id = self._create_mock_stripe_intent(amount)

        # Store in database
        db = SessionLocal()
        try:
            ticket_intent = TicketIntent(
                session_id=f"session_{uuid.uuid4().hex[:8]}",
                event_name=event_name,
                ticket_type=ticket_type,
                quantity=quantity,
                amount=amount,
                stripe_intent_id=stripe_intent_id,
                status="pending"
            )
            db.add(ticket_intent)
            db.commit()

            response = f"""
🎫 Ticket Purchase Summary:
━━━━━━━━━━━━━━━━━━━━━━━━━
Event: {event_name}
Ticket Type: {ticket_type.title()}
Quantity: {quantity}
Total Amount: ${amount:.2f}
━━━━━━━━━━━━━━━━━━━━━━━━━

Payment Intent ID: {stripe_intent_id}
Status: Pending

To complete your purchase:
1. Click the payment link (mock): https://checkout.stripe.com/mock/{stripe_intent_id}
2. Complete the payment process
3. You'll receive a confirmation email

Note: This is a mock transaction for demonstration purposes.
"""
            return response
        except Exception as e:
            return f"Error processing ticket purchase: {str(e)}"
        finally:
            db.close()

    async def _arun(self, event_name: str, ticket_type: str = "general", quantity: int = 1) -> str:
        """Async execution."""
        return self._run(event_name, ticket_type, quantity)
