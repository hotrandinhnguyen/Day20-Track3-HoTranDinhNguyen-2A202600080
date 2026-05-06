"""Analyst agent."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.services.llm_client import LLMClient


class AnalystAgent(BaseAgent):
    """Turns research notes into structured insights."""

    name = "analyst"

    def run(self, state: ResearchState) -> ResearchState:
        """Populate `state.analysis_notes`."""
        try:
            response = LLMClient().complete(
                system_prompt=(
                    "You are a critical analyst. Given research notes, extract key claims, "
                    "identify any conflicting viewpoints, and flag weak or unsupported evidence. "
                    "Structure your output with sections: Key Claims, Conflicts, Weak Evidence."
                ),
                user_prompt=(
                    f"Query: {state.request.query}\n\nResearch notes:\n{state.research_notes}"
                ),
            )
            notes = response.content.strip()
        except Exception as exc:
            state.errors.append(f"AnalystAgent LLM failed: {exc}")
            notes = "Analysis step failed — proceeding with research notes only."
            response = type("R", (), {"input_tokens": 0, "output_tokens": 0})()

        state.analysis_notes = notes or "No analysis generated."
        state.add_trace_event("analyst_done", {"tokens_in": response.input_tokens, "tokens_out": response.output_tokens})
        return state
