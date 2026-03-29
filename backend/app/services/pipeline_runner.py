"""Pipeline runner — executes the analysis pipeline and persists results."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph_builder import build_analysis_graph
from app.agents.state import AnalysisState
from app.config import settings
from app.models.project import AnalysisRun, KnowledgeGraphRecord, Project
from app.schemas.project import AnalysisPhase, ProjectStatus
from app.storage.backend import get_storage

logger = logging.getLogger(__name__)


async def run_analysis(db: AsyncSession, project_id: str, run_id: str) -> None:
    """Execute the full analysis pipeline for a project."""
    # Load project and run
    project = await db.get(Project, project_id)
    run = await db.get(AnalysisRun, run_id)
    if not project or not run:
        logger.error(f"Project or run not found: {project_id}/{run_id}")
        return

    storage = get_storage()
    project_path = storage.get_project_path(project_id)
    source_path = str(project_path / "source")

    # Update status
    project.status = ProjectStatus.ANALYZING.value
    run.status = "running"
    run.current_phase = AnalysisPhase.SCAN.value
    await db.commit()

    # Build and run pipeline
    graph = build_analysis_graph()

    initial_state: AnalysisState = {
        "project_id": project_id,
        "project_path": source_path,
        "project_name": project.name,
        "current_phase": "preflight",
        "progress_pct": 0.0,
    }

    try:
        final_state = await graph.ainvoke(initial_state)

        if final_state.get("error"):
            project.status = ProjectStatus.FAILED.value
            run.status = "failed"
            run.error_message = final_state["error"]
            await db.commit()
            return

        # Persist knowledge graph
        validated_graph = final_state.get("validated_graph")
        if validated_graph:
            kg_record = KnowledgeGraphRecord(
                project_id=project_id,
                analysis_run_id=run_id,
                version=validated_graph.get("version", "1.0.0"),
                graph_data=validated_graph,
            )
            db.add(kg_record)

            project.status = ProjectStatus.READY.value
            project.file_count = final_state.get("file_count", 0)
            project.node_count = len(validated_graph.get("nodes", []))
            run.status = "completed"
            run.progress_pct = 100.0
            run.files_analyzed = final_state.get("file_count", 0)
            run.total_files = final_state.get("file_count", 0)
            run.completed_at = datetime.now(timezone.utc)
        else:
            project.status = ProjectStatus.FAILED.value
            run.status = "failed"
            run.error_message = "No validated graph produced"

        await db.commit()
        logger.info(f"Analysis complete for project {project_id}")

    except Exception as e:
        logger.exception(f"Analysis pipeline failed for project {project_id}")
        project.status = ProjectStatus.FAILED.value
        run.status = "failed"
        run.error_message = str(e)[:500]
        await db.commit()
