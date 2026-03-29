"""Tour generator node — creates guided codebase tour using LLM."""

from __future__ import annotations

import json
import logging
from typing import Any

from app.agents.state import AnalysisState
from app.llm.factory import get_llm_provider

logger = logging.getLogger(__name__)

TOUR_PROMPT = """Create a guided tour of this codebase for a new developer.

## Project: {project_name}

## Architectural Layers
{layers_text}

## Key Components
{components_text}

## Instructions

Create a logical sequence of steps (3-8 steps) that guides a new developer through the codebase.
Start from the entry point and progressively reveal more complexity.

Respond with ONLY a JSON array of tour steps:
[
  {{"order": 1, "title": "Step title", "description": "What to look at and why", "node_ids": ["relevant-node-ids"]}}
]
"""


async def tour_node(state: AnalysisState) -> AnalysisState:
    """Generate a guided codebase tour using LLM."""
    raw_graph = state.get("raw_graph", {})
    layers = state.get("layers", [])
    nodes = raw_graph.get("nodes", [])
    project_name = state.get("project_name", "Unknown")

    if not nodes:
        return {**state, "tour_steps": [], "current_phase": "tour", "progress_pct": 0.75}

    # Build context
    layers_text = ""
    for layer in layers:
        layers_text += f"### {layer.get('name', 'Unknown')}\n{layer.get('description', '')}\n"
        for nid in layer.get("node_ids", [])[:5]:
            node = next((n for n in nodes if n["id"] == nid), None)
            if node:
                layers_text += f"  - {node['name']}: {node.get('summary', '')[:80]}\n"

    # Key components (top files + classes)
    file_nodes = [n for n in nodes if n["type"] == "file"][:10]
    class_nodes = [n for n in nodes if n["type"] == "class"][:10]
    key_components = file_nodes + class_nodes
    components_text = "\n".join(
        f"- {n['name']} ({n['type']}): {n.get('summary', '')[:80]}" for n in key_components
    )

    prompt = TOUR_PROMPT.format(
        project_name=project_name,
        layers_text=layers_text,
        components_text=components_text,
    )

    try:
        import asyncio
        llm = get_llm_provider()
        response = await asyncio.wait_for(
            llm.generate(prompt, system_prompt="You are an expert software architect. Respond only with valid JSON."),
            timeout=30,
        )

        tour_steps = json.loads(response)
        if not isinstance(tour_steps, list):
            tour_steps = [tour_steps]

        # Validate node_ids
        valid_ids = {n["id"] for n in nodes}
        for step in tour_steps:
            step["node_ids"] = [nid for nid in step.get("node_ids", []) if nid in valid_ids]

    except Exception as e:
        logger.warning(f"LLM tour generation failed, using heuristic: {e}")
        tour_steps = _heuristic_tour(nodes, layers)

    return {
        **state,
        "tour_steps": tour_steps,
        "current_phase": "tour",
        "progress_pct": 0.75,
    }


def _heuristic_tour(nodes: list[dict], layers: list[dict]) -> list[dict]:
    """Fallback tour generation based on heuristics."""
    steps: list[dict] = []
    order = 1

    # Step 1: Entry points
    entry_files = [n for n in nodes if n["type"] == "file" and any(
        kw in n.get("name", "").lower() for kw in ("main", "app", "index", "server")
    )]
    if entry_files:
        steps.append({
            "order": order,
            "title": "Entry Points",
            "description": "Start by understanding the application entry points and how the project boots up.",
            "node_ids": [n["id"] for n in entry_files[:3]],
        })
        order += 1

    # Step 2-N: One step per architectural layer
    for layer in layers:
        if layer.get("node_ids"):
            steps.append({
                "order": order,
                "title": f"Explore: {layer.get('name', 'Layer')}",
                "description": layer.get("description", "Explore this architectural layer."),
                "node_ids": layer["node_ids"][:5],
            })
            order += 1

    # Final: Complex components
    complex_nodes = [n for n in nodes if n.get("complexity") == "complex"]
    if complex_nodes:
        steps.append({
            "order": order,
            "title": "Deep Dive: Complex Areas",
            "description": "These components have higher complexity and may need more attention.",
            "node_ids": [n["id"] for n in complex_nodes[:5]],
        })

    return steps
