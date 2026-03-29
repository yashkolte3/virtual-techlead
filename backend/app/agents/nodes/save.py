"""Save node — persists the validated knowledge graph to the database."""

from __future__ import annotations

import logging

from app.agents.state import AnalysisState

logger = logging.getLogger(__name__)


def save_node(state: AnalysisState) -> AnalysisState:
    """Mark pipeline as complete. DB persistence is handled by the pipeline runner."""
    validated = state.get("validated_graph")

    if not validated:
        return {
            **state,
            "error": state.get("error") or "No validated graph to save",
            "current_phase": "save",
            "progress_pct": 1.0,
        }

    node_count = len(validated.get("nodes", []))
    edge_count = len(validated.get("edges", []))
    logger.info(f"Pipeline complete: {node_count} nodes, {edge_count} edges ready to save")

    return {
        **state,
        "current_phase": "save",
        "progress_pct": 1.0,
    }
