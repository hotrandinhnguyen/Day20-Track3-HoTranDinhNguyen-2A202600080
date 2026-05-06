"""Tests for benchmark metrics calculation."""

from multi_agent_research_lab.core.schemas import ResearchQuery, SourceDocument
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.evaluation.benchmark import _citation_coverage, _estimate_cost, run_benchmark


def _state(**kwargs) -> ResearchState:
    return ResearchState(request=ResearchQuery(query="Test query"), **kwargs)


def test_estimate_cost_returns_none_when_no_tokens() -> None:
    state = _state()
    assert _estimate_cost(state) is None


def test_estimate_cost_uses_input_and_output_tokens() -> None:
    state = _state()
    state.add_trace_event("done", {"tokens_in": 1000, "tokens_out": 500})
    cost = _estimate_cost(state)
    assert cost is not None
    # 1000 * 0.00000015 + 500 * 0.00000060 = 0.00015 + 0.00030 = 0.00045
    assert abs(cost - 0.00045) < 1e-8


def test_citation_coverage_no_sources() -> None:
    state = _state(final_answer="Some answer")
    assert _citation_coverage(state) == "n/a"


def test_citation_coverage_full() -> None:
    sources = [
        SourceDocument(title="A", url="http://a.com", snippet="s"),
        SourceDocument(title="B", url="http://b.com", snippet="s"),
    ]
    state = _state(final_answer="Answer [1] and [2]", sources=sources)
    assert _citation_coverage(state) == "2/2"


def test_citation_coverage_partial() -> None:
    sources = [
        SourceDocument(title="A", url="http://a.com", snippet="s"),
        SourceDocument(title="B", url="http://b.com", snippet="s"),
    ]
    state = _state(final_answer="Answer [1] only", sources=sources)
    assert _citation_coverage(state) == "1/2"


def test_run_benchmark_measures_latency() -> None:
    def fast_runner(q: str) -> ResearchState:
        return _state(final_answer="done")

    _, metrics = run_benchmark("test", "query", fast_runner)
    assert metrics.latency_seconds >= 0
    assert metrics.run_name == "test"
