"""Scanner node — discovers files and reads contents."""

from __future__ import annotations

import logging
from pathlib import Path

from app.agents.state import AnalysisState

logger = logging.getLogger(__name__)

# Extensions we analyze
SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs",
    ".rb", ".cpp", ".c", ".cs", ".php", ".vue", ".svelte",
}

# Directories to skip
SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", ".venv", "venv", "env",
    ".env", "dist", "build", ".next", ".nuxt", "target", "vendor",
    ".idea", ".vscode", ".pytest_cache", ".mypy_cache", "coverage",
    ".tox", "egg-info",
}

MAX_FILE_SIZE = 1024 * 1024  # 1MB per file


def scanner_node(state: AnalysisState) -> AnalysisState:
    """Scan project directory and read source file contents."""
    project_path = Path(state["project_path"])

    if not project_path.exists():
        return {**state, "error": f"Project path does not exist: {project_path}", "current_phase": "scan"}

    file_paths: list[str] = []
    file_contents: dict[str, str] = {}

    for path in sorted(project_path.rglob("*")):
        if not path.is_file():
            continue

        # Check skip dirs
        rel = path.relative_to(project_path)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue

        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        if path.stat().st_size > MAX_FILE_SIZE:
            logger.info(f"Skipping large file: {rel}")
            continue

        rel_str = str(rel).replace("\\", "/")
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
            file_paths.append(rel_str)
            file_contents[rel_str] = content
        except Exception as e:
            logger.warning(f"Could not read {rel}: {e}")

    logger.info(f"Scanned {len(file_paths)} files in {project_path}")

    return {
        **state,
        "file_paths": file_paths,
        "file_contents": file_contents,
        "file_count": len(file_paths),
        "current_phase": "scan",
        "progress_pct": 0.1,
    }
