"""Assembler node — builds raw knowledge graph from structural data + LLM summaries."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from app.agents.state import AnalysisState
from app.parsers.tree_sitter_analyzer import FileAnalysis

logger = logging.getLogger(__name__)


def _make_id(prefix: str, name: str) -> str:
    """Generate a deterministic ID from prefix and name."""
    return f"{prefix}-{name}".replace("/", "-").replace("\\", "-").replace(" ", "_")


def assembler_node(state: AnalysisState) -> AnalysisState:
    """Assemble a raw knowledge graph from tree-sitter analysis and LLM summaries."""
    file_analyses: list[FileAnalysis] = state.get("file_analyses", [])
    import_edges: list[tuple[str, str]] = state.get("import_edges", [])
    summaries: dict[str, dict[str, Any]] = state.get("node_summaries", {})
    project_name = state.get("project_name", "Unknown")

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    # Track file path -> node ID mapping
    file_node_map: dict[str, str] = {}

    for analysis in file_analyses:
        # File node
        file_id = _make_id("file", analysis.file_path)
        file_node_map[analysis.file_path] = file_id

        file_summary = summaries.get(file_id, {})
        nodes.append({
            "id": file_id,
            "type": "file",
            "name": analysis.file_path.rsplit("/", 1)[-1],
            "file_path": analysis.file_path,
            "summary": file_summary.get("summary", f"Source file: {analysis.file_path}"),
            "tags": file_summary.get("tags", [analysis.language]),
            "complexity": file_summary.get("complexity", "moderate"),
        })

        # Class nodes
        for cls in analysis.classes:
            cls_id = _make_id("class", f"{analysis.file_path}:{cls.name}")
            cls_summary = summaries.get(cls_id, {})
            nodes.append({
                "id": cls_id,
                "type": "class",
                "name": cls.name,
                "file_path": analysis.file_path,
                "line_range": [cls.start_line, cls.end_line],
                "summary": cls_summary.get("summary", cls.docstring or f"Class {cls.name}"),
                "tags": cls_summary.get("tags", cls.decorators[:3] if cls.decorators else []),
                "complexity": cls_summary.get("complexity", "moderate"),
            })

            # File -> contains -> Class
            edges.append({
                "source": file_id,
                "target": cls_id,
                "type": "contains",
                "direction": "forward",
                "weight": 1.0,
            })

            # Inheritance edges
            for base in cls.base_classes:
                edges.append({
                    "source": cls_id,
                    "target": f"class-{base}",  # May be resolved later
                    "type": "inherits",
                    "direction": "forward",
                    "weight": 0.9,
                    "description": f"{cls.name} extends {base}",
                })

            # Method nodes
            for method in cls.methods:
                method_id = _make_id("fn", f"{analysis.file_path}:{cls.name}.{method.name}")
                method_summary = summaries.get(method_id, {})
                nodes.append({
                    "id": method_id,
                    "type": "function",
                    "name": f"{cls.name}.{method.name}",
                    "file_path": analysis.file_path,
                    "line_range": [method.start_line, method.end_line],
                    "summary": method_summary.get("summary", method.docstring or f"Method {cls.name}.{method.name}"),
                    "tags": method_summary.get("tags", method.decorators[:3] if method.decorators else []),
                    "complexity": method_summary.get("complexity", "simple"),
                })

                # Class -> contains -> Method
                edges.append({
                    "source": cls_id,
                    "target": method_id,
                    "type": "contains",
                    "direction": "forward",
                    "weight": 0.8,
                })

        # Top-level function nodes
        for func in analysis.functions:
            func_id = _make_id("fn", f"{analysis.file_path}:{func.name}")
            func_summary = summaries.get(func_id, {})
            nodes.append({
                "id": func_id,
                "type": "function",
                "name": func.name,
                "file_path": analysis.file_path,
                "line_range": [func.start_line, func.end_line],
                "summary": func_summary.get("summary", func.docstring or f"Function {func.name}"),
                "tags": func_summary.get("tags", func.decorators[:3] if func.decorators else []),
                "complexity": func_summary.get("complexity", "simple"),
            })

            # File -> contains -> Function
            edges.append({
                "source": file_id,
                "target": func_id,
                "type": "contains",
                "direction": "forward",
                "weight": 0.8,
            })

    # Import edges (file -> imports -> file)
    for source_path, target_path in import_edges:
        source_id = file_node_map.get(source_path)
        target_id = file_node_map.get(target_path)
        if source_id and target_id:
            edges.append({
                "source": source_id,
                "target": target_id,
                "type": "imports",
                "direction": "forward",
                "weight": 0.6,
            })

    # Resolve inheritance references — match by class name
    class_name_to_id: dict[str, str] = {}
    for node_data in nodes:
        if node_data["type"] == "class":
            class_name_to_id[node_data["name"]] = node_data["id"]

    resolved_edges: list[dict[str, Any]] = []
    for edge_data in edges:
        if edge_data["type"] == "inherits":
            target = edge_data["target"]
            if target.startswith("class-"):
                base_name = target[len("class-"):]
                if base_name in class_name_to_id:
                    edge_data["target"] = class_name_to_id[base_name]
                    resolved_edges.append(edge_data)
                # else: drop the edge (external base class)
            else:
                resolved_edges.append(edge_data)
        else:
            resolved_edges.append(edge_data)

    # Detect languages used
    languages = sorted({a.language for a in file_analyses if a.language != "unknown"})

    raw_graph = {
        "version": "1.0.0",
        "project": {
            "name": project_name,
            "languages": languages,
            "frameworks": [],
            "description": f"Knowledge graph for {project_name}",
        },
        "nodes": nodes,
        "edges": resolved_edges,
        "layers": [],
        "tour": [],
    }

    logger.info(f"Assembled graph: {len(nodes)} nodes, {len(resolved_edges)} edges")

    return {
        **state,
        "raw_graph": raw_graph,
        "current_phase": "assemble",
        "progress_pct": 0.45,
    }
