import axios from 'axios';
import type {
  AnalysisStatus,
  ChatMessage,
  DiffResult,
  ExplainResult,
  KnowledgeGraph,
  Project,
  SearchResult,
} from '../types';

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
});

// Inject auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

/* Auth */
export const authApi = {
  register: (email: string, password: string) =>
    api.post<{ access_token: string }>('/auth/register', { email, password }),
  login: (email: string, password: string) =>
    api.post<{ access_token: string }>('/auth/login', { email, password }),
  me: () => api.get<{ id: string; email: string }>('/auth/me'),
};

/* Projects */
export const projectsApi = {
  list: () => api.get<{ projects: Project[] }>('/projects/'),
  get: (id: string) => api.get<Project>(`/projects/${id}`),
  create: (name: string, description: string) =>
    api.post<Project>('/projects/', { name, description }),
  delete: (id: string) => api.delete(`/projects/${id}`),
  upload: (id: string, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.post(`/projects/${id}/upload`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  reanalyze: (id: string) => api.post(`/projects/${id}/reanalyze`),
  analysisStatus: (id: string) =>
    api.get<AnalysisStatus>(`/projects/${id}/analysis/status`),
};

/* Graph */
export const graphApi = {
  get: (projectId: string) =>
    api.get<KnowledgeGraph>(`/projects/${projectId}/graph`),
  search: (projectId: string, query: string, limit = 50) =>
    api.get<SearchResult[]>(`/projects/${projectId}/graph/search`, {
      params: { q: query, limit },
    }),
};

/* Chat */
export const chatApi = {
  send: (projectId: string, query: string) =>
    api.post<{ answer: string; relevant_nodes: any[]; relevant_edges: any[] }>(
      `/projects/${projectId}/chat`,
      { query },
    ),
};

/* Diff */
export const diffApi = {
  analyze: (projectId: string, changedFiles: string[]) =>
    api.post<DiffResult>(`/projects/${projectId}/diff`, {
      changed_files: changedFiles,
    }),
};

/* Explain */
export const explainApi = {
  explain: (projectId: string, path: string) =>
    api.post<ExplainResult>(`/projects/${projectId}/explain`, { path }),
};

/* Onboard */
export const onboardApi = {
  generate: (projectId: string) =>
    api.post<{ markdown: string }>(`/projects/${projectId}/onboard`),
};

export default api;
