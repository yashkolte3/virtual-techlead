"""Explain service — deep-dive into a specific component."""

from __future__ import annotations

from app.schemas.graph import (
    ExplainResponse,
    GraphEdge,
    GraphNode,
    KnowledgeGraph,
    Layer,
)
from app.llm.base import LLMProvider


def build_explain_context(
    graph: KnowledgeGraph,
    path: str,
) -> ExplainResponse:
    """Build context for explaining a specific file or function."""
    nodes = graph.nodes
    edges = graph.edges
    layers = graph.layers

    target_node: GraphNode | None = None

    # Check for path:function format
    colon_idx = path.rfind(":")
    if colon_idx > 0 and "://" not in path:
        file_path = path[:colon_idx]
        func_name = path[colon_idx + 1:]
        target_node = next(
            (n for n in nodes if n.file_path == file_path and n.name == func_name),
            None,
        )

    # Fall back to file path match
    if target_node is None:
        target_node = next((n for n in nodes if n.file_path == path), None)

    # Fall back to name match
    if target_node is None:
        target_node = next((n for n in nodes if n.name == path), None)

    if target_node is None:
        return ExplainResponse()

    # Find child nodes (contained by this node)
    child_nodes = [
        n for n in nodes
        if any(
            e.source == target_node.id and e.target == n.id and e.type.value == "contains"
            for e in edges
        )
    ]

    all_related_ids = {target_node.id} | {c.id for c in child_nodes}

    # Find connected nodes (1-hop, excluding children and self)
    connected_ids: set[str] = set()
    relevant_edges: list[GraphEdge] = []
    for edge in edges:
        if edge.source in all_related_ids or edge.target in all_related_ids:
            relevant_edges.append(edge)
            if edge.source in all_related_ids and edge.target not in all_related_ids:
                connected_ids.add(edge.target)
            if edge.target in all_related_ids and edge.source not in all_related_ids:
                connected_ids.add(edge.source)

    connected_nodes = [n for n in nodes if n.id in connected_ids]
    layer = next((l for l in layers if target_node.id in l.node_ids), None)

    return ExplainResponse(
        target_node=target_node,
        child_nodes=child_nodes,
        connected_nodes=connected_nodes,
        relevant_edges=relevant_edges,
        layer=layer,
    )


def format_explain_prompt(ctx: ExplainResponse) -> str:
    """Format the explain context as a prompt for the LLM."""
    if not ctx.target_node:
        return ""

    tn = ctx.target_node
    lines = [
        f"# Deep Dive: {tn.name}",
        "",
        f"**Type:** {tn.type.value} | **Complexity:** {tn.complexity.value}",
    ]
    if tn.file_path:
        lines.append(f"**File:** `{tn.file_path}`")
    if tn.line_range:
        lines.append(f"**Lines:** {tn.line_range[0]}-{tn.line_range[1]}")
    lines.extend(["", f"**Summary:** {tn.summary}", ""])

    if ctx.layer:
        lines.extend([f"## Architectural Layer: {ctx.layer.name}", ctx.layer.description, ""])

    if ctx.child_nodes:
        lines.append("## Internal Components")
        for child in ctx.child_nodes:
            lines.append(f"- **{child.name}** ({child.type.value}): {child.summary}")
        lines.append("")

    if ctx.connected_nodes:
        lines.append("## Connected Components")
        for node in ctx.connected_nodes:
            lines.append(f"- **{node.name}** ({node.type.value}): {node.summary}")
        lines.append("")

    if ctx.relevant_edges:
        all_nodes = [tn] + ctx.child_nodes + ctx.connected_nodes
        node_map = {n.id: n for n in all_nodes}
        lines.append("## Relationships")
        for edge in ctx.relevant_edges:
            if edge.type.value == "contains":
                continue
            src = node_map.get(edge.source)
            tgt = node_map.get(edge.target)
            src_name = src.name if src else edge.source
            tgt_name = tgt.name if tgt else edge.target
            desc = f" — {edge.description}" if edge.description else ""
            lines.append(f"- {src_name} --[{edge.type.value}]--> {tgt_name}{desc}")
        lines.append("")

    return "\n".join(lines)


async def explain_component(
    graph: KnowledgeGraph,
    path: str,
    llm: LLMProvider,
) -> ExplainResponse:
    """Build context and generate explanation via LLM."""
    ctx = build_explain_context(graph, path)
    if not ctx.target_node:
        return ctx

    prompt = format_explain_prompt(ctx)
    prompt += "\n\nProvide a thorough explanation of this component: what it does, how data flows through it, how it interacts with connected components, and any noteworthy patterns."

    system_prompt = "You are an expert software architect. Explain this code component clearly for someone who may not know the programming language."

    explanation = await llm.generate(prompt, system_prompt=system_prompt)
    ctx.explanation = explanation
    return ctx
