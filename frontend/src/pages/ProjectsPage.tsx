import { useState, useCallback, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { useProjectStore } from '../stores/projectStore';
import { projectsApi } from '../api/client';

export function ProjectsPage() {
  const { projects, loading, fetchProjects, createProject, deleteProject, setCurrentProject } = useProjectStore();
  const navigate = useNavigate();
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [uploading, setUploading] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploadTargetId, setUploadTargetId] = useState<string | null>(null);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  // Poll for status updates while any project is "analyzing"
  useEffect(() => {
    const hasAnalyzing = projects.some((p) => p.status === 'analyzing');
    if (!hasAnalyzing) return;

    const interval = setInterval(() => {
      fetchProjects();
    }, 3000);
    return () => clearInterval(interval);
  }, [projects, fetchProjects]);

  const handleCreate = async () => {
    if (!name.trim()) return;
    const project = await createProject(name, description);
    setShowCreate(false);
    setName('');
    setDescription('');
    // Prompt upload
    setUploadTargetId(project.id);
    fileInputRef.current?.click();
  };

  const handleUpload = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !uploadTargetId) return;
    setUploading(uploadTargetId);
    try {
      await projectsApi.upload(uploadTargetId, file);
      await projectsApi.reanalyze(uploadTargetId);
      await fetchProjects();
    } finally {
      setUploading(null);
      setUploadTargetId(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  }, [uploadTargetId, fetchProjects]);

  const openProject = (project: any) => {
    setCurrentProject(project);
    navigate(`/project/${project.id}`);
  };

  return (
    <div className="h-full overflow-y-auto p-8">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold">Projects</h1>
            <p className="text-sm text-[hsl(var(--text-secondary))] mt-1">
              Upload and analyze codebases
            </p>
          </div>
          <button
            onClick={() => setShowCreate(true)}
            className="px-4 py-2 rounded-lg bg-[hsl(var(--accent))] text-white text-sm font-medium hover:opacity-90 transition-opacity"
          >
            + New Project
          </button>
        </div>

        {/* Hidden file input */}
        <input
          ref={fileInputRef}
          type="file"
          accept=".zip"
          className="hidden"
          onChange={handleUpload}
        />

        {/* Create dialog */}
        <AnimatePresence>
          {showCreate && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className="glass-strong rounded-xl p-6 mb-6"
            >
              <h2 className="text-lg font-semibold mb-4">New Project</h2>
              <div className="space-y-3">
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Project name"
                  className="w-full bg-[hsla(var(--bg-glass)/0.5)] border border-[hsla(var(--border)/0.5)] rounded-lg px-3 py-2 text-sm outline-none focus:border-[hsl(var(--accent))]"
                  autoFocus
                />
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Description (optional)"
                  rows={2}
                  className="w-full bg-[hsla(var(--bg-glass)/0.5)] border border-[hsla(var(--border)/0.5)] rounded-lg px-3 py-2 text-sm outline-none focus:border-[hsl(var(--accent))] resize-none"
                />
                <div className="flex gap-2 justify-end">
                  <button
                    onClick={() => setShowCreate(false)}
                    className="px-4 py-1.5 rounded-lg text-sm text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleCreate}
                    className="px-4 py-1.5 rounded-lg bg-[hsl(var(--accent))] text-white text-sm hover:opacity-90"
                  >
                    Create & Upload
                  </button>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Project list */}
        {loading ? (
          <div className="text-center text-[hsl(var(--text-secondary))]">Loading...</div>
        ) : projects.length === 0 ? (
          <div className="glass rounded-xl p-12 text-center">
            <p className="text-[hsl(var(--text-secondary))]">No projects yet. Create one to get started.</p>
          </div>
        ) : (
          <div className="grid gap-4 grid-cols-1 md:grid-cols-2">
            {projects.map((project) => (
              <motion.div
                key={project.id}
                layout
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="glass rounded-xl p-5 cursor-pointer hover:border-[hsla(var(--accent)/0.4)] transition-colors group"
                onClick={() => openProject(project)}
              >
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="font-semibold group-hover:text-[hsl(var(--accent))] transition-colors">
                      {project.name}
                    </h3>
                    {project.description && (
                      <p className="text-xs text-[hsl(var(--text-secondary))] mt-1 line-clamp-2">
                        {project.description}
                      </p>
                    )}
                  </div>
                  <StatusBadge status={project.status} />
                </div>

                <div className="flex items-center gap-4 mt-3 text-xs text-[hsl(var(--text-secondary))]">
                  <span>{project.file_count} files</span>
                  <span>{project.node_count} nodes</span>
                  <span>{new Date(project.created_at).toLocaleDateString()}</span>
                </div>

                {uploading === project.id && (
                  <div className="mt-2 h-1 bg-[hsla(var(--border)/0.5)] rounded-full overflow-hidden">
                    <div className="h-full bg-[hsl(var(--accent))] animate-pulse" style={{ width: '60%' }} />
                  </div>
                )}

                <div className="flex gap-2 mt-3 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setUploadTargetId(project.id);
                      fileInputRef.current?.click();
                    }}
                    className="text-[10px] px-2 py-1 rounded bg-[hsla(var(--accent)/0.1)] text-[hsl(var(--accent))]"
                  >
                    Upload
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      if (confirm('Delete this project?')) deleteProject(project.id);
                    }}
                    className="text-[10px] px-2 py-1 rounded bg-[hsla(var(--danger)/0.1)] text-[hsl(var(--danger))]"
                  >
                    Delete
                  </button>
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    pending: 'var(--text-secondary)',
    analyzing: 'var(--warning)',
    ready: 'var(--success)',
    failed: 'var(--danger)',
  };
  const color = colors[status] || colors.pending;
  return (
    <span
      className="text-[10px] px-2 py-0.5 rounded-full"
      style={{ backgroundColor: `hsl(${color} / 0.15)`, color: `hsl(${color})` }}
    >
      {status}
    </span>
  );
}
