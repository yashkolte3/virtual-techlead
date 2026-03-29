"""Shared fixtures for all backend tests."""

from __future__ import annotations

import pytest

from app.schemas.graph import (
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


@pytest.fixture()
def sample_nodes() -> list[GraphNode]:
    return [
        GraphNode(id="f1", type=NodeType.FILE, name="main.py", file_path="src/main.py", summary="Entry point", tags=["entry"], complexity=Complexity.SIMPLE),
        GraphNode(id="f2", type=NodeType.FILE, name="utils.py", file_path="src/utils.py", summary="Utility helpers", tags=["utils"], complexity=Complexity.MODERATE),
        GraphNode(id="c1", type=NodeType.CLASS, name="App", file_path="src/main.py", summary="Main application class", tags=["app", "core"], complexity=Complexity.COMPLEX),
        GraphNode(id="fn1", type=NodeType.FUNCTION, name="run", file_path="src/main.py", summary="Run the app", tags=["entry"], complexity=Complexity.SIMPLE),
        GraphNode(id="fn2", type=NodeType.FUNCTION, name="parse_config", file_path="src/utils.py", summary="Parse configuration file", tags=["config", "utils"], complexity=Complexity.MODERATE),
        GraphNode(id="m1", type=NodeType.MODULE, name="core", summary="Core module", tags=["core"], complexity=Complexity.MODERATE),
    ]


@pytest.fixture()
def sample_edges() -> list[GraphEdge]:
    return [
        GraphEdge(source="f1", target="c1", type=EdgeType.CONTAINS, direction=EdgeDirection.FORWARD, weight=1.0),
        GraphEdge(source="f1", target="fn1", type=EdgeType.CONTAINS, direction=EdgeDirection.FORWARD, weight=1.0),
        GraphEdge(source="f2", target="fn2", type=EdgeType.CONTAINS, direction=EdgeDirection.FORWARD, weight=1.0),
        GraphEdge(source="c1", target="fn1", type=EdgeType.CONTAINS, direction=EdgeDirection.FORWARD, weight=0.8),
        GraphEdge(source="fn1", target="fn2", type=EdgeType.CALLS, direction=EdgeDirection.FORWARD, weight=0.7),
        GraphEdge(source="f1", target="f2", type=EdgeType.IMPORTS, direction=EdgeDirection.FORWARD, weight=0.6),
        GraphEdge(source="m1", target="f1", type=EdgeType.CONTAINS, direction=EdgeDirection.FORWARD, weight=1.0),
        GraphEdge(source="m1", target="f2", type=EdgeType.CONTAINS, direction=EdgeDirection.FORWARD, weight=1.0),
    ]


@pytest.fixture()
def sample_layers() -> list[Layer]:
    return [
        Layer(id="layer-core", name="Core", description="Core application logic", node_ids=["f1", "c1", "fn1"]),
        Layer(id="layer-util", name="Utilities", description="Utility functions", node_ids=["f2", "fn2"]),
    ]


@pytest.fixture()
def sample_tour() -> list[TourStep]:
    return [
        TourStep(order=1, title="Entry Point", description="Start with main.py", node_ids=["f1", "fn1"]),
        TourStep(order=2, title="Configuration", description="Learn about config parsing", node_ids=["fn2"]),
    ]


@pytest.fixture()
def sample_graph(sample_nodes, sample_edges, sample_layers, sample_tour) -> KnowledgeGraph:
    return KnowledgeGraph(
        version="1.0.0",
        project=ProjectMeta(
            name="TestProject",
            languages=["python"],
            frameworks=["fastapi"],
            description="A test project",
        ),
        nodes=sample_nodes,
        edges=sample_edges,
        layers=sample_layers,
        tour=sample_tour,
    )
