"""Reviewer node — validates and finalizes the knowledge graph."""

from __future__ import annotations

import logging
from typing import Any

from app.agents.state import AnalysisState
from app.core.graph_validation import validate_graph

logger = logging.getLogger(__name__)


def reviewer_node(state: AnalysisState) -> AnalysisState:
    """Validate the assembled graph through the 4-tier validation pipeline."""
    raw_graph: dict[str, Any] = state.get("raw_graph", {})
    layers = state.get("layers", [])
    tour_steps = state.get("tour_steps", [])

    # Inject layers and tour into graph
    raw_graph["layers"] = layers
    raw_graph["tour"] = tour_steps

    result = validate_graph(raw_graph)

    issues = [f"[{i.level}] {i.category}: {i.message}" for i in result.issues]

    if not result.success:
        logger.error(f"Graph validation failed: {result.fatal}")
        return {
            **state,
            "error": result.fatal,
            "validation_issues": issues,
            "current_phase": "review",
            "progress_pct": 0.85,
        }

    logger.info(
        f"Graph validated: {len(result.data.nodes)} nodes, "
        f"{len(result.data.edges)} edges, "
        f"{len(result.issues)} issues auto-corrected/dropped"
    )

    validated = result.data.model_dump()

    return {
        **state,
        "validated_graph": validated,
        "validation_issues": issues,
        "current_phase": "review",
        "progress_pct": 0.9,
    }
