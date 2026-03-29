"""Tests for the tree-sitter analyzer and related parsers."""

from __future__ import annotations

import pytest

from app.parsers.fingerprint import compute_fingerprint, compute_fingerprints, diff_fingerprints
from app.parsers.import_resolver import resolve_python_import, resolve_js_import, build_import_edges
from app.parsers.tree_sitter_analyzer import (
    ExtractedImport,
    TreeSitterAnalyzer,
    detect_language,
)


# ---------------------------------------------------------------------------
# Language detection
# ---------------------------------------------------------------------------

class TestDetectLanguage:
    def test_python(self):
        assert detect_language("main.py") == "python"

    def test_javascript(self):
        assert detect_language("app.js") == "javascript"
        assert detect_language("component.jsx") == "javascript"

    def test_typescript(self):
        assert detect_language("service.ts") == "typescript"
        assert detect_language("widget.tsx") == "typescript"

    def test_unknown(self):
        assert detect_language("readme.md") is None
        assert detect_language("Makefile") is None


# ---------------------------------------------------------------------------
# Tree-sitter analyzer (Python only — always available)
# ---------------------------------------------------------------------------

class TestTreeSitterAnalyzer:
    @pytest.fixture()
    def analyzer(self):
        return TreeSitterAnalyzer()

    def test_analyze_python_functions(self, analyzer):
        code = '''
def hello(name: str) -> str:
    """Say hello."""
    return f"Hello, {name}!"

def add(a: int, b: int) -> int:
    return a + b
'''
        result = analyzer.analyze_file("test.py", code)
        assert result.language == "python"
        if "python" not in analyzer.supported_languages:
            pytest.skip("tree-sitter-python not installed")
        assert len(result.functions) == 2
        assert result.functions[0].name == "hello"
        assert result.functions[0].docstring == "Say hello."
        assert result.functions[1].name == "add"

    def test_analyze_python_classes(self, analyzer):
        code = '''
class Animal:
    """Base animal class."""
    def speak(self):
        pass

class Dog(Animal):
    def speak(self):
        return "Woof!"

    def fetch(self, item):
        pass
'''
        result = analyzer.analyze_file("animals.py", code)
        if "python" not in analyzer.supported_languages:
            pytest.skip("tree-sitter-python not installed")
        assert len(result.classes) == 2
        assert result.classes[0].name == "Animal"
        assert result.classes[0].docstring == "Base animal class."
        assert len(result.classes[0].methods) == 1
        assert result.classes[1].name == "Dog"
        assert "Animal" in result.classes[1].base_classes
        assert len(result.classes[1].methods) == 2

    def test_analyze_python_imports(self, analyzer):
        code = '''
import os
import sys
from pathlib import Path
from collections import defaultdict, OrderedDict
from . import utils
'''
        result = analyzer.analyze_file("test.py", code)
        if "python" not in analyzer.supported_languages:
            pytest.skip("tree-sitter-python not installed")
        assert len(result.imports) >= 4

    def test_analyze_unknown_language(self, analyzer):
        result = analyzer.analyze_file("readme.md", "# Hello\nSome text")
        assert result.language == "unknown"
        assert result.functions == []
        assert result.classes == []

    def test_analyze_multiple_files(self, analyzer):
        files = {
            "a.py": "def foo(): pass",
            "b.py": "class Bar: pass",
        }
        results = analyzer.analyze_files(files)
        assert len(results) == 2

    def test_empty_file(self, analyzer):
        result = analyzer.analyze_file("empty.py", "")
        assert result.language == "python"
        assert result.line_count == 1

    def test_line_count(self, analyzer):
        code = "line1\nline2\nline3\n"
        result = analyzer.analyze_file("test.py", code)
        assert result.line_count == 4  # 3 lines + trailing newline counting


# ---------------------------------------------------------------------------
# Import resolver
# ---------------------------------------------------------------------------

class TestImportResolver:
    def test_resolve_python_module(self):
        project_files = {"utils.py", "helpers/math.py"}
        imp = ExtractedImport(module="utils")
        assert resolve_python_import(imp, "main.py", project_files) == "utils.py"

    def test_resolve_python_package(self):
        project_files = {"helpers/__init__.py", "helpers/math.py"}
        imp = ExtractedImport(module="helpers")
        assert resolve_python_import(imp, "main.py", project_files) == "helpers/__init__.py"

    def test_resolve_python_dotted(self):
        project_files = {"helpers/math.py"}
        imp = ExtractedImport(module="helpers.math")
        assert resolve_python_import(imp, "main.py", project_files) == "helpers/math.py"

    def test_unresolvable_returns_none(self):
        project_files = {"utils.py"}
        imp = ExtractedImport(module="nonexistent")
        assert resolve_python_import(imp, "main.py", project_files) is None

    def test_resolve_js_relative(self):
        project_files = {"src/utils.ts", "src/helpers/foo.ts"}
        imp = ExtractedImport(module="./utils")
        assert resolve_js_import(imp, "src/main.ts", project_files) == "src/utils.ts"

    def test_resolve_js_bare_returns_none(self):
        project_files = {"node_modules/lodash/index.js"}
        imp = ExtractedImport(module="lodash")
        assert resolve_js_import(imp, "src/main.ts", project_files) is None

    def test_build_import_edges(self):
        from app.parsers.tree_sitter_analyzer import FileAnalysis
        analyses = [
            FileAnalysis(
                file_path="src/main.py",
                language="python",
                imports=[ExtractedImport(module="utils")],
            ),
        ]
        project_files = {"src/main.py", "utils.py"}
        edges = build_import_edges(analyses, project_files)
        assert len(edges) == 1
        assert edges[0] == ("src/main.py", "utils.py")


# ---------------------------------------------------------------------------
# Fingerprinting
# ---------------------------------------------------------------------------

class TestFingerprint:
    def test_compute_fingerprint(self):
        fp = compute_fingerprint("test.py", "hello world")
        assert fp.file_path == "test.py"
        assert len(fp.content_hash) == 64  # SHA-256 hex

    def test_same_content_same_hash(self):
        fp1 = compute_fingerprint("a.py", "content")
        fp2 = compute_fingerprint("b.py", "content")
        assert fp1.content_hash == fp2.content_hash

    def test_different_content_different_hash(self):
        fp1 = compute_fingerprint("a.py", "content1")
        fp2 = compute_fingerprint("a.py", "content2")
        assert fp1.content_hash != fp2.content_hash

    def test_diff_fingerprints(self):
        old = compute_fingerprints({"a.py": "old_a", "b.py": "same", "c.py": "old_c"})
        new = compute_fingerprints({"a.py": "new_a", "b.py": "same", "d.py": "new_d"})
        added, removed, changed = diff_fingerprints(old, new)
        assert added == {"d.py"}
        assert removed == {"c.py"}
        assert changed == {"a.py"}
