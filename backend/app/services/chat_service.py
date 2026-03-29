"""Chat service — build context from knowledge graph and query LLM."""

from __future__ import annotations

from app.core.search_engine import SearchEngine
from app.schemas.graph import (
    ChatResponse,
    GraphEdge,
    GraphNode,
    KnowledgeGraph,
    Layer,
)
from app.llm.base import LLMProvider


def build_chat_context(
    graph: KnowledgeGraph,
    query: str,
    max_nodes: int = 15,
) -> tuple[list[GraphNode], list[GraphEdge], list[Layer]]:
    """Search graph for relevant nodes, expand 1-hop, collect layers."""
    engine = SearchEngine(graph.nodes)
    results = engine.search(query, limit=max_nodes)

    matched_ids = {r.node_id for r in results}

    # Expand to 1-hop neighbors
    expanded_ids = set(matched_ids)
    for edge in graph.edges:
        if edge.source in matched_ids:
            expanded_ids.add(edge.target)
        if edge.target in matched_ids:
            expanded_ids.add(edge.source)

    node_map = {n.id: n for n in graph.nodes}
    relevant_nodes = [node_map[nid] for nid in expanded_ids if nid in node_map]
    relevant_edges = [e for e in graph.edges if e.source in expanded_ids and e.target in expanded_ids]
    relevant_layers = [l for l in graph.layers if any(nid in expanded_ids for nid in l.node_ids)]

    return relevant_nodes, relevant_edges, relevant_layers


def format_context_for_prompt(
    graph: KnowledgeGraph,
    nodes: list[GraphNode],
    edges: list[GraphEdge],
    layers: list[Layer],
    query: str,
) -> str:
    """Format the chat context as markdown for the LLM prompt."""
    lines = [
        f"# Project: {graph.project.name}",
        "",
        graph.project.description,
        "",
        f"**Languages:** {', '.join(graph.project.languages)}",
        f"**Frameworks:** {', '.join(graph.project.frameworks)}",
        "",
    ]

    if layers:
        lines.append("## Relevant Layers")
        lines.append("")
        for layer in layers:
            lines.append(f"### {layer.name}")
            lines.append(layer.description)
            lines.append("")

    if nodes:
        lines.append("## Code Components")
        lines.append("")
        for node in nodes:
            lines.append(f"### {node.name} ({node.type.value})")
            if node.file_path:
                lines.append(f"- **File:** {node.file_path}")
            lines.append(f"- **Complexity:** {node.complexity.value}")
            lines.append(f"- **Summary:** {node.summary}")
            if node.tags:
                lines.append(f"- **Tags:** {', '.join(node.tags)}")
            lines.append("")

    if edges:
        node_map = {n.id: n for n in nodes}
        lines.append("## Relationships")
        lines.append("")
        for edge in edges:
            src = node_map.get(edge.source)
            tgt = node_map.get(edge.target)
            src_name = src.name if src else edge.source
            tgt_name = tgt.name if tgt else edge.target
            line = f"- {src_name} --[{edge.type.value}]--> {tgt_name}"
            if edge.description:
                line += f": {edge.description}"
            lines.append(line)
        lines.append("")

    lines.append(f"## User Question\n\n{query}")

    return "\n".join(lines)


async def chat_with_graph(
    graph: KnowledgeGraph,
    query: str,
    llm: LLMProvider,
) -> ChatResponse:
    """Build context and query the LLM."""
    nodes, edges, layers = build_chat_context(graph, query)
    prompt = format_context_for_prompt(graph, nodes, edges, layers, query)

    system_prompt = (
        "You are an expert software architect. Answer the user's question about the codebase "
        "using ONLY the knowledge graph context provided. Reference specific files, functions, "
        "and relationships. Be concise but thorough."
    )

    answer = await llm.generate(prompt, system_prompt=system_prompt)

    return ChatResponse(answer=answer, relevant_nodes=nodes, relevant_edges=edges)
