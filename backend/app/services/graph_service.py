"""Graph retrieval and search service."""

from __future__ import annotations

from app.core.search_engine import SearchEngine, SearchResult
from app.schemas.graph import (
    GraphEdge,
    GraphNode,
    KnowledgeGraph,
    Layer,
    TourStep,
)


def get_node_by_id(graph: KnowledgeGraph, node_id: str) -> GraphNode | None:
    for node in graph.nodes:
        if node.id == node_id:
            return node
    return None


def get_connected_edges(graph: KnowledgeGraph, node_id: str) -> list[GraphEdge]:
    return [e for e in graph.edges if e.source == node_id or e.target == node_id]


def get_layer_for_node(graph: KnowledgeGraph, node_id: str) -> Layer | None:
    for layer in graph.layers:
        if node_id in layer.node_ids:
            return layer
    return None


def filter_nodes(
    graph: KnowledgeGraph,
    *,
    node_type: str | None = None,
    layer_id: str | None = None,
) -> list[GraphNode]:
    nodes = graph.nodes
    if node_type:
        nodes = [n for n in nodes if n.type.value == node_type]
    if layer_id:
        layer = next((l for l in graph.layers if l.id == layer_id), None)
        if layer:
            layer_set = set(layer.node_ids)
            nodes = [n for n in nodes if n.id in layer_set]
    return nodes


def filter_edges(graph: KnowledgeGraph, *, edge_type: str | None = None) -> list[GraphEdge]:
    edges = graph.edges
    if edge_type:
        edges = [e for e in edges if e.type.value == edge_type]
    return edges


def search_graph(graph: KnowledgeGraph, query: str, mode: str = "fuzzy", limit: int = 50) -> list[SearchResult]:
    engine = SearchEngine(graph.nodes)
    return engine.search(query, limit=limit)
