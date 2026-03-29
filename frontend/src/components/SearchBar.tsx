import { useState, useCallback } from 'react';
import { useDashboardStore } from '../stores/dashboardStore';
import { graphApi } from '../api/client';
import { useProjectStore } from '../stores/projectStore';

export function SearchBar() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const searchResults = useDashboardStore((s) => s.searchResults);
  const setSearchResults = useDashboardStore((s) => s.setSearchResults);
  const selectNode = useDashboardStore((s) => s.selectNode);
  const currentProject = useProjectStore((s) => s.currentProject);

  const handleSearch = useCallback(async () => {
    if (!query.trim() || !currentProject) return;
    setLoading(true);
    try {
      const res = await graphApi.search(currentProject.id, query);
      setSearchResults(res.data);
    } catch {
      setSearchResults([]);
    } finally {
      setLoading(false);
    }
  }, [query, currentProject, setSearchResults]);

  return (
    <div className="space-y-3">
      <div className="flex gap-2">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          placeholder="Search nodes..."
          className="flex-1 bg-[hsla(var(--bg-glass)/0.5)] border border-[hsla(var(--border)/0.5)] rounded-lg px-3 py-1.5 text-sm text-[hsl(var(--text-primary))] placeholder-[hsl(var(--text-secondary))] outline-none focus:border-[hsl(var(--accent))] transition-colors"
        />
        <button
          onClick={handleSearch}
          disabled={loading}
          className="px-3 py-1.5 bg-[hsla(var(--accent)/0.15)] text-[hsl(var(--accent))] rounded-lg text-sm hover:bg-[hsla(var(--accent)/0.25)] transition-colors disabled:opacity-50"
        >
          {loading ? '...' : '⏎'}
        </button>
      </div>

      {searchResults.length > 0 && (
        <div className="space-y-1">
          {searchResults.map((result) => (
            <div
              key={result.node_id}
              onClick={() => selectNode(result.node_id)}
              className="flex items-center justify-between p-2 rounded-lg hover:bg-[hsla(var(--bg-glass)/0.5)] cursor-pointer transition-colors"
            >
              <div className="min-w-0">
                <div className="text-sm truncate">{result.node?.name ?? result.node_id}</div>
                {result.node && (
                  <div className="text-[10px] text-[hsl(var(--text-secondary))]">
                    {result.node.type} · {result.node.file_path}
                  </div>
                )}
              </div>
              <span className="text-[10px] text-[hsl(var(--text-secondary))] ml-2 shrink-0">
                {Math.round(result.score)}%
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
