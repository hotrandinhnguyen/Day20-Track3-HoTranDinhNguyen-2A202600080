"""Tests for agent guardrails and fallback behavior."""

from unittest.mock import MagicMock, patch

from multi_agent_research_lab.agents.analyst import AnalystAgent
from multi_agent_research_lab.agents.critic import CriticAgent
from multi_agent_research_lab.agents.researcher import ResearcherAgent
from multi_agent_research_lab.agents.writer import WriterAgent
from multi_agent_research_lab.core.schemas import ResearchQuery, SourceDocument
from multi_agent_research_lab.core.state import ResearchState


def _state(**kwargs) -> ResearchState:
    return ResearchState(request=ResearchQuery(query="Test query"), **kwargs)


# --- ResearcherAgent ---

def test_researcher_handles_search_failure() -> None:
    with patch("multi_agent_research_lab.agents.researcher.SearchClient") as mock_sc:
        mock_sc.return_value.search.side_effect = RuntimeError("network error")
        with patch("multi_agent_research_lab.agents.researcher.LLMClient") as mock_llm:
            mock_llm.return_value.complete.return_value = MagicMock(
                content="notes", input_tokens=10, output_tokens=5
            )
            result = ResearcherAgent().run(_state())

    assert result.errors
    assert "SearchClient failed" in result.errors[0]
    assert result.research_notes is not None


def test_researcher_handles_empty_sources() -> None:
    with patch("multi_agent_research_lab.agents.researcher.SearchClient") as mock_sc:
        mock_sc.return_value.search.return_value = []
        result = ResearcherAgent().run(_state())

    assert result.research_notes == "No search results found. Answering from model knowledge only."
    assert result.sources == []


def test_researcher_handles_llm_failure() -> None:
    with patch("multi_agent_research_lab.agents.researcher.SearchClient") as mock_sc:
        mock_sc.return_value.search.return_value = [
            SourceDocument(title="T", url="http://x.com", snippet="s")
        ]
        with patch("multi_agent_research_lab.agents.researcher.LLMClient") as mock_llm:
            mock_llm.return_value.complete.side_effect = RuntimeError("LLM down")
            result = ResearcherAgent().run(_state())

    assert result.errors
    assert "ResearcherAgent LLM failed" in result.errors[0]
    assert result.research_notes is not None


# --- AnalystAgent ---

def test_analyst_handles_llm_failure() -> None:
    with patch("multi_agent_research_lab.agents.analyst.LLMClient") as mock_llm:
        mock_llm.return_value.complete.side_effect = RuntimeError("LLM down")
        result = AnalystAgent().run(_state(research_notes="some notes"))

    assert result.errors
    assert "AnalystAgent LLM failed" in result.errors[0]
    assert result.analysis_notes is not None


# --- WriterAgent ---

def test_writer_handles_empty_sources() -> None:
    with patch("multi_agent_research_lab.agents.writer.LLMClient") as mock_llm:
        mock_llm.return_value.complete.return_value = MagicMock(
            content="answer", input_tokens=10, output_tokens=5
        )
        result = WriterAgent().run(_state(
            research_notes="notes",
            analysis_notes="analysis",
            sources=[],
        ))

    assert result.final_answer == "answer"


def test_writer_handles_llm_failure() -> None:
    with patch("multi_agent_research_lab.agents.writer.LLMClient") as mock_llm:
        mock_llm.return_value.complete.side_effect = RuntimeError("LLM down")
        result = WriterAgent().run(_state(
            research_notes="notes",
            analysis_notes="analysis",
        ))

    assert result.errors
    assert "WriterAgent LLM failed" in result.errors[0]
    assert result.final_answer is not None


# --- CriticAgent ---

def test_critic_parses_zero_unsupported() -> None:
    with patch("multi_agent_research_lab.agents.critic.LLMClient") as mock_llm:
        mock_llm.return_value.complete.return_value = MagicMock(
            content="Supported claims: 5 | Unsupported claims: 0 | Issues: none",
            input_tokens=10, output_tokens=15,
        )
        result = CriticAgent().run(_state(
            final_answer="The answer [1]",
            sources=[SourceDocument(title="T", url="http://x.com", snippet="s")],
        ))

    assert result.errors == []


def test_critic_parses_nonzero_unsupported() -> None:
    with patch("multi_agent_research_lab.agents.critic.LLMClient") as mock_llm:
        mock_llm.return_value.complete.return_value = MagicMock(
            content="Supported claims: 3 | Unsupported claims: 2 | Issues: claim A, claim B",
            input_tokens=10, output_tokens=15,
        )
        result = CriticAgent().run(_state(
            final_answer="The answer",
            sources=[SourceDocument(title="T", url="http://x.com", snippet="s")],
        ))

    assert result.errors
    assert "2 unsupported" in result.errors[0]


def test_critic_skips_when_no_final_answer() -> None:
    result = CriticAgent().run(_state())
    assert result.errors == []
    assert result.trace == []
