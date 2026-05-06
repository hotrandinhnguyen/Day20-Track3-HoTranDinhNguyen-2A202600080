"""Tracing hooks — LangSmith provider + local fallback."""

import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager
from time import perf_counter
from typing import Any

logger = logging.getLogger(__name__)


def configure_tracing(api_key: str | None, project: str) -> None:
    """Enable LangSmith auto-tracing for LangGraph if API key is available."""
    if not api_key:
        logger.info("No LANGSMITH_API_KEY — tracing disabled, using local spans only.")
        return

    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = api_key
    os.environ["LANGCHAIN_PROJECT"] = project
    logger.info("LangSmith tracing enabled → project: %s", project)


@contextmanager
def trace_span(name: str, attributes: dict[str, Any] | None = None) -> Iterator[dict[str, Any]]:
    """Local span context; LangSmith captures LangGraph nodes automatically."""
    started = perf_counter()
    span: dict[str, Any] = {"name": name, "attributes": attributes or {}, "duration_seconds": None}
    try:
        yield span
    finally:
        span["duration_seconds"] = perf_counter() - started
        logger.debug("span %s finished in %.3fs", name, span["duration_seconds"])
