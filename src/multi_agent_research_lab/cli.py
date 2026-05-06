"""Command-line entrypoint for the lab starter."""

from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel

from multi_agent_research_lab.core.config import get_settings
from multi_agent_research_lab.core.errors import StudentTodoError
from multi_agent_research_lab.core.schemas import ResearchQuery
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.evaluation.benchmark import run_benchmark
from multi_agent_research_lab.evaluation.report import render_markdown_report
from multi_agent_research_lab.graph.workflow import MultiAgentWorkflow
from multi_agent_research_lab.observability.logging import configure_logging
from multi_agent_research_lab.observability.tracing import configure_tracing
from multi_agent_research_lab.services.llm_client import LLMClient

app = typer.Typer(help="Multi-Agent Research Lab starter CLI")
console = Console()

_BASELINE_SYSTEM_PROMPT = "You are a helpful research assistant. Answer thoroughly with citations where possible."


def _init() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    configure_tracing(settings.langsmith_api_key, settings.langsmith_project)


@app.command()
def baseline(
    query: Annotated[str, typer.Option("--query", "-q", help="Research query")],
) -> None:
    """Run a minimal single-agent baseline placeholder."""

    _init()
    import time

    request = ResearchQuery(query=query)
    state = ResearchState(request=request)
    llm = LLMClient()
    t0 = time.perf_counter()
    response = llm.complete(
        system_prompt=_BASELINE_SYSTEM_PROMPT,
        user_prompt=request.query,
    )
    latency = time.perf_counter() - t0
    state.final_answer = response.content
    console.print(Panel.fit(state.final_answer, title="Single-Agent Baseline"))
    console.print(
        f"[dim]tokens: {response.input_tokens}in / {response.output_tokens}out | latency: {latency:.2f}s[/dim]"
    )


@app.command("multi-agent")
def multi_agent(
    query: Annotated[str, typer.Option("--query", "-q", help="Research query")],
) -> None:
    """Run the multi-agent workflow skeleton."""

    _init()
    state = ResearchState(request=ResearchQuery(query=query))
    workflow = MultiAgentWorkflow()
    try:
        result = workflow.run(state)
    except StudentTodoError as exc:
        console.print(Panel.fit(str(exc), title="Expected TODO", style="yellow"))
        raise typer.Exit(code=2) from exc
    console.print(result.model_dump_json(indent=2))


@app.command()
def benchmark(
    query: Annotated[str, typer.Option("--query", "-q", help="Research query")] = "Research GraphRAG state-of-the-art and write a 500-word summary",
) -> None:
    """Run baseline and multi-agent side-by-side and write reports/benchmark_report.md."""
    _init()

    def baseline_runner(q: str) -> ResearchState:
        request = ResearchQuery(query=q)
        state = ResearchState(request=request)
        llm = LLMClient()
        response = llm.complete(
            system_prompt=_BASELINE_SYSTEM_PROMPT,
            user_prompt=q,
        )
        state.final_answer = response.content
        state.add_trace_event("baseline_done", {
            "tokens_in": response.input_tokens,
            "tokens_out": response.output_tokens,
        })
        return state

    def multi_agent_runner(q: str) -> ResearchState:
        state = ResearchState(request=ResearchQuery(query=q))
        return MultiAgentWorkflow().run(state)

    console.print("[bold]Running baseline...[/bold]")
    _, m_baseline = run_benchmark("single-agent-baseline", query, baseline_runner)

    console.print("[bold]Running multi-agent...[/bold]")
    _, m_multi = run_benchmark("multi-agent-workflow", query, multi_agent_runner)

    report = render_markdown_report([m_baseline, m_multi])
    out = "reports/benchmark_report.md"
    import pathlib
    pathlib.Path(out).write_text(report, encoding="utf-8")
    console.print(report)
    console.print(f"[green]Report saved to {out}[/green]")


@app.command()
def samples(
    query: Annotated[str, typer.Option("--query", "-q")] = "What is GraphRAG and how does it work?",
) -> None:
    """Run baseline and multi-agent, save final answers to reports/sample_outputs.md."""
    import pathlib
    _init()

    console.print("[bold]Running baseline...[/bold]")
    b_state = ResearchState(request=ResearchQuery(query=query))
    b_llm = LLMClient()
    b_resp = b_llm.complete(
        system_prompt=_BASELINE_SYSTEM_PROMPT,
        user_prompt=query,
    )
    b_state.final_answer = b_resp.content

    console.print("[bold]Running multi-agent...[/bold]")
    m_state = MultiAgentWorkflow().run(ResearchState(request=ResearchQuery(query=query)))

    md = "\n".join([
        "# Sample Outputs",
        "",
        f"**Query**: {query}",
        "",
        "---",
        "",
        "## Single-Agent Baseline",
        "",
        b_state.final_answer or "_No answer_",
        "",
        "---",
        "",
        "## Multi-Agent Workflow",
        "",
        m_state.final_answer or "_No answer_",
        "",
        "---",
        "",
        "## Sources (Multi-Agent)",
        "",
        *[f"- [{s.title}]({s.url})" for s in m_state.sources],
    ])

    out = pathlib.Path("reports/sample_outputs.md")
    out.write_text(md, encoding="utf-8")
    console.print(f"[green]Saved to {out}[/green]")


if __name__ == "__main__":
    app()
