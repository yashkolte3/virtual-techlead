"""LLM summarizer node — generates summaries for code components.

This node is optional; without LLM keys, the pipeline still produces
a valid graph using tree-sitter data alone.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from app.agents.state import AnalysisState
from app.llm.factory import get_llm_provider
from app.parsers.tree_sitter_analyzer import FileAnalysis

logger = logging.getLogger(__name__)

BATCH_SIZE = 10  # Files per LLM call

SUMMARIZE_PROMPT = """Analyze the following code components and provide concise metadata for each.

## Components

{components}

## Instructions

For each component, return:
- summary: 1-2 sentence description of what it does
- tags: up to 5 relevant tags
- complexity: "simple", "moderate", or "complex"

Respond with ONLY a JSON object mapping component IDs to their metadata:
{{
  "component-id": {{"summary": "...", "tags": ["..."], "complexity": "simple|moderate|complex"}}
}}
"""


async def summarizer_node(state: AnalysisState) -> AnalysisState:
    """Generate LLM summaries for code components."""
    file_analyses: list[FileAnalysis] = state.get("file_analyses", [])

    if not file_analyses:
        return {**state, "node_summaries": {}, "current_phase": "summarize", "progress_pct": 0.35}

    try:
        llm = get_llm_provider()
    except Exception as e:
        logger.info(f"LLM not available, skipping summaries: {e}")
        return {**state, "node_summaries": {}, "current_phase": "summarize", "progress_pct": 0.35}

    # Collect components to summarize
    components: list[dict[str, str]] = []
    for analysis in file_analyses:
        file_id = f"file-{analysis.file_path}".replace("/", "-").replace("\\", "-")
        # Include file overview
        snippet = ""
        content = state.get("file_contents", {}).get(analysis.file_path, "")
        if content:
            snippet = content[:500]

        components.append({
            "id": file_id,
            "type": "file",
            "name": analysis.file_path,
            "snippet": snippet,
        })

        for cls in analysis.classes:
            cls_id = f"class-{analysis.file_path}:{cls.name}".replace("/", "-").replace("\\", "-").replace(" ", "_")
            components.append({
                "id": cls_id,
                "type": "class",
                "name": cls.name,
                "snippet": cls.docstring[:200] if cls.docstring else f"Class with {len(cls.methods)} methods, bases: {', '.join(cls.base_classes)}",
            })

    # Batch and summarize
    all_summaries: dict[str, dict[str, Any]] = {}

    for i in range(0, len(components), BATCH_SIZE):
        batch = components[i:i + BATCH_SIZE]
        components_text = "\n".join(
            f"### {c['id']} ({c['type']}: {c['name']})\n```\n{c['snippet'][:300]}\n```"
            for c in batch
        )

        try:
            response = await asyncio.wait_for(
                llm.generate(
                    SUMMARIZE_PROMPT.format(components=components_text),
                    system_prompt="You are an expert code analyst. Respond only with valid JSON.",
                ),
                timeout=30,
            )
            parsed = json.loads(response)
            if isinstance(parsed, dict):
                all_summaries.update(parsed)
        except Exception as e:
            logger.warning(f"Summarization batch {i // BATCH_SIZE} failed: {e}")

    logger.info(f"Generated {len(all_summaries)} LLM summaries")

    return {
        **state,
        "node_summaries": all_summaries,
        "current_phase": "summarize",
        "progress_pct": 0.35,
    }
