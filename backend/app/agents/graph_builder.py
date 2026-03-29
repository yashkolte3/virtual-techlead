"""LangGraph pipeline builder — defines the analysis StateGraph.

Pipeline phases:
  scan → analyze → summarize → assemble → architecture → tour → review → save
"""

from __future__ import annotations

import logging
from typing import Any

from app.agents.state import AnalysisState

logger = logging.getLogger(__name__)


def _has_error(state: AnalysisState) -> str:
    """Conditional edge: check if pipeline has encountered an error."""
    return "error" if state.get("error") else "continue"


def build_analysis_graph():
    """Build the LangGraph StateGraph for codebase analysis.

    Returns a compiled graph that can be invoked with AnalysisState.
    Falls back to a simple sequential runner if langgraph is not installed.
    """
    try:
        from langgraph.graph import END, StateGraph

        from app.agents.nodes.analyzer import analyzer_node
        from app.agents.nodes.architect import architect_node
        from app.agents.nodes.assembler import assembler_node
        from app.agents.nodes.reviewer import reviewer_node
        from app.agents.nodes.save import save_node
        from app.agents.nodes.scanner import scanner_node
        from app.agents.nodes.summarizer import summarizer_node
        from app.agents.nodes.tour import tour_node

        graph = StateGraph(AnalysisState)

        # Add nodes
        graph.add_node("scan", scanner_node)
        graph.add_node("analyze", analyzer_node)
        graph.add_node("summarize", summarizer_node)
        graph.add_node("assemble", assembler_node)
        graph.add_node("architecture", architect_node)
        graph.add_node("tour", tour_node)
        graph.add_node("review", reviewer_node)
        graph.add_node("save", save_node)

        # Set entry point
        graph.set_entry_point("scan")

        # Edges with error checking
        graph.add_conditional_edges("scan", _has_error, {"error": END, "continue": "analyze"})
        graph.add_conditional_edges("analyze", _has_error, {"error": END, "continue": "summarize"})
        graph.add_conditional_edges("summarize", _has_error, {"error": END, "continue": "assemble"})
        graph.add_conditional_edges("assemble", _has_error, {"error": END, "continue": "architecture"})
        graph.add_conditional_edges("architecture", _has_error, {"error": END, "continue": "tour"})
        graph.add_conditional_edges("tour", _has_error, {"error": END, "continue": "review"})
        graph.add_conditional_edges("review", _has_error, {"error": END, "continue": "save"})
        graph.add_edge("save", END)

        compiled = graph.compile()
        logger.info("LangGraph analysis pipeline compiled successfully.")
        return compiled

    except ImportError:
        logger.warning("langgraph not installed, using fallback sequential runner")
        return _FallbackRunner()


class _FallbackRunner:
    """Simple sequential runner when LangGraph is not available."""

    async def ainvoke(self, state: AnalysisState) -> AnalysisState:
        from app.agents.nodes.analyzer import analyzer_node
        from app.agents.nodes.architect import architect_node
        from app.agents.nodes.assembler import assembler_node
        from app.agents.nodes.reviewer import reviewer_node
        from app.agents.nodes.save import save_node
        from app.agents.nodes.scanner import scanner_node
        from app.agents.nodes.summarizer import summarizer_node
        from app.agents.nodes.tour import tour_node

        steps = [
            ("scan", scanner_node),
            ("analyze", analyzer_node),
            ("summarize", summarizer_node),
            ("assemble", assembler_node),
            ("architecture", architect_node),
            ("tour", tour_node),
            ("review", reviewer_node),
            ("save", save_node),
        ]

        for name, func in steps:
            if state.get("error"):
                logger.error(f"Pipeline halted at {name}: {state['error']}")
                break

            logger.info(f"Running pipeline step: {name}")
            import asyncio
            if asyncio.iscoroutinefunction(func):
                state = await func(state)
            else:
                state = func(state)

        return state
