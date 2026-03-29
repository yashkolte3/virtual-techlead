"""Tests for graph_service, diff_service, explain_service, and onboard_service."""

from __future__ import annotations

import pytest

from app.schemas.graph import (
    EdgeType,
    KnowledgeGraph,
    NodeType,
)
from app.services import diff_service, explain_service, graph_service, onboard_service


# ---------------------------------------------------------------------------
# graph_service
# ---------------------------------------------------------------------------

class TestGraphService:
    def test_get_node_by_id(self, sample_graph: KnowledgeGraph):
        node = graph_service.get_node_by_id(sample_graph, "c1")
        assert node is not None
        assert node.name == "App"

    def test_get_node_by_id_not_found(self, sample_graph: KnowledgeGraph):
        assert graph_service.get_node_by_id(sample_graph, "nonexistent") is None

    def test_get_connected_edges(self, sample_graph: KnowledgeGraph):
        edges = graph_service.get_connected_edges(sample_graph, "fn1")
        assert len(edges) >= 2  # contains from f1, contains from c1, calls to fn2
        source_or_target = {e.source for e in edges} | {e.target for e in edges}
        assert "fn1" in source_or_target

    def test_get_layer_for_node(self, sample_graph: KnowledgeGraph):
        layer = graph_service.get_layer_for_node(sample_graph, "fn2")
        assert layer is not None
        assert layer.id == "layer-util"

    def test_get_layer_for_node_not_found(self, sample_graph: KnowledgeGraph):
        assert graph_service.get_layer_for_node(sample_graph, "m1") is None

    def test_filter_nodes_by_type(self, sample_graph: KnowledgeGraph):
        functions = graph_service.filter_nodes(sample_graph, node_type="function")
        assert all(n.type == NodeType.FUNCTION for n in functions)
        assert len(functions) == 2

    def test_filter_nodes_by_layer(self, sample_graph: KnowledgeGraph):
        core = graph_service.filter_nodes(sample_graph, layer_id="layer-core")
        core_ids = {n.id for n in core}
        assert "f1" in core_ids
        assert "c1" in core_ids
        assert "fn1" in core_ids
        assert "f2" not in core_ids

    def test_filter_nodes_both(self, sample_graph: KnowledgeGraph):
        result = graph_service.filter_nodes(sample_graph, node_type="function", layer_id="layer-core")
        assert len(result) == 1
        assert result[0].id == "fn1"

    def test_filter_edges(self, sample_graph: KnowledgeGraph):
        contains = graph_service.filter_edges(sample_graph, edge_type="contains")
        assert all(e.type == EdgeType.CONTAINS for e in contains)
        assert len(contains) == 6

    def test_filter_edges_no_filter(self, sample_graph: KnowledgeGraph):
        all_edges = graph_service.filter_edges(sample_graph)
        assert len(all_edges) == len(sample_graph.edges)

    def test_search_graph(self, sample_graph: KnowledgeGraph):
        results = graph_service.search_graph(sample_graph, "App")
        assert len(results) > 0


# ---------------------------------------------------------------------------
# diff_service
# ---------------------------------------------------------------------------

class TestDiffService:
    def test_changed_file_maps_to_nodes(self, sample_graph: KnowledgeGraph):
        result = diff_service.build_diff_context(sample_graph, ["src/main.py"])
        assert any(n.id == "f1" for n in result.changed_nodes)
        # c1 and fn1 are contained by f1, should also be changed
        changed_ids = {n.id for n in result.changed_nodes}
        assert "c1" in changed_ids or "fn1" in changed_ids

    def test_affected_nodes_are_neighbors(self, sample_graph: KnowledgeGraph):
        result = diff_service.build_diff_context(sample_graph, ["src/utils.py"])
        changed_ids = {n.id for n in result.changed_nodes}
        affected_ids = {n.id for n in result.affected_nodes}
        # Changed nodes should NOT be in affected
        assert not (changed_ids & affected_ids)
        # fn1 calls fn2 which is in utils, so fn1 should be affected
        assert "fn1" in affected_ids or len(affected_ids) > 0

    def test_impacted_edges_connect_to_changed(self, sample_graph: KnowledgeGraph):
        result = diff_service.build_diff_context(sample_graph, ["src/main.py"])
        changed_ids = {n.id for n in result.changed_nodes}
        for edge in result.impacted_edges:
            assert edge.source in changed_ids or edge.target in changed_ids

    def test_risk_summary_not_empty(self, sample_graph: KnowledgeGraph):
        result = diff_service.build_diff_context(sample_graph, ["src/main.py"])
        assert result.risk_summary != ""

    def test_unmapped_files_noted_in_risk(self, sample_graph: KnowledgeGraph):
        result = diff_service.build_diff_context(sample_graph, ["nonexistent.py"])
        assert "unmapped" in result.risk_summary.lower() or "new" in result.risk_summary.lower()

    def test_complex_component_flagged(self, sample_graph: KnowledgeGraph):
        # c1 (App class) has complexity=complex and is in main.py
        result = diff_service.build_diff_context(sample_graph, ["src/main.py"])
        assert "complex" in result.risk_summary.lower()

    def test_empty_changed_files(self, sample_graph: KnowledgeGraph):
        result = diff_service.build_diff_context(sample_graph, [])
        assert len(result.changed_nodes) == 0
        assert len(result.affected_nodes) == 0

    def test_affected_layers(self, sample_graph: KnowledgeGraph):
        result = diff_service.build_diff_context(sample_graph, ["src/main.py", "src/utils.py"])
        layer_ids = {l.id for l in result.affected_layers}
        assert "layer-core" in layer_ids or "layer-util" in layer_ids


# ---------------------------------------------------------------------------
# explain_service
# ---------------------------------------------------------------------------

class TestExplainService:
    def test_explain_by_file_path(self, sample_graph: KnowledgeGraph):
        result = explain_service.build_explain_context(sample_graph, "src/main.py")
        assert result.target_node is not None
        assert result.target_node.id == "f1"

    def test_explain_by_name(self, sample_graph: KnowledgeGraph):
        result = explain_service.build_explain_context(sample_graph, "App")
        assert result.target_node is not None
        assert result.target_node.name == "App"

    def test_explain_by_path_colon_function(self, sample_graph: KnowledgeGraph):
        result = explain_service.build_explain_context(sample_graph, "src/main.py:run")
        assert result.target_node is not None
        assert result.target_node.name == "run"

    def test_explain_includes_children(self, sample_graph: KnowledgeGraph):
        result = explain_service.build_explain_context(sample_graph, "src/main.py")
        # f1 contains c1 and fn1
        child_ids = {n.id for n in result.child_nodes}
        assert "c1" in child_ids or "fn1" in child_ids

    def test_explain_includes_connected(self, sample_graph: KnowledgeGraph):
        result = explain_service.build_explain_context(sample_graph, "src/main.py")
        # f1 imports f2, so f2 should be connected
        connected_ids = {n.id for n in result.connected_nodes}
        assert len(connected_ids) >= 1

    def test_explain_nonexistent(self, sample_graph: KnowledgeGraph):
        result = explain_service.build_explain_context(sample_graph, "nonexistent.py")
        assert result.target_node is None

    def test_explain_finds_layer(self, sample_graph: KnowledgeGraph):
        result = explain_service.build_explain_context(sample_graph, "src/main.py")
        assert result.layer is not None
        assert result.layer.id == "layer-core"

    def test_format_explain_prompt_nonempty(self, sample_graph: KnowledgeGraph):
        ctx = explain_service.build_explain_context(sample_graph, "src/main.py")
        prompt = explain_service.format_explain_prompt(ctx)
        assert "main.py" in prompt
        assert len(prompt) > 50

    def test_format_explain_prompt_empty_context(self, sample_graph: KnowledgeGraph):
        ctx = explain_service.build_explain_context(sample_graph, "nonexistent")
        prompt = explain_service.format_explain_prompt(ctx)
        assert prompt == ""


# ---------------------------------------------------------------------------
# onboard_service
# ---------------------------------------------------------------------------

class TestOnboardService:
    def test_generates_markdown(self, sample_graph: KnowledgeGraph):
        result = onboard_service.generate_onboarding_guide(sample_graph)
        assert len(result.markdown) > 100
        assert "TestProject" in result.markdown

    def test_includes_project_overview(self, sample_graph: KnowledgeGraph):
        result = onboard_service.generate_onboarding_guide(sample_graph)
        assert "python" in result.markdown.lower()

    def test_includes_layers(self, sample_graph: KnowledgeGraph):
        result = onboard_service.generate_onboarding_guide(sample_graph)
        assert "Core" in result.markdown
        assert "Utilities" in result.markdown

    def test_includes_tour(self, sample_graph: KnowledgeGraph):
        result = onboard_service.generate_onboarding_guide(sample_graph)
        assert "Entry Point" in result.markdown
        assert "Configuration" in result.markdown

    def test_includes_complexity_hotspots(self, sample_graph: KnowledgeGraph):
        result = onboard_service.generate_onboarding_guide(sample_graph)
        # c1 (App) is complex
        assert "App" in result.markdown
