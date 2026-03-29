"""Analyzer node — runs tree-sitter structural extraction on all files."""

from __future__ import annotations

import logging

from app.agents.state import AnalysisState
from app.parsers.import_resolver import build_import_edges
from app.parsers.tree_sitter_analyzer import TreeSitterAnalyzer

logger = logging.getLogger(__name__)


def analyzer_node(state: AnalysisState) -> AnalysisState:
    """Analyze all scanned files with tree-sitter for structural extraction."""
    file_contents = state.get("file_contents", {})

    if not file_contents:
        return {**state, "error": "No files to analyze", "current_phase": "analyze"}

    analyzer = TreeSitterAnalyzer()
    file_analyses = analyzer.analyze_files(file_contents)
    project_files = set(file_contents.keys())
    import_edges = build_import_edges(file_analyses, project_files)

    total_functions = sum(len(a.functions) for a in file_analyses)
    total_classes = sum(len(a.classes) for a in file_analyses)
    total_imports = sum(len(a.imports) for a in file_analyses)

    logger.info(
        f"Analyzed {len(file_analyses)} files: "
        f"{total_functions} functions, {total_classes} classes, "
        f"{total_imports} imports, {len(import_edges)} import edges"
    )

    return {
        **state,
        "file_analyses": file_analyses,
        "import_edges": import_edges,
        "current_phase": "analyze",
        "progress_pct": 0.25,
    }
