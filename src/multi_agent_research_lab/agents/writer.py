"""Writer agent."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.services.llm_client import LLMClient


class WriterAgent(BaseAgent):
    """Produces final answer from research and analysis notes."""

    name = "writer"

    def run(self, state: ResearchState) -> ResearchState:
        """Populate `state.final_answer`."""
        sources_ref = "\n".join(
            f"[{i+1}] {s.title} — {s.url or 'no url'}"
            for i, s in enumerate(state.sources)
        ) if state.sources else "No sources available."

        try:
            response = LLMClient().complete(
                system_prompt=(
                    "You are a technical writer. Synthesize research and analysis into a clear, "
                    f"well-structured answer for {state.request.audience}. "
                    "Reference sources using [N] notation. End with a References section."
                ),
                user_prompt=(
                    f"Query: {state.request.query}\n\n"
                    f"Research notes:\n{state.research_notes}\n\n"
                    f"Analysis:\n{state.analysis_notes}\n\n"
                    f"Sources:\n{sources_ref}"
                ),
            )
            answer = response.content.strip()
        except Exception as exc:
            state.errors.append(f"WriterAgent LLM failed: {exc}")
            answer = f"Writing step failed. Research notes: {state.research_notes}"
            response = type("R", (), {"input_tokens": 0, "output_tokens": 0})()

        state.final_answer = answer or "No answer generated."
        state.add_trace_event("writer_done", {"tokens_in": response.input_tokens, "tokens_out": response.output_tokens})
        return state
