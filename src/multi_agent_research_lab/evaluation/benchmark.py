"""Benchmark for single-agent vs multi-agent."""

from time import perf_counter
from typing import Callable

from multi_agent_research_lab.core.schemas import BenchmarkMetrics
from multi_agent_research_lab.core.state import ResearchState


Runner = Callable[[str], ResearchState]

# GPT-4o-mini pricing (USD per token)
_COST_PER_INPUT_TOKEN = 0.00000015
_COST_PER_OUTPUT_TOKEN = 0.00000060


def _estimate_cost(state: ResearchState) -> float | None:
    input_tokens = sum((e["payload"].get("tokens_in") or 0) for e in state.trace)
    output_tokens = sum((e["payload"].get("tokens_out") or 0) for e in state.trace)
    if input_tokens == 0 and output_tokens == 0:
        return None
    return input_tokens * _COST_PER_INPUT_TOKEN + output_tokens * _COST_PER_OUTPUT_TOKEN


def _citation_coverage(state: ResearchState) -> str:
    if not state.final_answer or not state.sources:
        return "n/a"
    cited = sum(1 for i in range(len(state.sources)) if f"[{i+1}]" in (state.final_answer or ""))
    return f"{cited}/{len(state.sources)}"


def run_benchmark(run_name: str, query: str, runner: Runner) -> tuple[ResearchState, BenchmarkMetrics]:
    """Measure latency, cost, citation coverage, and error rate."""
    started = perf_counter()
    state = runner(query)
    latency = perf_counter() - started

    cost = _estimate_cost(state)
    citations = _citation_coverage(state)
    error_rate = f"{len(state.errors)} errors" if state.errors else "0 errors"

    metrics = BenchmarkMetrics(
        run_name=run_name,
        latency_seconds=latency,
        estimated_cost_usd=cost,
        notes=f"citations={citations} | {error_rate} | iterations={state.iteration}",
    )
    return state, metrics
