"""Explain component API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.llm.factory import get_llm_provider
from app.models.user import User
from app.schemas.graph import ExplainRequest, ExplainResponse, KnowledgeGraph
from app.services import explain_service, project_service

router = APIRouter()


@router.post("/{project_id}/explain", response_model=ExplainResponse)
async def explain_component(
    project_id: str,
    req: ExplainRequest,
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
    llm = get_llm_provider()
    return await explain_service.explain_component(graph, req.path, llm)
