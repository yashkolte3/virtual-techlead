"""Graph validation, sanitization, normalization, and auto-fix.

Ported from Understand-Anything's schema.ts — 4-tier validation pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from app.schemas.graph import (
    COMPLEXITY_ALIASES,
    DIRECTION_ALIASES,
    EDGE_TYPE_ALIASES,
    NODE_TYPE_ALIASES,
    Complexity,
    EdgeDirection,
    EdgeType,
    GraphEdge,
    GraphNode,
    KnowledgeGraph,
    Layer,
    NodeType,
    ProjectMeta,
    TourStep,
)


@dataclass
class GraphIssue:
    level: Literal["auto-corrected", "dropped", "fatal"]
    category: str
    message: str
    path: str = ""


@dataclass
class ValidationResult:
    success: bool
    data: KnowledgeGraph | None = None
    issues: list[GraphIssue] = field(default_factory=list)
    fatal: str | None = None


# ---------------------------------------------------------------------------
# Tier 1: Sanitize — null → empty, lowercase enums
# ---------------------------------------------------------------------------

def sanitize_graph(data: dict[str, Any]) -> dict[str, Any]:
    result = dict(data)

    # Null → empty array for top-level collections
    for key in ("nodes", "edges", "layers", "tour"):
        if result.get(key) is None:
            result[key] = []

    # Sanitize nodes
    if isinstance(result.get("nodes"), list):
        sanitized_nodes = []
        for node in result["nodes"]:
            if not isinstance(node, dict):
                sanitized_nodes.append(node)
                continue
            n = dict(node)
            for opt_field in ("filePath", "file_path", "lineRange", "line_range", "languageNotes", "language_notes"):
                if n.get(opt_field) is None:
                    n.pop(opt_field, None)
            if isinstance(n.get("type"), str):
                n["type"] = n["type"].lower()
            if isinstance(n.get("complexity"), str):
                n["complexity"] = n["complexity"].lower()
            sanitized_nodes.append(n)
        result["nodes"] = sanitized_nodes

    # Sanitize edges
    if isinstance(result.get("edges"), list):
        sanitized_edges = []
        for edge in result["edges"]:
            if not isinstance(edge, dict):
                sanitized_edges.append(edge)
                continue
            e = dict(edge)
            if e.get("description") is None:
                e.pop("description", None)
            if isinstance(e.get("type"), str):
                e["type"] = e["type"].lower()
            if isinstance(e.get("direction"), str):
                e["direction"] = e["direction"].lower()
            sanitized_edges.append(e)
        result["edges"] = sanitized_edges

    # Sanitize tour steps
    if isinstance(result.get("tour"), list):
        sanitized_tour = []
        for step in result["tour"]:
            if not isinstance(step, dict):
                sanitized_tour.append(step)
                continue
            s = dict(step)
            for opt_field in ("languageLesson", "language_lesson"):
                if s.get(opt_field) is None:
                    s.pop(opt_field, None)
            sanitized_tour.append(s)
        result["tour"] = sanitized_tour

    return result


# ---------------------------------------------------------------------------
# Tier 2: Normalize — resolve LLM type aliases
# ---------------------------------------------------------------------------

def normalize_graph(data: dict[str, Any]) -> dict[str, Any]:
    result = dict(data)

    if isinstance(result.get("nodes"), list):
        normalized = []
        for node in result["nodes"]:
            if isinstance(node, dict) and isinstance(node.get("type"), str):
                alias_key = node["type"].lower()
                if alias_key in NODE_TYPE_ALIASES:
                    node = {**node, "type": NODE_TYPE_ALIASES[alias_key]}
            normalized.append(node)
        result["nodes"] = normalized

    if isinstance(result.get("edges"), list):
        normalized = []
        for edge in result["edges"]:
            if isinstance(edge, dict) and isinstance(edge.get("type"), str):
                alias_key = edge["type"].lower()
                if alias_key in EDGE_TYPE_ALIASES:
                    edge = {**edge, "type": EDGE_TYPE_ALIASES[alias_key]}
            normalized.append(edge)
        result["edges"] = normalized

    return result


# ---------------------------------------------------------------------------
# Tier 3: Auto-fix — fill defaults, coerce types, clamp weights
# ---------------------------------------------------------------------------

def auto_fix_graph(data: dict[str, Any]) -> tuple[dict[str, Any], list[GraphIssue]]:
    issues: list[GraphIssue] = []
    result = dict(data)

    # Fix nodes
    if isinstance(result.get("nodes"), list):
        fixed_nodes = []
        for i, node in enumerate(result["nodes"]):
            if not isinstance(node, dict):
                fixed_nodes.append(node)
                continue
            n = dict(node)
            name = n.get("name") or n.get("id") or f"index {i}"

            # Missing type
            if not n.get("type") or not isinstance(n.get("type"), str):
                n["type"] = "file"
                issues.append(GraphIssue("auto-corrected", "missing-field", f'nodes[{i}] ("{name}"): missing "type" — defaulted to "file"', f"nodes[{i}].type"))

            # Missing complexity
            if not n.get("complexity") or n.get("complexity") == "":
                n["complexity"] = "moderate"
                issues.append(GraphIssue("auto-corrected", "missing-field", f'nodes[{i}] ("{name}"): missing "complexity" — defaulted to "moderate"', f"nodes[{i}].complexity"))
            elif isinstance(n.get("complexity"), str) and n["complexity"] in COMPLEXITY_ALIASES:
                original = n["complexity"]
                n["complexity"] = COMPLEXITY_ALIASES[original]
                issues.append(GraphIssue("auto-corrected", "alias", f'nodes[{i}] ("{name}"): complexity "{original}" — mapped to "{n["complexity"]}"', f"nodes[{i}].complexity"))

            # Missing tags
            if not isinstance(n.get("tags"), list):
                n["tags"] = []
                issues.append(GraphIssue("auto-corrected", "missing-field", f'nodes[{i}] ("{name}"): missing "tags" — defaulted to []', f"nodes[{i}].tags"))

            # Missing summary
            if not n.get("summary") or not isinstance(n.get("summary"), str):
                n["summary"] = n.get("name", "No summary")
                issues.append(GraphIssue("auto-corrected", "missing-field", f'nodes[{i}] ("{name}"): missing "summary" — defaulted to name', f"nodes[{i}].summary"))

            fixed_nodes.append(n)
        result["nodes"] = fixed_nodes

    # Fix edges
    if isinstance(result.get("edges"), list):
        fixed_edges = []
        for i, edge in enumerate(result["edges"]):
            if not isinstance(edge, dict):
                fixed_edges.append(edge)
                continue
            e = dict(edge)

            # Missing type
            if not e.get("type") or not isinstance(e.get("type"), str):
                e["type"] = "depends_on"
                issues.append(GraphIssue("auto-corrected", "missing-field", f'edges[{i}]: missing "type" — defaulted to "depends_on"', f"edges[{i}].type"))

            # Missing direction
            if not e.get("direction") or not isinstance(e.get("direction"), str):
                e["direction"] = "forward"
                issues.append(GraphIssue("auto-corrected", "missing-field", f'edges[{i}]: missing "direction" — defaulted to "forward"', f"edges[{i}].direction"))
            elif e["direction"] in DIRECTION_ALIASES:
                original = e["direction"]
                e["direction"] = DIRECTION_ALIASES[original]
                issues.append(GraphIssue("auto-corrected", "alias", f'edges[{i}]: direction "{original}" — mapped to "{e["direction"]}"', f"edges[{i}].direction"))

            # Missing weight
            if e.get("weight") is None:
                e["weight"] = 0.5
                issues.append(GraphIssue("auto-corrected", "missing-field", f'edges[{i}]: missing "weight" — defaulted to 0.5', f"edges[{i}].weight"))
            elif isinstance(e.get("weight"), str):
                try:
                    parsed = float(e["weight"])
                    original = e["weight"]
                    e["weight"] = parsed
                    issues.append(GraphIssue("auto-corrected", "type-coercion", f'edges[{i}]: weight was string "{original}" — coerced to number', f"edges[{i}].weight"))
                except (ValueError, TypeError):
                    original = e["weight"]
                    e["weight"] = 0.5
                    issues.append(GraphIssue("auto-corrected", "type-coercion", f'edges[{i}]: weight "{original}" is not a valid number — defaulted to 0.5', f"edges[{i}].weight"))

            # Clamp weight to [0, 1]
            if isinstance(e.get("weight"), (int, float)) and (e["weight"] < 0 or e["weight"] > 1):
                original = e["weight"]
                e["weight"] = max(0.0, min(1.0, e["weight"]))
                issues.append(GraphIssue("auto-corrected", "out-of-range", f'edges[{i}]: weight {original} clamped to {e["weight"]}', f"edges[{i}].weight"))

            fixed_edges.append(e)
        result["edges"] = fixed_edges

    return result, issues


# ---------------------------------------------------------------------------
# Tier 4: Validate — parse individual elements, drop broken, check refs
# ---------------------------------------------------------------------------

_VALID_NODE_TYPES = {t.value for t in NodeType}
_VALID_EDGE_TYPES = {t.value for t in EdgeType}
_VALID_DIRECTIONS = {d.value for d in EdgeDirection}
_VALID_COMPLEXITIES = {c.value for c in Complexity}


def _validate_node(raw: dict[str, Any], index: int) -> GraphNode | None:
    """Try to parse a raw dict into a GraphNode. Returns None on failure."""
    try:
        # Handle both camelCase (LLM) and snake_case keys
        node_data = {
            "id": raw.get("id", ""),
            "type": raw.get("type", "file"),
            "name": raw.get("name", ""),
            "summary": raw.get("summary", ""),
            "tags": raw.get("tags", []),
            "complexity": raw.get("complexity", "moderate"),
        }
        fp = raw.get("file_path") or raw.get("filePath")
        if fp:
            node_data["file_path"] = fp
        lr = raw.get("line_range") or raw.get("lineRange")
        if lr and isinstance(lr, (list, tuple)) and len(lr) == 2:
            node_data["line_range"] = (int(lr[0]), int(lr[1]))
        ln = raw.get("language_notes") or raw.get("languageNotes")
        if ln:
            node_data["language_notes"] = ln

        if node_data["type"] not in _VALID_NODE_TYPES:
            return None
        if node_data["complexity"] not in _VALID_COMPLEXITIES:
            return None
        if not node_data["id"] or not node_data["name"]:
            return None

        return GraphNode(**node_data)
    except Exception:
        return None


def _validate_edge(raw: dict[str, Any], index: int) -> GraphEdge | None:
    try:
        edge_data = {
            "source": raw.get("source", ""),
            "target": raw.get("target", ""),
            "type": raw.get("type", "depends_on"),
            "direction": raw.get("direction", "forward"),
            "weight": float(raw.get("weight", 0.5)),
        }
        desc = raw.get("description")
        if desc:
            edge_data["description"] = desc

        if edge_data["type"] not in _VALID_EDGE_TYPES:
            return None
        if edge_data["direction"] not in _VALID_DIRECTIONS:
            return None
        if not edge_data["source"] or not edge_data["target"]:
            return None

        return GraphEdge(**edge_data)
    except Exception:
        return None


def validate_graph(data: Any) -> ValidationResult:
    """Full 4-tier validation pipeline. Returns ValidationResult."""
    if not isinstance(data, dict):
        return ValidationResult(success=False, fatal="Invalid input: not an object")

    # Tier 1: Sanitize
    sanitized = sanitize_graph(data)

    # Tier 2: Normalize aliases
    normalized = normalize_graph(sanitized)

    # Tier 3: Auto-fix defaults
    fixed, issues = auto_fix_graph(normalized)

    # Fatal: malformed top-level collections
    for collection in ("nodes", "edges", "layers", "tour"):
        val = fixed.get(collection)
        if val is not None and not isinstance(val, list):
            msg = f'"{collection}" must be an array when present'
            issues.append(GraphIssue("fatal", "invalid-collection", msg, collection))
            return ValidationResult(success=False, issues=issues, fatal=msg)

    # Validate project metadata
    project_raw = fixed.get("project")
    if not isinstance(project_raw, dict) or not project_raw.get("name"):
        msg = "Missing or invalid project metadata"
        return ValidationResult(success=False, issues=issues, fatal=msg)

    try:
        # Handle both camelCase and snake_case
        project = ProjectMeta(
            name=project_raw.get("name", ""),
            languages=project_raw.get("languages", []),
            frameworks=project_raw.get("frameworks", []),
            description=project_raw.get("description", ""),
            analyzed_at=project_raw.get("analyzed_at") or project_raw.get("analyzedAt", ""),
            git_commit_hash=project_raw.get("git_commit_hash") or project_raw.get("gitCommitHash", ""),
        )
    except Exception:
        return ValidationResult(success=False, issues=issues, fatal="Missing or invalid project metadata")

    # Validate nodes individually, drop broken
    valid_nodes: list[GraphNode] = []
    if isinstance(fixed.get("nodes"), list):
        for i, raw_node in enumerate(fixed["nodes"]):
            if not isinstance(raw_node, dict):
                continue
            node = _validate_node(raw_node, i)
            if node:
                valid_nodes.append(node)
            else:
                name = raw_node.get("name") or raw_node.get("id") or f"index {i}"
                issues.append(GraphIssue("dropped", "invalid-node", f'nodes[{i}] ("{name}"): validation failed — removed', f"nodes[{i}]"))

    if not valid_nodes:
        return ValidationResult(success=False, issues=issues, fatal="No valid nodes found in knowledge graph")

    # Validate edges + referential integrity
    node_ids = {n.id for n in valid_nodes}
    valid_edges: list[GraphEdge] = []
    if isinstance(fixed.get("edges"), list):
        for i, raw_edge in enumerate(fixed["edges"]):
            if not isinstance(raw_edge, dict):
                continue
            edge = _validate_edge(raw_edge, i)
            if not edge:
                issues.append(GraphIssue("dropped", "invalid-edge", f"edges[{i}]: validation failed — removed", f"edges[{i}]"))
                continue
            if edge.source not in node_ids:
                issues.append(GraphIssue("dropped", "invalid-reference", f'edges[{i}]: source "{edge.source}" does not exist in nodes — removed', f"edges[{i}].source"))
                continue
            if edge.target not in node_ids:
                issues.append(GraphIssue("dropped", "invalid-reference", f'edges[{i}]: target "{edge.target}" does not exist in nodes — removed', f"edges[{i}].target"))
                continue
            valid_edges.append(edge)

    # Validate layers
    valid_layers: list[Layer] = []
    if isinstance(fixed.get("layers"), list):
        for i, raw_layer in enumerate(fixed["layers"]):
            if not isinstance(raw_layer, dict):
                continue
            try:
                layer_node_ids = raw_layer.get("node_ids") or raw_layer.get("nodeIds", [])
                filtered_ids = [nid for nid in layer_node_ids if nid in node_ids]
                layer = Layer(
                    id=raw_layer.get("id", f"layer-{i}"),
                    name=raw_layer.get("name", f"Layer {i}"),
                    description=raw_layer.get("description", ""),
                    node_ids=filtered_ids,
                )
                valid_layers.append(layer)
            except Exception:
                issues.append(GraphIssue("dropped", "invalid-layer", f"layers[{i}]: validation failed — removed", f"layers[{i}]"))

    # Validate tour steps
    valid_tour: list[TourStep] = []
    if isinstance(fixed.get("tour"), list):
        for i, raw_step in enumerate(fixed["tour"]):
            if not isinstance(raw_step, dict):
                continue
            try:
                step_node_ids = raw_step.get("node_ids") or raw_step.get("nodeIds", [])
                filtered_ids = [nid for nid in step_node_ids if nid in node_ids]
                lesson = raw_step.get("language_lesson") or raw_step.get("languageLesson")
                step = TourStep(
                    order=int(raw_step.get("order", i)),
                    title=raw_step.get("title", f"Step {i}"),
                    description=raw_step.get("description", ""),
                    node_ids=filtered_ids,
                    language_lesson=lesson,
                )
                valid_tour.append(step)
            except Exception:
                issues.append(GraphIssue("dropped", "invalid-tour-step", f"tour[{i}]: validation failed — removed", f"tour[{i}]"))

    graph = KnowledgeGraph(
        version=fixed.get("version", "1.0.0") if isinstance(fixed.get("version"), str) else "1.0.0",
        project=project,
        nodes=valid_nodes,
        edges=valid_edges,
        layers=valid_layers,
        tour=sorted(valid_tour, key=lambda s: s.order),
    )

    return ValidationResult(success=True, data=graph, issues=issues)
