"""Project and analysis request/response schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ProjectStatus(str, Enum):
    PENDING = "pending"
    ANALYZING = "analyzing"
    READY = "ready"
    FAILED = "failed"


class AnalysisPhase(str, Enum):
    PREFLIGHT = "preflight"
    SCAN = "scan"
    ANALYZE = "analyze"
    ASSEMBLE = "assemble"
    ARCHITECTURE = "architecture"
    TOUR = "tour"
    REVIEW = "review"
    SAVE = "save"
    DONE = "done"


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str
    status: ProjectStatus
    created_at: datetime
    updated_at: datetime
    file_count: int = 0
    node_count: int = 0

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    projects: list[ProjectResponse]
    total: int


class AnalysisStatusResponse(BaseModel):
    project_id: str
    status: ProjectStatus
    current_phase: AnalysisPhase | None = None
    progress_pct: float = 0.0
    files_analyzed: int = 0
    total_files: int = 0
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class AnalysisTriggerRequest(BaseModel):
    full_rebuild: bool = False
    review_mode: bool = False
