"""Knowledge graph API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.graph import (
    GraphEdge,
    GraphNode,
    KnowledgeGraph,
    Layer,
    SearchResult,
    TourStep,
)
from app.services import graph_service, project_service

router = APIRouter()


async def _get_graph(project_id: str, db: AsyncSession, user: User) -> KnowledgeGraph:
    """Helper to load and validate knowledge graph for a project."""
    project = await project_service.get_project(db, project_id, user.id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    record = await project_service.get_latest_graph(db, project_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No knowledge graph found. Run analysis first.")

    return KnowledgeGraph.model_validate(record.graph_data)


@router.get("/{project_id}/graph", response_model=KnowledgeGraph)
async def get_full_graph(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return await _get_graph(project_id, db, user)


@router.get("/{project_id}/graph/nodes", response_model=list[GraphNode])
async def get_nodes(
    project_id: str,
    node_type: str | None = Query(None, alias="type"),
    layer_id: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    graph = await _get_graph(project_id, db, user)
    return graph_service.filter_nodes(graph, node_type=node_type, layer_id=layer_id)


@router.get("/{project_id}/graph/nodes/{node_id}")
async def get_node(
    project_id: str,
    node_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    graph = await _get_graph(project_id, db, user)
    node = graph_service.get_node_by_id(graph, node_id)
    if not node:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Node not found")
    edges = graph_service.get_connected_edges(graph, node_id)
    layer = graph_service.get_layer_for_node(graph, node_id)
    return {"node": node, "edges": edges, "layer": layer}


@router.get("/{project_id}/graph/edges", response_model=list[GraphEdge])
async def get_edges(
    project_id: str,
    edge_type: str | None = Query(None, alias="type"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    graph = await _get_graph(project_id, db, user)
    return graph_service.filter_edges(graph, edge_type=edge_type)


@router.get("/{project_id}/graph/layers", response_model=list[Layer])
async def get_layers(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    graph = await _get_graph(project_id, db, user)
    return graph.layers


@router.get("/{project_id}/graph/tour", response_model=list[TourStep])
async def get_tour(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    graph = await _get_graph(project_id, db, user)
    return sorted(graph.tour, key=lambda s: s.order)


@router.get("/{project_id}/graph/search", response_model=list[SearchResult])
async def search_nodes(
    project_id: str,
    q: str = Query(..., min_length=1),
    mode: str = Query("fuzzy"),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    graph = await _get_graph(project_id, db, user)
    results = graph_service.search_graph(graph, q, mode=mode, limit=limit)
    # Attach node objects
    node_map = {n.id: n for n in graph.nodes}
    return [
        SearchResult(node_id=r.node_id, score=r.score, node=node_map.get(r.node_id))
        for r in results
    ]
