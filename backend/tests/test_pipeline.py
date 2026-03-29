"""Tests for the analysis pipeline (nodes + graph builder)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from app.agents.nodes.analyzer import analyzer_node
from app.agents.nodes.assembler import assembler_node
from app.agents.nodes.reviewer import reviewer_node
from app.agents.nodes.save import save_node
from app.agents.nodes.scanner import scanner_node
from app.agents.state import AnalysisState


@pytest.fixture()
def temp_project():
    """Create a temporary project directory with sample files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create some sample Python files
        src_dir = Path(tmpdir) / "src"
        src_dir.mkdir()

        (src_dir / "main.py").write_text(
            'import utils\n\ndef main():\n    """Entry point."""\n    utils.helper()\n\nif __name__ == "__main__":\n    main()\n',
            encoding="utf-8",
        )
        (src_dir / "utils.py").write_text(
            'def helper():\n    """A helper function."""\n    return 42\n\ndef format_output(data: str) -> str:\n    return data.strip()\n',
            encoding="utf-8",
        )
        (src_dir / "models.py").write_text(
            'class User:\n    """User model."""\n    def __init__(self, name: str):\n        self.name = name\n\n    def greet(self) -> str:\n        return f"Hello, {self.name}"\n\nclass Admin(User):\n    def greet(self) -> str:\n        return f"Admin: {self.name}"\n',
            encoding="utf-8",
        )

        # Non-code file (should be skipped)
        (Path(tmpdir) / "README.md").write_text("# Test Project", encoding="utf-8")

        yield tmpdir


class TestScannerNode:
    def test_scans_files(self, temp_project):
        state: AnalysisState = {
            "project_id": "test-123",
            "project_path": temp_project,
            "project_name": "TestProject",
        }
        result = scanner_node(state)
        assert result["file_count"] == 3
        assert "src/main.py" in result["file_paths"]
        assert "src/utils.py" in result["file_paths"]
        assert "src/models.py" in result["file_paths"]
        assert "README.md" not in result["file_paths"]  # .md not in SUPPORTED_EXTENSIONS

    def test_reads_file_contents(self, temp_project):
        state: AnalysisState = {"project_id": "t", "project_path": temp_project, "project_name": "T"}
        result = scanner_node(state)
        assert "def main():" in result["file_contents"]["src/main.py"]

    def test_nonexistent_path_errors(self):
        state: AnalysisState = {"project_id": "t", "project_path": "/nonexistent/path", "project_name": "T"}
        result = scanner_node(state)
        assert result.get("error") is not None


class TestAnalyzerNode:
    def test_basic_analysis(self, temp_project):
        scan_state = scanner_node({
            "project_id": "test", "project_path": temp_project, "project_name": "Test",
        })
        result = analyzer_node(scan_state)
        assert len(result["file_analyses"]) == 3
        # Import edges may or may not be found depending on tree-sitter availability
        assert "import_edges" in result

    def test_empty_contents(self):
        state: AnalysisState = {"file_contents": {}, "project_id": "t", "project_path": "/tmp", "project_name": "T"}
        result = analyzer_node(state)
        assert result.get("error") == "No files to analyze"


class TestAssemblerNode:
    def test_assembles_graph(self, temp_project):
        scan_state = scanner_node({
            "project_id": "test", "project_path": temp_project, "project_name": "TestProject",
        })
        analyzed = analyzer_node(scan_state)
        result = assembler_node(analyzed)

        raw_graph = result["raw_graph"]
        assert raw_graph["project"]["name"] == "TestProject"
        assert len(raw_graph["nodes"]) > 0

        # Should have file nodes
        file_nodes = [n for n in raw_graph["nodes"] if n["type"] == "file"]
        assert len(file_nodes) == 3

        # Edges exist only if tree-sitter extracted functions/classes
        # Without tree-sitter, we still get file-level nodes but no structural edges


class TestReviewerNode:
    def test_validates_assembled_graph(self, temp_project):
        scan_state = scanner_node({
            "project_id": "test", "project_path": temp_project, "project_name": "TestProject",
        })
        analyzed = analyzer_node(scan_state)
        assembled = assembler_node(analyzed)
        result = reviewer_node(assembled)

        assert result.get("error") is None
        assert result["validated_graph"] is not None
        assert len(result["validated_graph"]["nodes"]) > 0

    def test_empty_graph_fails(self):
        state: AnalysisState = {
            "raw_graph": {"project": {"name": "Test"}, "nodes": [], "edges": []},
            "layers": [],
            "tour_steps": [],
            "project_id": "t",
            "project_path": "/tmp",
            "project_name": "T",
        }
        result = reviewer_node(state)
        assert result.get("error") is not None  # "No valid nodes"


class TestSaveNode:
    def test_marks_complete(self):
        state: AnalysisState = {
            "validated_graph": {"nodes": [{"id": "n1"}], "edges": []},
            "project_id": "t",
            "project_path": "/tmp",
            "project_name": "T",
        }
        result = save_node(state)
        assert result["current_phase"] == "save"
        assert result["progress_pct"] == 1.0
        assert result.get("error") is None

    def test_no_graph_errors(self):
        state: AnalysisState = {"project_id": "t", "project_path": "/tmp", "project_name": "T"}
        result = save_node(state)
        assert result.get("error") is not None


class TestEndToEndPipeline:
    def test_scan_analyze_assemble_review(self, temp_project):
        """Integration test: run sync pipeline nodes end-to-end."""
        state: AnalysisState = {
            "project_id": "e2e-test",
            "project_path": temp_project,
            "project_name": "E2EProject",
        }

        state = scanner_node(state)
        assert state.get("error") is None
        assert state["file_count"] == 3

        state = analyzer_node(state)
        assert state.get("error") is None

        # Skip summarizer (needs LLM)
        state["node_summaries"] = {}

        state = assembler_node(state)
        assert state.get("error") is None
        assert len(state["raw_graph"]["nodes"]) > 0

        # Skip architect and tour (need LLM)
        state["layers"] = []
        state["tour_steps"] = []

        state = reviewer_node(state)
        assert state.get("error") is None

        state = save_node(state)
        assert state["progress_pct"] == 1.0
        assert state.get("error") is None

        # Verify final graph
        graph = state["validated_graph"]
        assert graph["project"]["name"] == "E2EProject"
        assert len(graph["nodes"]) >= 3  # At least the 3 files
