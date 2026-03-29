import { create } from 'zustand';
import type {
  GraphEdge,
  GraphNode,
  KnowledgeGraph,
  Layer,
  SearchResult,
  TourStep,
} from '../types';

interface DashboardStore {
  /* Graph data */
  graph: KnowledgeGraph | null;
  setGraph: (graph: KnowledgeGraph) => void;

  /* Selection */
  selectedNodeId: string | null;
  selectNode: (id: string | null) => void;

  /* Search */
  searchQuery: string;
  searchResults: SearchResult[];
  setSearchQuery: (q: string) => void;
  setSearchResults: (results: SearchResult[]) => void;

  /* Filters */
  activeLayerIds: string[];
  activeNodeTypes: string[];
  setActiveLayerIds: (ids: string[]) => void;
  setActiveNodeTypes: (types: string[]) => void;

  /* Tour */
  tourStep: number;
  setTourStep: (step: number) => void;

  /* Sidebar */
  sidebarTab: 'info' | 'search' | 'layers' | 'tour';
  setSidebarTab: (tab: 'info' | 'search' | 'layers' | 'tour') => void;

  /* Derived helpers */
  getNode: (id: string) => GraphNode | undefined;
  getConnectedEdges: (nodeId: string) => GraphEdge[];
  getLayerForNode: (nodeId: string) => Layer | undefined;
}

export const useDashboardStore = create<DashboardStore>((set, get) => ({
  graph: null,
  setGraph: (graph) => set({ graph }),

  selectedNodeId: null,
  selectNode: (id) => set({ selectedNodeId: id, sidebarTab: id ? 'info' : get().sidebarTab }),

  searchQuery: '',
  searchResults: [],
  setSearchQuery: (q) => set({ searchQuery: q }),
  setSearchResults: (results) => set({ searchResults: results }),

  activeLayerIds: [],
  activeNodeTypes: [],
  setActiveLayerIds: (ids) => set({ activeLayerIds: ids }),
  setActiveNodeTypes: (types) => set({ activeNodeTypes: types }),

  tourStep: 0,
  setTourStep: (step) => set({ tourStep: step }),

  sidebarTab: 'info',
  setSidebarTab: (tab) => set({ sidebarTab: tab }),

  getNode: (id) => get().graph?.nodes.find((n) => n.id === id),
  getConnectedEdges: (nodeId) =>
    get().graph?.edges.filter((e) => e.source === nodeId || e.target === nodeId) ?? [],
  getLayerForNode: (nodeId) =>
    get().graph?.layers.find((l) => l.node_ids.includes(nodeId)),
}));
