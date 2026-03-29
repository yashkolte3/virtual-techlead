import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import { onboardApi } from '../api/client';

export function OnboardPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const [markdown, setMarkdown] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = async () => {
    if (!projectId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await onboardApi.generate(projectId);
      setMarkdown(res.data.markdown);
    } catch (e: any) {
      setError(e.response?.data?.detail || 'Failed to generate onboarding guide');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="h-full overflow-y-auto p-8">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-xl font-bold">Onboarding Guide</h1>
            <p className="text-sm text-[hsl(var(--text-secondary))] mt-1">
              Auto-generated walkthrough for new developers
            </p>
          </div>
          <button
            onClick={handleGenerate}
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-[hsl(var(--accent))] text-white text-sm font-medium hover:opacity-90 disabled:opacity-50"
          >
            {loading ? 'Generating...' : markdown ? 'Regenerate' : 'Generate Guide'}
          </button>
        </div>

        {error && (
          <div className="glass rounded-xl p-4 mb-6 border border-[hsla(var(--danger)/0.3)]">
            <p className="text-sm text-[hsl(var(--danger))]">{error}</p>
          </div>
        )}

        {markdown ? (
          <div className="glass rounded-xl p-8">
            <div className="prose prose-sm prose-invert max-w-none">
              <ReactMarkdown>{markdown}</ReactMarkdown>
            </div>
          </div>
        ) : !loading ? (
          <div className="glass rounded-xl p-12 text-center">
            <p className="text-4xl mb-4">📖</p>
            <p className="text-[hsl(var(--text-secondary))]">
              Click "Generate Guide" to create a comprehensive onboarding document.
            </p>
          </div>
        ) : null}
      </div>
    </div>
  );
}
