"""Projects API router."""

from __future__ import annotations

import io
import uuid
import zipfile

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.config import settings
from app.database import get_db, async_session
from app.models.project import AnalysisRun, Project
from app.models.user import User
from app.schemas.project import (
    AnalysisStatusResponse,
    AnalysisTriggerRequest,
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
)
from app.services import project_service
from app.services.pipeline_runner import run_analysis
from app.storage.backend import get_storage

router = APIRouter()


async def _run_analysis_background(project_id: str, run_id: str) -> None:
    """Background task: runs pipeline with its own DB session."""
    import sys
    print(f"[BG_TASK] Starting analysis for project={project_id} run={run_id}", file=sys.stderr, flush=True)
    try:
        async with async_session() as db:
            try:
                await run_analysis(db, project_id, run_id)
                print(f"[BG_TASK] Analysis completed for project={project_id}", file=sys.stderr, flush=True)
            except Exception as exc:
                import logging, traceback
                traceback.print_exc()
                logging.getLogger(__name__).exception(
                    f"Background analysis failed for project {project_id}"
                )
                project = await db.get(Project, project_id)
                if project:
                    project.status = "failed"
                run = await db.get(AnalysisRun, run_id)
                if run:
                    run.status = "failed"
                    run.error_message = str(exc)[:500]
                await db.commit()
    except Exception as exc:
        import traceback
        print(f"[BG_TASK] FATAL: {exc}", file=sys.stderr, flush=True)
        traceback.print_exc()


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    body: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = await project_service.create_project(db, user.id, body)
    return project


@router.get("", response_model=ProjectListResponse)
async def list_projects(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    projects = await project_service.list_projects(db, user.id)
    return ProjectListResponse(projects=projects, total=len(projects))


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = await project_service.get_project(db, project_id, user.id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    deleted = await project_service.delete_project(db, project_id, user.id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")


@router.post("/{project_id}/upload", response_model=ProjectResponse)
async def upload_project_zip(
    project_id: str,
    file: UploadFile,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = await project_service.get_project(db, project_id, user.id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    # Validate file
    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only .zip files are accepted")

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size is {settings.MAX_UPLOAD_SIZE_MB}MB",
        )

    # Extract zip
    storage = get_storage()
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            # Security: check for path traversal
            for name in zf.namelist():
                if name.startswith("/") or ".." in name:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid zip: contains unsafe paths")

            file_count = 0
            for info in zf.infolist():
                if info.is_dir():
                    continue
                data = zf.read(info.filename)
                await storage.save_file(project_id, f"source/{info.filename}", data)
                file_count += 1

        project.file_count = file_count
        project.status = "analyzing"
        await db.flush()

    except zipfile.BadZipFile:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid zip file")

    # Create analysis run and trigger pipeline
    run = AnalysisRun(id=str(uuid.uuid4()), project_id=project_id)
    db.add(run)
    await db.flush()
    background_tasks.add_task(_run_analysis_background, project_id, run.id)

    return project


@router.post("/{project_id}/reanalyze", response_model=ProjectResponse)
async def reanalyze_project(
    project_id: str,
    body: AnalysisTriggerRequest | None = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = await project_service.get_project(db, project_id, user.id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    project.status = "analyzing"
    await db.flush()

    # Create analysis run and trigger pipeline
    run = AnalysisRun(id=str(uuid.uuid4()), project_id=project_id)
    db.add(run)
    await db.flush()
    background_tasks.add_task(_run_analysis_background, project_id, run.id)

    return project


@router.get("/{project_id}/analysis/status", response_model=AnalysisStatusResponse)
async def analysis_status(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = await project_service.get_project(db, project_id, user.id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    return AnalysisStatusResponse(
        project_id=project.id,
        status=project.status,
    )
