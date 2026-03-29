"""LangGraph analysis pipeline state definition."""

from __future__ import annotations

from typing import Any, TypedDict

from app.parsers.tree_sitter_analyzer import FileAnalysis


class AnalysisState(TypedDict, total=False):
    """State passed through the LangGraph analysis pipeline."""

    # Input
    project_id: str
    project_path: str
    project_name: str

    # Scanner output
    file_paths: list[str]
    file_contents: dict[str, str]  # {path: content}
    file_count: int

    # Tree-sitter structural output
    file_analyses: list[FileAnalysis]
    import_edges: list[tuple[str, str]]

    # LLM-enhanced analysis output
    node_summaries: dict[str, dict[str, Any]]  # {node_id: {summary, tags, complexity}}

    # Assembly output
    raw_graph: dict[str, Any]

    # Architecture output
    layers: list[dict[str, Any]]

    # Tour output
    tour_steps: list[dict[str, Any]]

    # Review output
    validated_graph: dict[str, Any]
    validation_issues: list[str]

    # Pipeline control
    current_phase: str
    error: str | None
    progress_pct: float
