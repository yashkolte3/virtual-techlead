"""Fuzzy search engine for knowledge graph nodes.

Uses rapidfuzz for fast fuzzy matching across node names, tags, and summaries.
"""

from __future__ import annotations

from dataclasses import dataclass

from rapidfuzz import fuzz, process

from app.schemas.graph import GraphNode


@dataclass
class SearchResult:
    node_id: str
    score: float  # 0 = worst, 100 = perfect


class SearchEngine:
    """Fuzzy search over graph nodes using weighted multi-field matching."""

    def __init__(self, nodes: list[GraphNode]) -> None:
        self._nodes = nodes
        self._name_map: dict[str, GraphNode] = {}
        self._choices: list[str] = []
        self._node_index: list[GraphNode] = []
        self._rebuild_index(nodes)

    def _rebuild_index(self, nodes: list[GraphNode]) -> None:
        self._nodes = nodes
        self._name_map = {n.id: n for n in nodes}
        # Build composite search strings for each node
        self._choices = []
        self._node_index = []
        for node in nodes:
            # Composite string: name + tags + summary (weighted by position)
            parts = [
                node.name,
                " ".join(node.tags),
                node.summary[:100] if node.summary else "",
            ]
            composite = " | ".join(parts)
            self._choices.append(composite)
            self._node_index.append(node)

    def search(
        self,
        query: str,
        *,
        limit: int = 50,
        threshold: float = 40.0,
        types: list[str] | None = None,
    ) -> list[SearchResult]:
        """Search nodes by fuzzy matching. Returns results sorted by score descending."""
        query = query.strip()
        if not query or not self._choices:
            return []

        # Split query into tokens and join with spaces for partial matching
        results = process.extract(
            query,
            self._choices,
            scorer=fuzz.WRatio,
            limit=min(limit * 2, len(self._choices)),  # Get extras for filtering
        )

        search_results: list[SearchResult] = []
        for match_str, score, idx in results:
            if score < threshold:
                continue
            node = self._node_index[idx]
            if types and node.type.value not in types:
                continue
            search_results.append(SearchResult(node_id=node.id, score=score))

        # Deduplicate by node_id (keep highest score)
        seen: dict[str, SearchResult] = {}
        for sr in search_results:
            if sr.node_id not in seen or sr.score > seen[sr.node_id].score:
                seen[sr.node_id] = sr

        final = sorted(seen.values(), key=lambda r: r.score, reverse=True)
        return final[:limit]

    def get_node(self, node_id: str) -> GraphNode | None:
        return self._name_map.get(node_id)

    def update_nodes(self, nodes: list[GraphNode]) -> None:
        self._rebuild_index(nodes)
