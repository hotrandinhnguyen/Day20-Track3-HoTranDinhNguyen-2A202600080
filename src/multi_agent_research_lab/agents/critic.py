"""Optional critic agent — fact-check and hallucination review."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.services.llm_client import LLMClient


class CriticAgent(BaseAgent):
    """Optional fact-checking and safety-review agent."""

    name = "critic"

    def run(self, state: ResearchState) -> ResearchState:
        """Review final_answer for unsupported claims and missing citations."""
        if not state.final_answer:
            return state

        sources_text = "\n".join(
            f"[{i+1}] {s.title}: {s.snippet[:200]}"
            for i, s in enumerate(state.sources)
        )
        response = LLMClient().complete(
            system_prompt=(
                "You are a fact-checker. Given a final answer and its sources, review it for:\n"
                "1. Claims not supported by any source (potential hallucinations)\n"
                "2. Missing citations where a source is available\n"
                "3. Any factual inconsistencies between the answer and the sources\n"
                "Be concise. Format: Supported claims: N | Unsupported claims: N | Issues: <list or 'none'>"
            ),
            user_prompt=(
                f"Final answer:\n{state.final_answer}\n\n"
                f"Sources:\n{sources_text}"
            ),
        )
        state.add_trace_event("critic_done", {
            "review": response.content,
            "tokens_in": response.input_tokens,
            "tokens_out": response.output_tokens,
        })
        unsupported = self._parse_unsupported_count(response.content)
        if unsupported > 0:
            state.errors.append(f"Critic found {unsupported} unsupported claim(s): {response.content}")
        return state

    @staticmethod
    def _parse_unsupported_count(review: str) -> int:
        """Extract unsupported claim count from structured critic output."""
        import re
        match = re.search(r"unsupported claims?:\s*(\d+)", review, re.IGNORECASE)
        if match:
            return int(match.group(1))
        return 0
