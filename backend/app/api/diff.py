"""Diff analysis API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.graph import DiffRequest, DiffResponse, KnowledgeGraph
from app.services import diff_service, project_service

router = APIRouter()


@router.post("/{project_id}/diff", response_model=DiffResponse)
async def analyze_diff(
    project_id: str,
    req: DiffRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = await project_service.get_project(db, project_id, user.id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    record = await project_service.get_latest_graph(db, project_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No knowledge graph found. Run analysis first.")

    graph = KnowledgeGraph.model_validate(record.graph_data)
    return diff_service.build_diff_context(graph, req.changed_files)
