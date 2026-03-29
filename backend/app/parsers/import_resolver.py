"""Import resolution — map imports to known project files."""

from __future__ import annotations

import os
from pathlib import PurePosixPath

from app.parsers.tree_sitter_analyzer import ExtractedImport


def resolve_python_import(
    imp: ExtractedImport,
    source_file: str,
    project_files: set[str],
) -> str | None:
    """Try to resolve a Python import to a project file path.

    Returns the matching file path or None if external / unresolvable.
    """
    module = imp.module
    if not module:
        return None

    # Convert dotted module to path segments
    parts = module.split(".")

    # Check as package (dir/__init__.py) and as module (file.py)
    candidates = [
        "/".join(parts) + ".py",
        "/".join(parts) + "/__init__.py",
    ]

    if imp.is_relative:
        # Relative imports resolve from the source file's directory
        source_dir = str(PurePosixPath(source_file).parent)
        candidates = [
            source_dir + "/" + c for c in candidates
        ]

    for candidate in candidates:
        # Normalize path separators
        normalized = candidate.replace("\\", "/").lstrip("/")
        if normalized in project_files:
            return normalized
        # Also try with common prefixes stripped
        for prefix in ("src/", "lib/", "app/"):
            prefixed = prefix + normalized
            if prefixed in project_files:
                return prefixed

    return None


def resolve_js_import(
    imp: ExtractedImport,
    source_file: str,
    project_files: set[str],
) -> str | None:
    """Try to resolve a JS/TS import to a project file path."""
    module = imp.module
    if not module:
        return None

    # Skip node_modules / bare imports
    if not module.startswith(".") and not module.startswith("/"):
        return None

    source_dir = str(PurePosixPath(source_file).parent)
    if module.startswith("."):
        resolved = str(PurePosixPath(source_dir) / module)
    else:
        resolved = module

    # Normalize
    resolved = resolved.replace("\\", "/")
    # Remove leading /
    resolved = resolved.lstrip("/")

    # Try various extensions
    extensions = ["", ".ts", ".tsx", ".js", ".jsx", "/index.ts", "/index.tsx", "/index.js", "/index.jsx"]
    for ext in extensions:
        candidate = resolved + ext
        if candidate in project_files:
            return candidate

    return None


def build_import_edges(
    file_analyses: list,
    project_files: set[str],
) -> list[tuple[str, str]]:
    """Build import edges from file analyses. Returns list of (source_file, target_file) tuples."""
    edges: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for analysis in file_analyses:
        for imp in analysis.imports:
            target: str | None = None
            if analysis.language == "python":
                target = resolve_python_import(imp, analysis.file_path, project_files)
            elif analysis.language in ("javascript", "typescript"):
                target = resolve_js_import(imp, analysis.file_path, project_files)

            if target and target != analysis.file_path:
                edge = (analysis.file_path, target)
                if edge not in seen:
                    seen.add(edge)
                    edges.append(edge)

    return edges
