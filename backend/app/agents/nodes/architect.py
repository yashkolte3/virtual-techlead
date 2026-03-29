"""Architect node — uses LLM to identify architectural layers."""

from __future__ import annotations

import json
import logging
from typing import Any

from app.agents.state import AnalysisState
from app.llm.factory import get_llm_provider

logger = logging.getLogger(__name__)

LAYER_PROMPT = """Analyze the following codebase structure and organize files into architectural layers.

## Project Files

{file_list}

## Instructions

Group the files into logical architectural layers. Common patterns include:
- API / Routes / Controllers
- Services / Business Logic
- Data / Models / Repositories
- Utilities / Helpers / Config
- Tests

Respond with ONLY a JSON array of layers. Each layer should have:
- "id": a kebab-case identifier
- "name": a human-readable name
- "description": what this layer does
- "node_ids": array of file node IDs (format: "file-<path>" where / becomes -)

Example:
[
  {{"id": "api-layer", "name": "API Layer", "description": "HTTP endpoints and routing", "node_ids": ["file-src-routes-index.ts"]}}
]
"""


async def architect_node(state: AnalysisState) -> AnalysisState:
    """Identify architectural layers using LLM analysis."""
    raw_graph = state.get("raw_graph", {})
    nodes = raw_graph.get("nodes", [])

    file_nodes = [n for n in nodes if n.get("type") == "file"]
    if not file_nodes:
        return {**state, "layers": [], "current_phase": "architecture", "progress_pct": 0.6}

    # Build file list for prompt
    file_list = "\n".join(f"- {n['file_path']} (id: {n['id']})" for n in file_nodes)

    prompt = LAYER_PROMPT.format(file_list=file_list)
    system_prompt = "You are an expert software architect. Respond only with valid JSON."

    try:
        import asyncio
        llm = get_llm_provider()
        response = await asyncio.wait_for(
            llm.generate(prompt, system_prompt=system_prompt),
            timeout=30,
        )

        # Parse JSON response
        layers = json.loads(response)
        if not isinstance(layers, list):
            layers = [layers]

        # Validate node_ids reference actual nodes
        valid_node_ids = {n["id"] for n in nodes}
        for layer in layers:
            layer["node_ids"] = [nid for nid in layer.get("node_ids", []) if nid in valid_node_ids]

    except Exception as e:
        logger.warning(f"LLM layer detection failed, using heuristic: {e}")
        layers = _heuristic_layers(file_nodes)

    return {
        **state,
        "layers": layers,
        "current_phase": "architecture",
        "progress_pct": 0.6,
    }


def _heuristic_layers(file_nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fallback: assign layers by file path patterns."""
    layer_patterns = {
        "api-layer": {
            "name": "API / Routes",
            "description": "HTTP endpoints and route handlers",
            "patterns": ("api/", "routes/", "controllers/", "views/", "handlers/", "endpoints/"),
        },
        "service-layer": {
            "name": "Services / Business Logic",
            "description": "Core business logic and service orchestration",
            "patterns": ("services/", "service/", "business/", "domain/", "core/"),
        },
        "data-layer": {
            "name": "Data / Models",
            "description": "Data models, schemas, and database access",
            "patterns": ("models/", "schemas/", "entities/", "database/", "db/", "repositories/", "dao/"),
        },
        "util-layer": {
            "name": "Utilities / Config",
            "description": "Shared utilities, helpers, and configuration",
            "patterns": ("utils/", "helpers/", "config/", "common/", "shared/", "lib/"),
        },
        "test-layer": {
            "name": "Tests",
            "description": "Test files and test utilities",
            "patterns": ("test/", "tests/", "spec/", "__tests__/", ".test.", ".spec."),
        },
    }

    layers: dict[str, dict[str, Any]] = {}

    for node in file_nodes:
        fp = node.get("file_path", "").lower()
        assigned = False

        for layer_id, info in layer_patterns.items():
            if any(pat in fp for pat in info["patterns"]):
                if layer_id not in layers:
                    layers[layer_id] = {
                        "id": layer_id,
                        "name": info["name"],
                        "description": info["description"],
                        "node_ids": [],
                    }
                layers[layer_id]["node_ids"].append(node["id"])
                assigned = True
                break

        if not assigned:
            if "misc-layer" not in layers:
                layers["misc-layer"] = {
                    "id": "misc-layer",
                    "name": "Other",
                    "description": "Files not categorized into a specific layer",
                    "node_ids": [],
                }
            layers["misc-layer"]["node_ids"].append(node["id"])

    return list(layers.values())
