"""
Event calendar tool for LangChain agent.
"""
from langchain.tools import BaseTool
from typing import Optional, Type, List, Dict
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
import json
import os


class CalendarInput(BaseModel):
    """Input schema for Calendar tool."""
    query: str = Field(description="Search query for events (e.g., date, event name, or 'upcoming')")


class CalendarTool(BaseTool):
    """Tool for searching event schedules and calendar."""

    name: str = "event_calendar"
    description: str = (
        "Searches for event schedules and calendar information. "
        "Use this when users ask about event dates, times, schedules, or what's happening on a specific date. "
        "Can search by date, event name, or show upcoming events."
    )
    args_schema: Type[BaseModel] = CalendarInput

    def __init__(self):
        """Initialize calendar tool."""
        super().__init__()
        self.events_file = "./data/events.json"
        self._load_events()

    def _load_events(self):
        """Load events from JSON file."""
        if os.path.exists(self.events_file):
            with open(self.events_file, 'r') as f:
                self.events = json.load(f)
        else:
            # Default sample events
            self.events = []

    def _search_events(self, query: str) -> List[Dict]:
        """Search events based on query."""
        query_lower = query.lower()
        results = []

        # Check if query is asking for upcoming events
        if 'upcoming' in query_lower or 'next' in query_lower:
            # Return events sorted by date
            results = sorted(self.events, key=lambda x: x.get('date', ''))[:5]
        else:
            # Search by name, date, or description
            for event in self.events:
                if (query_lower in event.get('name', '').lower() or
                    query_lower in event.get('date', '').lower() or
                    query_lower in event.get('description', '').lower() or
                    query_lower in event.get('category', '').lower()):
                    results.append(event)

        return results

    def _run(self, query: str) -> str:
        """Execute calendar search."""
        results = self._search_events(query)

        if not results:
            return f"No events found matching '{query}'. Please try a different search or contact support."

        # Format results
        response = "Here are the matching events:\n\n"
        for event in results:
            response += f"📅 {event.get('name', 'Unnamed Event')}\n"
            response += f"   Date: {event.get('date', 'TBA')}\n"
            response += f"   Time: {event.get('time', 'TBA')}\n"
            response += f"   Location: {event.get('location', 'TBA')}\n"
            if event.get('description'):
                response += f"   Description: {event.get('description')}\n"
            if event.get('tickets_available'):
                response += f"   Tickets: {event.get('ticket_price', 'Available')}\n"
            response += "\n"

        return response

    async def _arun(self, query: str) -> str:
        """Async execution."""
        return self._run(query)
