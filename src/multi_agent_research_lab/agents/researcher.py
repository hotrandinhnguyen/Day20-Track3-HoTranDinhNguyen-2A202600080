"""Researcher agent."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.services.llm_client import LLMClient
from multi_agent_research_lab.services.search_client import SearchClient


class ResearcherAgent(BaseAgent):
    """Collects sources and creates concise research notes."""

    name = "researcher"

    def run(self, state: ResearchState) -> ResearchState:
        """Populate `state.sources` and `state.research_notes`."""
        try:
            sources = SearchClient().search(state.request.query, state.request.max_sources)
        except Exception as exc:
            state.errors.append(f"SearchClient failed: {exc}")
            sources = []

        state.sources = sources

        if not sources:
            state.research_notes = "No search results found. Answering from model knowledge only."
            state.add_trace_event("researcher_done", {"sources": 0, "tokens_in": 0, "tokens_out": 0})
            return state

        snippets = "\n\n".join(
            f"[{i+1}] {s.title}\n{s.snippet}" for i, s in enumerate(sources)
        )
        try:
            response = LLMClient().complete(
                system_prompt=(
                    "You are a research assistant. Given search results, write concise research notes "
                    "summarizing key facts, noting source numbers in brackets like [1]."
                ),
                user_prompt=f"Query: {state.request.query}\n\nSearch results:\n{snippets}",
            )
            notes = response.content.strip()
        except Exception as exc:
            state.errors.append(f"ResearcherAgent LLM failed: {exc}")
            notes = "Research step failed — proceeding with limited context."
            response = type("R", (), {"input_tokens": 0, "output_tokens": 0})()

        state.research_notes = notes or "No research notes generated."
        state.add_trace_event("researcher_done", {
            "sources": len(sources),
            "tokens_in": response.input_tokens,
            "tokens_out": response.output_tokens,
        })
        return state
