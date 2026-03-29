import { useDashboardStore } from '../stores/dashboardStore';
import { motion } from 'framer-motion';

export function TourView() {
  const graph = useDashboardStore((s) => s.graph);
  const tourStep = useDashboardStore((s) => s.tourStep);
  const setTourStep = useDashboardStore((s) => s.setTourStep);
  const selectNode = useDashboardStore((s) => s.selectNode);

  if (!graph || graph.tour.length === 0) {
    return (
      <div className="text-sm text-[hsl(var(--text-secondary))]">
        No tour available for this project.
      </div>
    );
  }

  const sorted = [...graph.tour].sort((a, b) => a.order - b.order);
  const current = sorted[tourStep];

  return (
    <div className="space-y-4">
      {/* Progress */}
      <div className="flex items-center gap-2">
        <div className="flex-1 h-1 bg-[hsla(var(--border)/0.5)] rounded-full overflow-hidden">
          <motion.div
            className="h-full bg-[hsl(var(--accent))]"
            animate={{ width: `${((tourStep + 1) / sorted.length) * 100}%` }}
            transition={{ duration: 0.3 }}
          />
        </div>
        <span className="text-[10px] text-[hsl(var(--text-secondary))]">
          {tourStep + 1}/{sorted.length}
        </span>
      </div>

      {/* Current step */}
      {current && (
        <div>
          <h3 className="text-sm font-semibold">{current.title}</h3>
          <p className="text-xs text-[hsl(var(--text-secondary))] mt-1">{current.description}</p>

          {current.language_lesson && (
            <div className="mt-2 p-2 rounded bg-[hsla(var(--accent)/0.08)] border border-[hsla(var(--accent)/0.2)] text-xs text-[hsl(var(--accent))]">
              💡 {current.language_lesson}
            </div>
          )}

          {current.node_ids.length > 0 && (
            <div className="mt-2 space-y-1">
              {current.node_ids.map((nid) => {
                const node = graph.nodes.find((n) => n.id === nid);
                return node ? (
                  <div
                    key={nid}
                    onClick={() => selectNode(nid)}
                    className="text-xs p-1.5 rounded hover:bg-[hsla(var(--bg-glass)/0.5)] cursor-pointer"
                  >
                    <span className="text-[hsl(var(--accent))]">{node.name}</span>
                    <span className="text-[hsl(var(--text-secondary))] ml-1">({node.type})</span>
                  </div>
                ) : null;
              })}
            </div>
          )}
        </div>
      )}

      {/* Navigation */}
      <div className="flex gap-2">
        <button
          onClick={() => setTourStep(Math.max(0, tourStep - 1))}
          disabled={tourStep === 0}
          className="flex-1 py-1.5 rounded text-xs bg-[hsla(var(--bg-glass)/0.5)] text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))] disabled:opacity-30 transition-colors"
        >
          ← Back
        </button>
        <button
          onClick={() => setTourStep(Math.min(sorted.length - 1, tourStep + 1))}
          disabled={tourStep >= sorted.length - 1}
          className="flex-1 py-1.5 rounded text-xs bg-[hsla(var(--accent)/0.15)] text-[hsl(var(--accent))] hover:bg-[hsla(var(--accent)/0.25)] disabled:opacity-30 transition-colors"
        >
          Next →
        </button>
      </div>
    </div>
  );
}
