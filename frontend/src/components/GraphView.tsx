import { useCallback, useEffect, useMemo } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  type Node,
  type Edge,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import dagre from 'dagre';
import { useDashboardStore } from '../stores/dashboardStore';
import type { GraphNode, GraphEdge } from '../types';

const NODE_WIDTH = 180;
const NODE_HEIGHT = 50;

const NODE_COLORS: Record<string, string> = {
  file: 'hsl(217 91% 60%)',
  function: 'hsl(142 71% 45%)',
  class: 'hsl(280 80% 65%)',
  module: 'hsl(38 92% 50%)',
  concept: 'hsl(0 84% 60%)',
};

function layoutGraph(graphNodes: GraphNode[], graphEdges: GraphEdge[]) {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: 'TB', ranksep: 80, nodesep: 40 });

  graphNodes.forEach((n) => {
    g.setNode(n.id, { width: NODE_WIDTH, height: NODE_HEIGHT });
  });
  graphEdges.forEach((e) => {
    if (g.hasNode(e.source) && g.hasNode(e.target)) {
      g.setEdge(e.source, e.target);
    }
  });

  dagre.layout(g);

  const nodes: Node[] = graphNodes.map((n) => {
    const pos = g.node(n.id);
    return {
      id: n.id,
      position: { x: (pos?.x ?? 0) - NODE_WIDTH / 2, y: (pos?.y ?? 0) - NODE_HEIGHT / 2 },
      data: { label: n.name, node: n },
      style: {
        background: `${NODE_COLORS[n.type] || '#888'}22`,
        border: `2px solid ${NODE_COLORS[n.type] || '#888'}`,
        borderRadius: 8,
        padding: '8px 12px',
        fontSize: 12,
        color: 'hsl(var(--text-primary))',
        width: NODE_WIDTH,
      },
    };
  });

  const edges: Edge[] = graphEdges
    .filter((e) => g.hasNode(e.source) && g.hasNode(e.target))
    .map((e, i) => ({
      id: `e-${i}`,
      source: e.source,
      target: e.target,
      label: e.type,
      style: { stroke: 'hsl(var(--text-secondary))', opacity: 0.5 },
      labelStyle: { fill: 'hsl(var(--text-secondary))', fontSize: 10 },
    }));

  return { nodes, edges };
}

export function GraphView() {
  const graph = useDashboardStore((s) => s.graph);
  const selectNode = useDashboardStore((s) => s.selectNode);
  const activeLayerIds = useDashboardStore((s) => s.activeLayerIds);
  const activeNodeTypes = useDashboardStore((s) => s.activeNodeTypes);

  const filtered = useMemo(() => {
    if (!graph) return { nodes: [], edges: [] };

    let nodes = graph.nodes;
    if (activeLayerIds.length > 0) {
      const layerNodeIds = new Set(
        graph.layers.filter((l) => activeLayerIds.includes(l.id)).flatMap((l) => l.node_ids),
      );
      nodes = nodes.filter((n) => layerNodeIds.has(n.id));
    }
    if (activeNodeTypes.length > 0) {
      nodes = nodes.filter((n) => activeNodeTypes.includes(n.type));
    }

    const nodeIds = new Set(nodes.map((n) => n.id));
    const edges = graph.edges.filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target));

    return layoutGraph(nodes, edges);
  }, [graph, activeLayerIds, activeNodeTypes]);

  const [flowNodes, setFlowNodes, onNodesChange] = useNodesState(filtered.nodes);
  const [flowEdges, setFlowEdges, onEdgesChange] = useEdgesState(filtered.edges);

  useEffect(() => {
    setFlowNodes(filtered.nodes);
    setFlowEdges(filtered.edges);
  }, [filtered, setFlowNodes, setFlowEdges]);

  const onNodeClick = useCallback(
    (_: any, node: Node) => selectNode(node.id),
    [selectNode],
  );

  const onPaneClick = useCallback(() => selectNode(null), [selectNode]);

  if (!graph) {
    return (
      <div className="flex items-center justify-center h-full text-[hsl(var(--text-secondary))]">
        No graph data. Upload a project and run analysis.
      </div>
    );
  }

  return (
    <ReactFlow
      nodes={flowNodes}
      edges={flowEdges}
      onNodesChange={onNodesChange}
      onEdgesChange={onEdgesChange}
      onNodeClick={onNodeClick}
      onPaneClick={onPaneClick}
      fitView
      proOptions={{ hideAttribution: true }}
    >
      <Background color="hsla(var(--text-secondary) / 0.1)" gap={24} />
      <Controls />
      <MiniMap
        nodeColor={(n) => NODE_COLORS[(n.data as any)?.node?.type] || '#888'}
        style={{ background: 'hsla(var(--bg-glass) / 0.8)' }}
      />
    </ReactFlow>
  );
}
