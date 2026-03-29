"""Tests for the graph validation pipeline (4-tier)."""

from __future__ import annotations

import copy

import pytest

from app.core.graph_validation import (
    auto_fix_graph,
    normalize_graph,
    sanitize_graph,
    validate_graph,
)


def _base_graph_data() -> dict:
    """Minimal valid graph data."""
    return {
        "version": "1.0.0",
        "project": {
            "name": "TestProject",
            "languages": ["python"],
            "frameworks": [],
            "description": "A test project",
        },
        "nodes": [
            {"id": "n1", "type": "file", "name": "main.py", "summary": "Entry", "tags": ["entry"], "complexity": "simple"},
            {"id": "n2", "type": "function", "name": "run", "summary": "Run fn", "tags": [], "complexity": "moderate"},
        ],
        "edges": [
            {"source": "n1", "target": "n2", "type": "contains", "direction": "forward", "weight": 1.0},
        ],
        "layers": [
            {"id": "l1", "name": "Core", "description": "Core layer", "node_ids": ["n1", "n2"]},
        ],
        "tour": [
            {"order": 1, "title": "Step 1", "description": "First step", "node_ids": ["n1"]},
        ],
    }


# ---------------------------------------------------------------------------
# Tier 1: Sanitize
# ---------------------------------------------------------------------------

class TestSanitize:
    def test_null_collections_become_empty(self):
        data = {"project": {"name": "P"}, "nodes": None, "edges": None}
        result = sanitize_graph(data)
        assert result["nodes"] == []
        assert result["edges"] == []

    def test_lowercase_node_type(self):
        data = {"nodes": [{"id": "x", "type": "FILE", "complexity": "Simple"}]}
        result = sanitize_graph(data)
        assert result["nodes"][0]["type"] == "file"
        assert result["nodes"][0]["complexity"] == "simple"

    def test_lowercase_edge_direction(self):
        data = {"edges": [{"source": "a", "target": "b", "type": "CALLS", "direction": "Forward"}]}
        result = sanitize_graph(data)
        assert result["edges"][0]["type"] == "calls"
        assert result["edges"][0]["direction"] == "forward"

    def test_removes_null_optional_fields(self):
        data = {"nodes": [{"id": "x", "type": "file", "filePath": None, "lineRange": None}]}
        result = sanitize_graph(data)
        assert "filePath" not in result["nodes"][0]
        assert "lineRange" not in result["nodes"][0]

    def test_removes_null_edge_description(self):
        data = {"edges": [{"source": "a", "target": "b", "description": None}]}
        result = sanitize_graph(data)
        assert "description" not in result["edges"][0]


# ---------------------------------------------------------------------------
# Tier 2: Normalize
# ---------------------------------------------------------------------------

class TestNormalize:
    def test_node_type_aliases(self):
        data = {"nodes": [{"id": "n", "type": "func"}, {"id": "n2", "type": "struct"}]}
        result = normalize_graph(data)
        assert result["nodes"][0]["type"] == "function"
        assert result["nodes"][1]["type"] == "class"

    def test_edge_type_aliases(self):
        data = {"edges": [{"source": "a", "target": "b", "type": "invokes"}]}
        result = normalize_graph(data)
        assert result["edges"][0]["type"] == "calls"

    def test_no_alias_leaves_unchanged(self):
        data = {"nodes": [{"id": "n", "type": "file"}]}
        result = normalize_graph(data)
        assert result["nodes"][0]["type"] == "file"


# ---------------------------------------------------------------------------
# Tier 3: Auto-fix
# ---------------------------------------------------------------------------

class TestAutoFix:
    def test_missing_type_defaults_to_file(self):
        data = {"nodes": [{"id": "n", "name": "test"}]}
        result, issues = auto_fix_graph(data)
        assert result["nodes"][0]["type"] == "file"
        assert any("missing" in i.message and "type" in i.message for i in issues)

    def test_missing_complexity_defaults_to_moderate(self):
        data = {"nodes": [{"id": "n", "name": "t", "type": "file"}]}
        result, issues = auto_fix_graph(data)
        assert result["nodes"][0]["complexity"] == "moderate"

    def test_complexity_alias_resolved(self):
        data = {"nodes": [{"id": "n", "name": "t", "type": "file", "complexity": "high"}]}
        result, issues = auto_fix_graph(data)
        assert result["nodes"][0]["complexity"] == "complex"

    def test_missing_tags_defaults_to_empty(self):
        data = {"nodes": [{"id": "n", "name": "t", "type": "file", "complexity": "simple"}]}
        result, issues = auto_fix_graph(data)
        assert result["nodes"][0]["tags"] == []

    def test_missing_summary_defaults_to_name(self):
        data = {"nodes": [{"id": "n", "name": "hello", "type": "file", "complexity": "simple", "tags": []}]}
        result, issues = auto_fix_graph(data)
        assert result["nodes"][0]["summary"] == "hello"

    def test_edge_missing_type_defaults_to_depends_on(self):
        data = {"edges": [{"source": "a", "target": "b"}]}
        result, issues = auto_fix_graph(data)
        assert result["edges"][0]["type"] == "depends_on"

    def test_edge_missing_direction_defaults_to_forward(self):
        data = {"edges": [{"source": "a", "target": "b", "type": "calls"}]}
        result, issues = auto_fix_graph(data)
        assert result["edges"][0]["direction"] == "forward"

    def test_direction_alias_resolved(self):
        data = {"edges": [{"source": "a", "target": "b", "type": "calls", "direction": "both"}]}
        result, issues = auto_fix_graph(data)
        assert result["edges"][0]["direction"] == "bidirectional"

    def test_string_weight_coerced(self):
        data = {"edges": [{"source": "a", "target": "b", "type": "calls", "direction": "forward", "weight": "0.8"}]}
        result, issues = auto_fix_graph(data)
        assert result["edges"][0]["weight"] == 0.8

    def test_invalid_weight_string_defaults(self):
        data = {"edges": [{"source": "a", "target": "b", "type": "calls", "direction": "forward", "weight": "abc"}]}
        result, issues = auto_fix_graph(data)
        assert result["edges"][0]["weight"] == 0.5

    def test_weight_clamped_to_range(self):
        data = {"edges": [{"source": "a", "target": "b", "type": "calls", "direction": "forward", "weight": 1.5}]}
        result, issues = auto_fix_graph(data)
        assert result["edges"][0]["weight"] == 1.0


# ---------------------------------------------------------------------------
# Tier 4: Full validation pipeline
# ---------------------------------------------------------------------------

class TestValidateGraph:
    def test_valid_graph_succeeds(self):
        data = _base_graph_data()
        result = validate_graph(data)
        assert result.success is True
        assert result.data is not None
        assert len(result.data.nodes) == 2
        assert len(result.data.edges) == 1
        assert len(result.data.layers) == 1
        assert len(result.data.tour) == 1

    def test_non_dict_input_fails(self):
        result = validate_graph("not a dict")
        assert result.success is False
        assert result.fatal is not None

    def test_missing_project_metadata_fails(self):
        data = _base_graph_data()
        del data["project"]
        result = validate_graph(data)
        assert result.success is False
        assert "project" in result.fatal.lower() or "metadata" in result.fatal.lower()

    def test_empty_project_name_fails(self):
        data = _base_graph_data()
        data["project"]["name"] = ""
        result = validate_graph(data)
        assert result.success is False

    def test_dropped_invalid_nodes(self):
        data = _base_graph_data()
        data["nodes"].append({"id": "", "type": "file", "name": "", "summary": "No id/name"})
        result = validate_graph(data)
        assert result.success is True
        assert len(result.data.nodes) == 2  # Invalid node dropped
        assert any(i.level == "dropped" for i in result.issues)

    def test_dropped_edges_with_missing_refs(self):
        data = _base_graph_data()
        data["edges"].append({"source": "n1", "target": "nonexistent", "type": "calls"})
        result = validate_graph(data)
        assert result.success is True
        assert len(result.data.edges) == 1
        assert any("nonexistent" in i.message for i in result.issues)

    def test_alias_normalization_in_pipeline(self):
        data = _base_graph_data()
        data["nodes"][1]["type"] = "func"  # alias for "function"
        result = validate_graph(data)
        assert result.success is True
        fn_node = next(n for n in result.data.nodes if n.id == "n2")
        assert fn_node.type.value == "function"

    def test_camel_case_fields_handled(self):
        data = _base_graph_data()
        data["nodes"][0]["filePath"] = "src/main.py"
        data["nodes"][0]["lineRange"] = [1, 50]
        result = validate_graph(data)
        assert result.success is True
        node = next(n for n in result.data.nodes if n.id == "n1")
        assert node.file_path == "src/main.py"
        assert node.line_range == (1, 50)

    def test_layers_drop_dangling_refs(self):
        data = _base_graph_data()
        data["layers"][0]["node_ids"].append("nonexistent")
        result = validate_graph(data)
        assert result.success is True
        assert "nonexistent" not in result.data.layers[0].node_ids

    def test_tour_drop_dangling_refs(self):
        data = _base_graph_data()
        data["tour"][0]["node_ids"].append("nonexistent")
        result = validate_graph(data)
        assert result.success is True
        assert "nonexistent" not in result.data.tour[0].node_ids

    def test_no_valid_nodes_fails(self):
        data = _base_graph_data()
        data["nodes"] = [{"id": "", "type": "invalid_type", "name": ""}]
        result = validate_graph(data)
        assert result.success is False
        assert "no valid nodes" in result.fatal.lower()

    def test_auto_fix_missing_fields_in_pipeline(self):
        data = _base_graph_data()
        # Remove optional fields to trigger auto-fix
        del data["nodes"][0]["tags"]
        del data["nodes"][0]["complexity"]
        result = validate_graph(data)
        assert result.success is True
        node = next(n for n in result.data.nodes if n.id == "n1")
        assert node.tags == []
        assert node.complexity.value == "moderate"
        assert any(i.level == "auto-corrected" for i in result.issues)
