"""Diff analysis service — map changed files to graph impact."""

from __future__ import annotations

from app.schemas.graph import (
    DiffResponse,
    GraphEdge,
    GraphNode,
    KnowledgeGraph,
    Layer,
)


def build_diff_context(
    graph: KnowledgeGraph,
    changed_files: list[str],
) -> DiffResponse:
    """Map changed file paths to knowledge graph nodes and identify ripple effects."""
    nodes = graph.nodes
    edges = graph.edges
    layers = graph.layers

    changed_node_ids: set[str] = set()
    unmapped_files: list[str] = []

    for file_path in changed_files:
        mapped = False
        for node in nodes:
            if node.file_path == file_path:
                changed_node_ids.add(node.id)
                mapped = True
        if not mapped:
            unmapped_files.append(file_path)

    # Include "contains" children of changed file nodes
    for edge in edges:
        if edge.type.value == "contains" and edge.source in changed_node_ids:
            changed_node_ids.add(edge.target)

    changed_nodes = [n for n in nodes if n.id in changed_node_ids]

    # Find affected nodes: 1-hop neighbors (excluding already changed)
    affected_node_ids: set[str] = set()
    impacted_edges: list[GraphEdge] = []

    for edge in edges:
        source_changed = edge.source in changed_node_ids
        target_changed = edge.target in changed_node_ids

        if source_changed or target_changed:
            impacted_edges.append(edge)
            if source_changed and edge.target not in changed_node_ids:
                affected_node_ids.add(edge.target)
            if target_changed and edge.source not in changed_node_ids:
                affected_node_ids.add(edge.source)

    affected_nodes = [n for n in nodes if n.id in affected_node_ids]

    all_impacted = changed_node_ids | affected_node_ids
    affected_layers = [l for l in layers if any(nid in all_impacted for nid in l.node_ids)]

    # Risk assessment
    risk_parts: list[str] = []
    complex_changes = [n for n in changed_nodes if n.complexity.value == "complex"]
    cross_layer_count = len(set(l.id for l in affected_layers))

    if complex_changes:
        risk_parts.append(f"High complexity: {len(complex_changes)} complex component(s) changed: {', '.join(n.name for n in complex_changes)}")
    if cross_layer_count > 1:
        risk_parts.append(f"Cross-layer impact: Changes span {cross_layer_count} architectural layers")
    if len(affected_nodes) > 5:
        risk_parts.append(f"Wide blast radius: {len(affected_nodes)} components affected downstream")
    if unmapped_files:
        risk_parts.append(f"New/unmapped files: {len(unmapped_files)} files not in the knowledge graph")
    if not risk_parts:
        risk_parts.append("Low risk: Changes are localized with limited downstream impact.")

    return DiffResponse(
        changed_nodes=changed_nodes,
        affected_nodes=affected_nodes,
        impacted_edges=impacted_edges,
        affected_layers=affected_layers,
        risk_summary="\n".join(f"- {r}" for r in risk_parts),
    )
