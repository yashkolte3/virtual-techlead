"""Content fingerprinting for incremental analysis.

Computes hashes of file contents to detect changes between analysis runs.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass
class FileFingerprint:
    file_path: str
    content_hash: str
    line_count: int


def compute_fingerprint(file_path: str, content: str) -> FileFingerprint:
    """Compute a SHA-256 fingerprint for a file's content."""
    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return FileFingerprint(
        file_path=file_path,
        content_hash=content_hash,
        line_count=content.count("\n") + 1,
    )


def compute_fingerprints(files: dict[str, str]) -> dict[str, FileFingerprint]:
    """Compute fingerprints for multiple files. Input: {path: content}."""
    return {path: compute_fingerprint(path, content) for path, content in files.items()}


def diff_fingerprints(
    old: dict[str, FileFingerprint],
    new: dict[str, FileFingerprint],
) -> tuple[set[str], set[str], set[str]]:
    """Compare two fingerprint sets, returning (added, removed, changed) file paths."""
    old_paths = set(old.keys())
    new_paths = set(new.keys())

    added = new_paths - old_paths
    removed = old_paths - new_paths
    changed = {
        path for path in old_paths & new_paths
        if old[path].content_hash != new[path].content_hash
    }

    return added, removed, changed
