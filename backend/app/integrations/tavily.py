"""Tavily web search, used only when the private knowledge base is not enough."""

from langchain_tavily import TavilySearch

from app.agents.models import WebResult
from app.core.config import Settings


class TavilyClient:
    def __init__(self, settings: Settings):
        if settings.tavily_api_key is None:
            raise RuntimeError("TAVILY_API_KEY is not set.")
        self._tool = TavilySearch(
            max_results=settings.tavily_max_results,
            topic="general",
            include_answer=False,
            include_raw_content=False,
            tavily_api_key=settings.tavily_api_key.get_secret_value(),
        )

    def search(self, query: str) -> list[WebResult]:
        raw = self._tool.invoke({"query": query})
        items = raw.get("results", []) if isinstance(raw, dict) else []
        return [
            WebResult(
                title=str(item.get("title", "")),
                url=str(item.get("url", "")),
                content=str(item.get("content", "")),
            )
            for item in items
        ]
