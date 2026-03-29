"""Project CRUD service."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, AnalysisRun, KnowledgeGraphRecord
from app.schemas.project import ProjectCreate
from app.storage.backend import get_storage


async def create_project(db: AsyncSession, user_id: str, data: ProjectCreate) -> Project:
    project = Project(
        id=str(uuid.uuid4()),
        name=data.name,
        description=data.description,
        user_id=user_id,
        status="pending",
    )
    db.add(project)
    await db.flush()
    return project


async def list_projects(db: AsyncSession, user_id: str) -> list[Project]:
    result = await db.execute(
        select(Project).where(Project.user_id == user_id).order_by(Project.created_at.desc())
    )
    return list(result.scalars().all())


async def get_project(db: AsyncSession, project_id: str, user_id: str) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def delete_project(db: AsyncSession, project_id: str, user_id: str) -> bool:
    project = await get_project(db, project_id, user_id)
    if project is None:
        return False
    await db.delete(project)
    storage = get_storage()
    await storage.delete_project(project_id)
    return True


async def create_analysis_run(db: AsyncSession, project_id: str, config: dict | None = None) -> AnalysisRun:
    run = AnalysisRun(
        id=str(uuid.uuid4()),
        project_id=project_id,
        status="pending",
        config=config,
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    await db.flush()
    return run


async def get_latest_graph(db: AsyncSession, project_id: str) -> KnowledgeGraphRecord | None:
    result = await db.execute(
        select(KnowledgeGraphRecord)
        .where(KnowledgeGraphRecord.project_id == project_id)
        .order_by(KnowledgeGraphRecord.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def save_knowledge_graph(
    db: AsyncSession,
    project_id: str,
    analysis_run_id: str | None,
    graph_data: dict,
) -> KnowledgeGraphRecord:
    record = KnowledgeGraphRecord(
        id=str(uuid.uuid4()),
        project_id=project_id,
        analysis_run_id=analysis_run_id,
        graph_data=graph_data,
    )
    db.add(record)
    await db.flush()
    return record
