import { useDashboardStore } from '../stores/dashboardStore';

const NODE_TYPES = ['file', 'function', 'class', 'module', 'concept'];

export function LayerFilter() {
  const graph = useDashboardStore((s) => s.graph);
  const activeLayerIds = useDashboardStore((s) => s.activeLayerIds);
  const setActiveLayerIds = useDashboardStore((s) => s.setActiveLayerIds);
  const activeNodeTypes = useDashboardStore((s) => s.activeNodeTypes);
  const setActiveNodeTypes = useDashboardStore((s) => s.setActiveNodeTypes);

  if (!graph) return null;

  const toggleLayer = (id: string) => {
    setActiveLayerIds(
      activeLayerIds.includes(id)
        ? activeLayerIds.filter((l) => l !== id)
        : [...activeLayerIds, id],
    );
  };

  const toggleNodeType = (type: string) => {
    setActiveNodeTypes(
      activeNodeTypes.includes(type)
        ? activeNodeTypes.filter((t) => t !== type)
        : [...activeNodeTypes, type],
    );
  };

  return (
    <div className="space-y-4">
      {/* Layers */}
      <div>
        <h4 className="text-xs font-medium text-[hsl(var(--text-secondary))] mb-2">
          Layers
        </h4>
        {graph.layers.length === 0 ? (
          <p className="text-xs text-[hsl(var(--text-secondary))] opacity-60">No layers defined</p>
        ) : (
          <div className="space-y-1">
            {graph.layers.map((layer) => (
              <label
                key={layer.id}
                className="flex items-center gap-2 p-1.5 rounded hover:bg-[hsla(var(--bg-glass)/0.5)] cursor-pointer"
              >
                <input
                  type="checkbox"
                  checked={activeLayerIds.includes(layer.id)}
                  onChange={() => toggleLayer(layer.id)}
                  className="accent-[hsl(var(--accent))]"
                />
                <div className="min-w-0">
                  <div className="text-sm">{layer.name}</div>
                  <div className="text-[10px] text-[hsl(var(--text-secondary))]">
                    {layer.node_ids.length} nodes
                  </div>
                </div>
              </label>
            ))}
          </div>
        )}
        {activeLayerIds.length > 0 && (
          <button
            onClick={() => setActiveLayerIds([])}
            className="text-[10px] text-[hsl(var(--accent))] mt-1.5 hover:underline"
          >
            Clear filter
          </button>
        )}
      </div>

      {/* Node types */}
      <div>
        <h4 className="text-xs font-medium text-[hsl(var(--text-secondary))] mb-2">
          Node Types
        </h4>
        <div className="flex flex-wrap gap-1">
          {NODE_TYPES.map((type) => (
            <button
              key={type}
              onClick={() => toggleNodeType(type)}
              className={`text-xs px-2 py-1 rounded-full transition-colors ${
                activeNodeTypes.includes(type)
                  ? 'bg-[hsla(var(--accent)/0.2)] text-[hsl(var(--accent))]'
                  : 'bg-[hsla(var(--bg-glass)/0.5)] text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]'
              }`}
            >
              {type}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
