"""Knowledge graph Pydantic schemas — the core data model.

Ported from Understand-Anything's types.ts + schema.ts.
"""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class NodeType(str, Enum):
    FILE = "file"
    FUNCTION = "function"
    CLASS = "class"
    MODULE = "module"
    CONCEPT = "concept"


class EdgeType(str, Enum):
    # Structural
    IMPORTS = "imports"
    EXPORTS = "exports"
    CONTAINS = "contains"
    INHERITS = "inherits"
    IMPLEMENTS = "implements"
    # Behavioral
    CALLS = "calls"
    SUBSCRIBES = "subscribes"
    PUBLISHES = "publishes"
    MIDDLEWARE = "middleware"
    # Data flow
    READS_FROM = "reads_from"
    WRITES_TO = "writes_to"
    TRANSFORMS = "transforms"
    VALIDATES = "validates"
    # Dependencies
    DEPENDS_ON = "depends_on"
    TESTED_BY = "tested_by"
    CONFIGURES = "configures"
    # Semantic
    RELATED = "related"
    SIMILAR_TO = "similar_to"


class EdgeDirection(str, Enum):
    FORWARD = "forward"
    BACKWARD = "backward"
    BIDIRECTIONAL = "bidirectional"


class Complexity(str, Enum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"


# ---------------------------------------------------------------------------
# Graph components
# ---------------------------------------------------------------------------

class GraphNode(BaseModel):
    id: str
    type: NodeType
    name: str
    file_path: str | None = None
    line_range: tuple[int, int] | None = None
    summary: str
    tags: list[str] = Field(default_factory=list)
    complexity: Complexity = Complexity.MODERATE
    language_notes: str | None = None


class GraphEdge(BaseModel):
    source: str
    target: str
    type: EdgeType
    direction: EdgeDirection = EdgeDirection.FORWARD
    description: str | None = None
    weight: float = Field(default=0.5, ge=0.0, le=1.0)


class Layer(BaseModel):
    id: str
    name: str
    description: str
    node_ids: list[str] = Field(default_factory=list)


class TourStep(BaseModel):
    order: int
    title: str
    description: str
    node_ids: list[str] = Field(default_factory=list)
    language_lesson: str | None = None


class ProjectMeta(BaseModel):
    name: str
    languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    description: str = ""
    analyzed_at: str = ""
    git_commit_hash: str = ""


class KnowledgeGraph(BaseModel):
    version: str = "1.0.0"
    project: ProjectMeta
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    layers: list[Layer] = Field(default_factory=list)
    tour: list[TourStep] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Alias maps for LLM output normalization
# ---------------------------------------------------------------------------

NODE_TYPE_ALIASES: dict[str, str] = {
    "func": "function",
    "fn": "function",
    "method": "function",
    "interface": "class",
    "struct": "class",
    "mod": "module",
    "pkg": "module",
    "package": "module",
}

EDGE_TYPE_ALIASES: dict[str, str] = {
    "extends": "inherits",
    "invokes": "calls",
    "invoke": "calls",
    "uses": "depends_on",
    "requires": "depends_on",
    "relates_to": "related",
    "related_to": "related",
    "similar": "similar_to",
    "import": "imports",
    "export": "exports",
    "contain": "contains",
    "publish": "publishes",
    "subscribe": "subscribes",
}

COMPLEXITY_ALIASES: dict[str, str] = {
    "low": "simple",
    "easy": "simple",
    "medium": "moderate",
    "intermediate": "moderate",
    "high": "complex",
    "hard": "complex",
    "difficult": "complex",
}

DIRECTION_ALIASES: dict[str, str] = {
    "to": "forward",
    "outbound": "forward",
    "from": "backward",
    "inbound": "backward",
    "both": "bidirectional",
    "mutual": "bidirectional",
}


# ---------------------------------------------------------------------------
# Diff overlay
# ---------------------------------------------------------------------------

class DiffOverlaySchema(BaseModel):
    version: str = "1.0.0"
    base_branch: str = ""
    generated_at: str = ""
    changed_files: list[str] = Field(default_factory=list)
    changed_node_ids: list[str] = Field(default_factory=list)
    affected_node_ids: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# API request / response models
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    answer: str
    relevant_nodes: list[GraphNode] = Field(default_factory=list)
    relevant_edges: list[GraphEdge] = Field(default_factory=list)


class DiffRequest(BaseModel):
    changed_files: list[str] = Field(default_factory=list)


class DiffResponse(BaseModel):
    changed_nodes: list[GraphNode] = Field(default_factory=list)
    affected_nodes: list[GraphNode] = Field(default_factory=list)
    impacted_edges: list[GraphEdge] = Field(default_factory=list)
    affected_layers: list[Layer] = Field(default_factory=list)
    risk_summary: str = ""


class ExplainRequest(BaseModel):
    path: str = Field(..., min_length=1)


class ExplainResponse(BaseModel):
    target_node: GraphNode | None = None
    child_nodes: list[GraphNode] = Field(default_factory=list)
    connected_nodes: list[GraphNode] = Field(default_factory=list)
    relevant_edges: list[GraphEdge] = Field(default_factory=list)
    layer: Layer | None = None
    explanation: str = ""


class OnboardResponse(BaseModel):
    markdown: str


class SearchResult(BaseModel):
    node_id: str
    score: float
    node: GraphNode | None = None
