"""
FAQ retrieval tool for LangChain agent.
"""
from langchain.tools import BaseTool
from typing import Optional, Type
from pydantic import BaseModel, Field
from app.models.vector_store import get_vector_store


class FAQInput(BaseModel):
    """Input schema for FAQ tool."""
    query: str = Field(description="The question or search query for FAQ")


class FAQTool(BaseTool):
    """Tool for searching FAQ database."""

    name: str = "faq_search"
    description: str = (
        "Searches the FAQ database for answers to common questions about "
        "events, policies, schedules, and general information. "
        "Use this when users ask questions about rules, policies, or general event information."
    )
    args_schema: Type[BaseModel] = FAQInput

    def _run(self, query: str) -> str:
        """Execute FAQ search."""
        vector_store = get_vector_store()
        results = vector_store.search(query, k=3)

        if not results:
            return "No relevant FAQ found. Please ask a human agent for assistance."

        # Format results
        response = "Here's what I found in our FAQ:\n\n"
        for i, result in enumerate(results, 1):
            response += f"{i}. {result['content']}\n\n"

        return response

    async def _arun(self, query: str) -> str:
        """Async execution (same as sync for now)."""
        return self._run(query)
