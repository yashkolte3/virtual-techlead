import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ReactFlowProvider } from '@xyflow/react';
import { graphApi, projectsApi } from '../api/client';
import { useDashboardStore } from '../stores/dashboardStore';
import { useProjectStore } from '../stores/projectStore';
import { GraphView } from '../components/GraphView';
import { Sidebar } from '../components/Sidebar';
import type { Project } from '../types';

export function DashboardPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();
  const setGraph = useDashboardStore((s) => s.setGraph);
  const setCurrentProject = useProjectStore((s) => s.setCurrentProject);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [project, setProject] = useState<Project | null>(null);

  useEffect(() => {
    if (!projectId) return;

    let cancelled = false;
    const load = async () => {
      try {
        setLoading(true);
        const projRes = await projectsApi.get(projectId);
        if (cancelled) return;

        const proj = projRes.data;
        setProject(proj);
        setCurrentProject(proj);

        if (proj.status === 'ready') {
          const graphRes = await graphApi.get(projectId);
          if (!cancelled) setGraph(graphRes.data);
        }

        setError(null);
      } catch (e: any) {
        if (!cancelled) {
          setError(e.response?.data?.detail || 'Failed to load project');
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    load();

    return () => { cancelled = true; };
  }, [projectId, setGraph, setCurrentProject]);

  // Poll while analyzing
  useEffect(() => {
    if (!projectId || !project || project.status !== 'analyzing') return;

    const interval = setInterval(async () => {
      try {
        const res = await projectsApi.get(projectId);
        setProject(res.data);
        setCurrentProject(res.data);
        if (res.data.status === 'ready') {
          const graphRes = await graphApi.get(projectId);
          setGraph(graphRes.data);
        }
      } catch { /* ignore polling errors */ }
    }, 3000);
    return () => clearInterval(interval);
  }, [projectId, project?.status, setGraph, setCurrentProject]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-[hsl(var(--text-secondary))]">Loading dashboard...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <p className="text-[hsl(var(--danger))]">{error}</p>
          <button
            onClick={() => navigate('/')}
            className="mt-4 text-sm text-[hsl(var(--accent))] hover:underline"
          >
            &larr; Back to projects
          </button>
        </div>
      </div>
    );
  }

  if (project && project.status === 'analyzing') {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <div className="inline-block w-8 h-8 border-2 border-[hsl(var(--accent))] border-t-transparent rounded-full animate-spin mb-4" />
          <p className="text-[hsl(var(--text-primary))] font-medium">Analyzing codebase...</p>
          <p className="text-sm text-[hsl(var(--text-secondary))] mt-1">This may take a moment</p>
          <button
            onClick={() => navigate('/')}
            className="mt-6 text-sm text-[hsl(var(--accent))] hover:underline"
          >
            &larr; Back to projects
          </button>
        </div>
      </div>
    );
  }

  if (project && (project.status === 'pending' || project.status === 'failed')) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <p className="text-[hsl(var(--text-primary))]">
            {project.status === 'failed' ? 'Analysis failed.' : 'No analysis yet.'}
          </p>
          <p className="text-sm text-[hsl(var(--text-secondary))] mt-1">
            {project.status === 'failed'
              ? 'Please try uploading again.'
              : 'Upload a zip file to analyze the codebase.'}
          </p>
          <button
            onClick={() => navigate('/')}
            className="mt-6 text-sm text-[hsl(var(--accent))] hover:underline"
          >
            &larr; Back to projects
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-full">
      <div className="flex-1">
        <ReactFlowProvider>
          <GraphView />
        </ReactFlowProvider>
      </div>
      <Sidebar />
    </div>
  );
}
