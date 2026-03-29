/* Knowledge graph types — mirrors backend Pydantic schemas */

export type NodeType = 'file' | 'function' | 'class' | 'module' | 'concept';

export type EdgeType =
  | 'imports' | 'exports' | 'contains' | 'inherits' | 'implements'
  | 'calls' | 'subscribes' | 'publishes' | 'middleware'
  | 'reads_from' | 'writes_to' | 'transforms' | 'validates'
  | 'depends_on' | 'tested_by' | 'configures'
  | 'related' | 'similar_to';

export type EdgeDirection = 'forward' | 'backward' | 'bidirectional';
export type Complexity = 'simple' | 'moderate' | 'complex';

export interface GraphNode {
  id: string;
  type: NodeType;
  name: string;
  file_path?: string;
  line_range?: [number, number];
  summary: string;
  tags: string[];
  complexity: Complexity;
  language_notes?: string;
}

export interface GraphEdge {
  source: string;
  target: string;
  type: EdgeType;
  direction: EdgeDirection;
  description?: string;
  weight: number;
}

export interface Layer {
  id: string;
  name: string;
  description: string;
  node_ids: string[];
}

export interface TourStep {
  order: number;
  title: string;
  description: string;
  node_ids: string[];
  language_lesson?: string;
}

export interface ProjectMeta {
  name: string;
  languages: string[];
  frameworks: string[];
  description: string;
  analyzed_at?: string;
  git_commit_hash?: string;
}

export interface KnowledgeGraph {
  version: string;
  project: ProjectMeta;
  nodes: GraphNode[];
  edges: GraphEdge[];
  layers: Layer[];
  tour: TourStep[];
}

/* API types */

export interface Project {
  id: string;
  name: string;
  description: string;
  status: 'pending' | 'analyzing' | 'ready' | 'failed';
  file_count: number;
  node_count: number;
  created_at: string;
  updated_at: string;
}

export interface AnalysisStatus {
  project_id: string;
  status: string;
  current_phase: string;
  progress_pct: number;
  files_analyzed: number;
  total_files: number;
  error_message?: string;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  relevant_nodes?: GraphNode[];
  relevant_edges?: GraphEdge[];
}

export interface DiffResult {
  changed_nodes: GraphNode[];
  affected_nodes: GraphNode[];
  impacted_edges: GraphEdge[];
  affected_layers: Layer[];
  risk_summary: string;
}

export interface ExplainResult {
  target_node?: GraphNode;
  child_nodes: GraphNode[];
  connected_nodes: GraphNode[];
  relevant_edges: GraphEdge[];
  layer?: Layer;
  explanation: string;
}

export interface SearchResult {
  node_id: string;
  score: number;
  node?: GraphNode;
}
