"""Storage backend abstraction for project files."""

from __future__ import annotations

import shutil
from abc import ABC, abstractmethod
from pathlib import Path

from app.config import settings


class StorageBackend(ABC):
    """Abstract file storage interface."""

    @abstractmethod
    async def save_file(self, project_id: str, relative_path: str, content: bytes) -> None: ...

    @abstractmethod
    async def read_file(self, project_id: str, relative_path: str) -> bytes: ...

    @abstractmethod
    async def delete_project(self, project_id: str) -> None: ...

    @abstractmethod
    async def list_files(self, project_id: str, prefix: str = "") -> list[str]: ...

    @abstractmethod
    async def file_exists(self, project_id: str, relative_path: str) -> bool: ...

    @abstractmethod
    def get_project_path(self, project_id: str) -> Path: ...


class LocalStorageBackend(StorageBackend):
    """Store project files on the local filesystem."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self._base = base_dir or settings.projects_dir

    def get_project_path(self, project_id: str) -> Path:
        # Prevent directory traversal
        safe_id = Path(project_id).name
        return self._base / safe_id

    async def save_file(self, project_id: str, relative_path: str, content: bytes) -> None:
        project_dir = self.get_project_path(project_id)
        file_path = project_dir / relative_path
        # Prevent path traversal
        file_path.resolve().relative_to(project_dir.resolve())
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(content)

    async def read_file(self, project_id: str, relative_path: str) -> bytes:
        project_dir = self.get_project_path(project_id)
        file_path = project_dir / relative_path
        file_path.resolve().relative_to(project_dir.resolve())
        return file_path.read_bytes()

    async def delete_project(self, project_id: str) -> None:
        project_dir = self.get_project_path(project_id)
        if project_dir.exists():
            shutil.rmtree(project_dir)

    async def list_files(self, project_id: str, prefix: str = "") -> list[str]:
        project_dir = self.get_project_path(project_id)
        search_dir = project_dir / prefix if prefix else project_dir
        if not search_dir.exists():
            return []
        base = project_dir
        return [
            str(f.relative_to(base))
            for f in search_dir.rglob("*")
            if f.is_file()
        ]

    async def file_exists(self, project_id: str, relative_path: str) -> bool:
        project_dir = self.get_project_path(project_id)
        file_path = project_dir / relative_path
        try:
            file_path.resolve().relative_to(project_dir.resolve())
        except ValueError:
            return False
        return file_path.is_file()


def get_storage() -> StorageBackend:
    """Factory that returns the configured storage backend."""
    if settings.STORAGE_BACKEND == "s3":
        raise NotImplementedError("S3 storage backend not yet implemented")
    return LocalStorageBackend()
