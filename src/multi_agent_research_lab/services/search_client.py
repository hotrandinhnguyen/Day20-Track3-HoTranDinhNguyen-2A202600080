"""Search client abstraction for ResearcherAgent."""

from multi_agent_research_lab.core.config import get_settings
from multi_agent_research_lab.core.schemas import SourceDocument


class SearchClient:
    """Search client — uses Tavily if API key is set, otherwise falls back to mock."""

    def search(self, query: str, max_results: int = 5) -> list[SourceDocument]:
        api_key = get_settings().tavily_api_key
        if api_key:
            return self._tavily_search(query, max_results, api_key)
        return self._mock_search(query, max_results)

    def _tavily_search(self, query: str, max_results: int, api_key: str) -> list[SourceDocument]:
        from tavily import TavilyClient  # type: ignore[import]

        results = TavilyClient(api_key=api_key).search(query, max_results=max_results)
        return [
            SourceDocument(
                title=r.get("title", "Untitled"),
                url=r.get("url"),
                snippet=r.get("content", ""),
            )
            for r in results.get("results", [])
        ]

    def _mock_search(self, query: str, max_results: int) -> list[SourceDocument]:
        return [
            SourceDocument(
                title=f"Mock result {i + 1} for: {query[:50]}",
                url=f"https://example.com/result-{i + 1}",
                snippet=(
                    f"This is a simulated search result about '{query}'. "
                    "In a real deployment this would contain extracted web content."
                ),
            )
            for i in range(min(max_results, 3))
        ]
