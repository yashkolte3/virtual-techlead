import { useDashboardStore } from '../stores/dashboardStore';

const COMPLEXITY_COLORS = {
  simple: 'hsl(var(--success))',
  moderate: 'hsl(var(--warning))',
  complex: 'hsl(var(--danger))',
};

export function NodeInfo() {
  const selectedNodeId = useDashboardStore((s) => s.selectedNodeId);
  const getNode = useDashboardStore((s) => s.getNode);
  const getConnectedEdges = useDashboardStore((s) => s.getConnectedEdges);
  const getLayerForNode = useDashboardStore((s) => s.getLayerForNode);
  const graph = useDashboardStore((s) => s.graph);

  if (!selectedNodeId) {
    return (
      <div className="text-[hsl(var(--text-secondary))] text-sm">
        Click a node to see details.
      </div>
    );
  }

  const node = getNode(selectedNodeId);
  if (!node) return null;

  const edges = getConnectedEdges(selectedNodeId);
  const layer = getLayerForNode(selectedNodeId);
  const nodeMap = new Map(graph?.nodes.map((n) => [n.id, n]) ?? []);

  return (
    <div className="space-y-4">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2">
          <span className="text-xs px-2 py-0.5 rounded bg-[hsla(var(--accent)/0.15)] text-[hsl(var(--accent))]">
            {node.type}
          </span>
          <span
            className="text-xs px-2 py-0.5 rounded"
            style={{ backgroundColor: `${COMPLEXITY_COLORS[node.complexity]}22`, color: COMPLEXITY_COLORS[node.complexity] }}
          >
            {node.complexity}
          </span>
        </div>
        <h3 className="text-base font-semibold mt-1.5">{node.name}</h3>
      </div>

      {/* File path */}
      {node.file_path && (
        <div className="text-xs text-[hsl(var(--text-secondary))]">
          <span className="opacity-60">File:</span>{' '}
          <code className="bg-[hsla(var(--bg-glass)/0.5)] px-1 py-0.5 rounded">{node.file_path}</code>
          {node.line_range && (
            <span className="ml-1 opacity-60">L{node.line_range[0]}-{node.line_range[1]}</span>
          )}
        </div>
      )}

      {/* Summary */}
      <p className="text-sm text-[hsl(var(--text-secondary))]">{node.summary}</p>

      {/* Tags */}
      {node.tags.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {node.tags.map((tag) => (
            <span key={tag} className="text-[10px] px-1.5 py-0.5 rounded bg-[hsla(var(--bg-glass)/0.8)] text-[hsl(var(--text-secondary))]">
              {tag}
            </span>
          ))}
        </div>
      )}

      {/* Layer */}
      {layer && (
        <div className="text-xs">
          <span className="opacity-60">Layer:</span>{' '}
          <span className="text-[hsl(var(--accent))]">{layer.name}</span>
        </div>
      )}

      {/* Connections */}
      {edges.length > 0 && (
        <div>
          <h4 className="text-xs font-medium text-[hsl(var(--text-secondary))] mb-2">
            Connections ({edges.length})
          </h4>
          <div className="space-y-1 max-h-60 overflow-y-auto">
            {edges.map((edge, i) => {
              const isSource = edge.source === selectedNodeId;
              const otherId = isSource ? edge.target : edge.source;
              const other = nodeMap.get(otherId);
              return (
                <div
                  key={i}
                  className="flex items-center gap-1.5 text-xs p-1.5 rounded hover:bg-[hsla(var(--bg-glass)/0.5)] cursor-pointer"
                  onClick={() => useDashboardStore.getState().selectNode(otherId)}
                >
                  <span className="opacity-50">{isSource ? '→' : '←'}</span>
                  <span className="text-[hsl(var(--accent))] opacity-60">{edge.type}</span>
                  <span className="truncate">{other?.name ?? otherId}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
