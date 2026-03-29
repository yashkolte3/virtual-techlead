"""Onboarding guide generation service."""

from __future__ import annotations

from app.schemas.graph import KnowledgeGraph, OnboardResponse


def generate_onboarding_guide(graph: KnowledgeGraph) -> OnboardResponse:
    """Generate a comprehensive onboarding guide from the knowledge graph."""
    lines: list[str] = []
    project = graph.project

    # Header
    lines.extend([
        f"# Onboarding Guide: {project.name}",
        "",
        project.description,
        "",
    ])

    # Project overview
    lines.extend([
        "## Project Overview",
        "",
        f"- **Languages:** {', '.join(project.languages) or 'Not detected'}",
        f"- **Frameworks:** {', '.join(project.frameworks) or 'None detected'}",
        f"- **Total Files:** {sum(1 for n in graph.nodes if n.type.value == 'file')}",
        f"- **Total Functions:** {sum(1 for n in graph.nodes if n.type.value == 'function')}",
        f"- **Total Classes:** {sum(1 for n in graph.nodes if n.type.value == 'class')}",
        "",
    ])

    # Architecture layers
    if graph.layers:
        lines.extend(["## Architecture Layers", ""])
        for layer in graph.layers:
            file_nodes = [n for n in graph.nodes if n.id in set(layer.node_ids) and n.type.value == "file"]
            lines.append(f"### {layer.name}")
            lines.append(f"\n{layer.description}\n")
            if file_nodes:
                lines.append("**Key files:**")
                for node in file_nodes[:10]:  # Top 10
                    lines.append(f"- `{node.file_path or node.name}` — {node.summary}")
                lines.append("")

    # Guided tour
    if graph.tour:
        lines.extend(["## Guided Tour", "", "Follow these steps to learn the codebase:", ""])
        sorted_steps = sorted(graph.tour, key=lambda s: s.order)
        for step in sorted_steps:
            lines.append(f"### Step {step.order}: {step.title}")
            lines.append(f"\n{step.description}\n")
            if step.node_ids:
                lines.append("**Files to review:**")
                for nid in step.node_ids:
                    node = next((n for n in graph.nodes if n.id == nid), None)
                    if node:
                        lines.append(f"- `{node.file_path or node.name}`")
                lines.append("")
            if step.language_lesson:
                lines.append(f"> **Language Concept:** {step.language_lesson}")
                lines.append("")

    # Complexity hotspots
    complex_nodes = [n for n in graph.nodes if n.complexity.value == "complex"]
    if complex_nodes:
        lines.extend(["## Complexity Hotspots", "", "These areas require careful attention:", ""])
        for node in complex_nodes:
            lines.append(f"- **{node.name}** ({node.type.value}) — {node.summary}")
        lines.append("")

    # File map by layer
    file_nodes = [n for n in graph.nodes if n.type.value == "file"]
    if file_nodes and graph.layers:
        lines.extend(["## File Map", ""])
        assigned = set()
        for layer in graph.layers:
            layer_files = [n for n in file_nodes if n.id in set(layer.node_ids)]
            if layer_files:
                lines.append(f"### {layer.name}")
                for n in layer_files:
                    lines.append(f"- `{n.file_path or n.name}` — {n.summary}")
                    assigned.add(n.id)
                lines.append("")

        unassigned = [n for n in file_nodes if n.id not in assigned]
        if unassigned:
            lines.append("### Unassigned")
            for n in unassigned:
                lines.append(f"- `{n.file_path or n.name}` — {n.summary}")
            lines.append("")

    return OnboardResponse(markdown="\n".join(lines))
