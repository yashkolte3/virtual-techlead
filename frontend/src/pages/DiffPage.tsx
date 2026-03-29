import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import { diffApi } from '../api/client';
import type { DiffResult } from '../types';

export function DiffPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [files, setFiles] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<DiffResult | null>(null);

  const handleAnalyze = async () => {
    if (!files.trim() || !projectId) return;
    const changedFiles = files.split('\n').map((f) => f.trim()).filter(Boolean);
    setLoading(true);
    try {
      const res = await diffApi.analyze(projectId, changedFiles);
      setResult(res.data);
    } catch (e: any) {
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="h-full overflow-y-auto p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-xl font-bold mb-1">Diff Impact Analysis</h1>
        <p className="text-sm text-[hsl(var(--text-secondary))] mb-6">
          Enter changed file paths (one per line) to analyze the impact on the codebase.
        </p>

        <div className="glass rounded-xl p-6 mb-6">
          <textarea
            value={files}
            onChange={(e) => setFiles(e.target.value)}
            placeholder="src/main.py&#10;src/utils.py"
            rows={5}
            className="w-full bg-[hsla(var(--bg-glass)/0.5)] border border-[hsla(var(--border)/0.5)] rounded-lg px-4 py-3 text-sm font-mono outline-none focus:border-[hsl(var(--accent))] resize-none"
          />
          <button
            onClick={handleAnalyze}
            disabled={loading}
            className="mt-3 px-4 py-2 rounded-lg bg-[hsl(var(--accent))] text-white text-sm font-medium hover:opacity-90 disabled:opacity-50"
          >
            {loading ? 'Analyzing...' : 'Analyze Impact'}
          </button>
        </div>

        {result && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-6"
          >
            {/* Risk summary */}
            <div className="glass rounded-xl p-5">
              <h2 className="text-sm font-semibold mb-2">Risk Assessment</h2>
              <pre className="text-xs text-[hsl(var(--text-secondary))] whitespace-pre-wrap">
                {result.risk_summary}
              </pre>
            </div>

            {/* Changed nodes */}
            <div className="glass rounded-xl p-5">
              <h2 className="text-sm font-semibold mb-2">
                Changed Components ({result.changed_nodes.length})
              </h2>
              <div className="space-y-1">
                {result.changed_nodes.map((n) => (
                  <div key={n.id} className="text-xs p-1.5 rounded bg-[hsla(var(--danger)/0.08)]">
                    <span className="text-[hsl(var(--danger))]">{n.name}</span>
                    <span className="text-[hsl(var(--text-secondary))] ml-2">{n.type} · {n.file_path}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Affected nodes */}
            {result.affected_nodes.length > 0 && (
              <div className="glass rounded-xl p-5">
                <h2 className="text-sm font-semibold mb-2">
                  Affected Components ({result.affected_nodes.length})
                </h2>
                <div className="space-y-1">
                  {result.affected_nodes.map((n) => (
                    <div key={n.id} className="text-xs p-1.5 rounded bg-[hsla(var(--warning)/0.08)]">
                      <span className="text-[hsl(var(--warning))]">{n.name}</span>
                      <span className="text-[hsl(var(--text-secondary))] ml-2">{n.type} · {n.file_path}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Affected layers */}
            {result.affected_layers.length > 0 && (
              <div className="glass rounded-xl p-5">
                <h2 className="text-sm font-semibold mb-2">Affected Layers</h2>
                <div className="flex flex-wrap gap-2">
                  {result.affected_layers.map((l) => (
                    <span key={l.id} className="text-xs px-3 py-1 rounded-full bg-[hsla(var(--accent)/0.15)] text-[hsl(var(--accent))]">
                      {l.name}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </motion.div>
        )}
      </div>
    </div>
  );
}
