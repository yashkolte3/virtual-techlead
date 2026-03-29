"""Tests for the fuzzy search engine."""

from __future__ import annotations

import pytest

from app.core.search_engine import SearchEngine
from app.schemas.graph import Complexity, GraphNode, NodeType


@pytest.fixture()
def search_nodes() -> list[GraphNode]:
    return [
        GraphNode(id="n1", type=NodeType.FILE, name="main.py", summary="Application entry point", tags=["entry", "main"], complexity=Complexity.SIMPLE),
        GraphNode(id="n2", type=NodeType.FUNCTION, name="parse_config", summary="Parse configuration from YAML files", tags=["config", "parser"], complexity=Complexity.MODERATE),
        GraphNode(id="n3", type=NodeType.CLASS, name="DatabaseConnection", summary="Manages PostgreSQL connections and pooling", tags=["database", "postgres"], complexity=Complexity.COMPLEX),
        GraphNode(id="n4", type=NodeType.FUNCTION, name="validate_input", summary="Validates user input against schema", tags=["validation", "input"], complexity=Complexity.SIMPLE),
        GraphNode(id="n5", type=NodeType.MODULE, name="auth", summary="Authentication and authorization module", tags=["auth", "security"], complexity=Complexity.COMPLEX),
    ]


class TestSearchEngine:
    def test_exact_name_match(self, search_nodes):
        engine = SearchEngine(search_nodes)
        results = engine.search("main.py")
        assert len(results) > 0
        assert results[0].node_id == "n1"

    def test_partial_name_match(self, search_nodes):
        engine = SearchEngine(search_nodes)
        results = engine.search("parse")
        assert len(results) > 0
        assert any(r.node_id == "n2" for r in results)

    def test_tag_search(self, search_nodes):
        engine = SearchEngine(search_nodes)
        results = engine.search("database")
        assert len(results) > 0
        assert any(r.node_id == "n3" for r in results)

    def test_summary_search(self, search_nodes):
        engine = SearchEngine(search_nodes)
        results = engine.search("PostgreSQL")
        assert len(results) > 0
        assert any(r.node_id == "n3" for r in results)

    def test_empty_query_returns_empty(self, search_nodes):
        engine = SearchEngine(search_nodes)
        results = engine.search("")
        assert results == []

    def test_whitespace_query_returns_empty(self, search_nodes):
        engine = SearchEngine(search_nodes)
        results = engine.search("   ")
        assert results == []

    def test_limit_parameter(self, search_nodes):
        engine = SearchEngine(search_nodes)
        results = engine.search("a", limit=2)
        assert len(results) <= 2

    def test_type_filtering(self, search_nodes):
        engine = SearchEngine(search_nodes)
        results = engine.search("a", types=["function"])
        for r in results:
            node = engine.get_node(r.node_id)
            assert node.type == NodeType.FUNCTION

    def test_results_sorted_by_score(self, search_nodes):
        engine = SearchEngine(search_nodes)
        results = engine.search("config")
        if len(results) > 1:
            for i in range(len(results) - 1):
                assert results[i].score >= results[i + 1].score

    def test_get_node(self, search_nodes):
        engine = SearchEngine(search_nodes)
        node = engine.get_node("n3")
        assert node is not None
        assert node.name == "DatabaseConnection"

    def test_get_nonexistent_node(self, search_nodes):
        engine = SearchEngine(search_nodes)
        assert engine.get_node("nonexistent") is None

    def test_update_nodes(self, search_nodes):
        engine = SearchEngine(search_nodes)
        new_nodes = [
            GraphNode(id="x1", type=NodeType.FILE, name="new_file.py", summary="A new file", tags=[], complexity=Complexity.SIMPLE),
        ]
        engine.update_nodes(new_nodes)
        results = engine.search("new_file")
        assert len(results) > 0
        assert results[0].node_id == "x1"
        # Old nodes no longer found
        assert engine.get_node("n1") is None

    def test_threshold_filters_low_scores(self, search_nodes):
        engine = SearchEngine(search_nodes)
        results = engine.search("zzzznonexistentterm", threshold=90.0)
        assert results == []
