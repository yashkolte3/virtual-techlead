import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { useProjectStore } from '../stores/projectStore';
import { ThemePicker } from './ThemePicker';

export function Layout() {
  const currentProject = useProjectStore((s) => s.currentProject);
  const navigate = useNavigate();

  return (
    <div className="flex h-full">
      {/* Sidebar nav */}
      <nav className="glass-strong flex flex-col w-16 items-center py-4 gap-3 shrink-0">
        <button
          onClick={() => navigate('/')}
          className="w-10 h-10 rounded-lg flex items-center justify-center text-[hsl(var(--accent))] hover:bg-[hsla(var(--accent)/0.1)] transition-colors"
          title="Projects"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
          </svg>
        </button>

        {currentProject && (
          <>
            <NavLink to={`/project/${currentProject.id}`} end title="Dashboard"
              className={({ isActive }) => `w-10 h-10 rounded-lg flex items-center justify-center transition-colors ${isActive ? 'bg-[hsla(var(--accent)/0.2)] text-[hsl(var(--accent))]' : 'text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]'}`}
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="10" /><circle cx="12" cy="12" r="3" />
              </svg>
            </NavLink>

            <NavLink to={`/project/${currentProject.id}/chat`} title="Chat"
              className={({ isActive }) => `w-10 h-10 rounded-lg flex items-center justify-center transition-colors ${isActive ? 'bg-[hsla(var(--accent)/0.2)] text-[hsl(var(--accent))]' : 'text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]'}`}
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
              </svg>
            </NavLink>

            <NavLink to={`/project/${currentProject.id}/diff`} title="Diff"
              className={({ isActive }) => `w-10 h-10 rounded-lg flex items-center justify-center transition-colors ${isActive ? 'bg-[hsla(var(--accent)/0.2)] text-[hsl(var(--accent))]' : 'text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]'}`}
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M12 3v18M3 12h18" />
              </svg>
            </NavLink>

            <NavLink to={`/project/${currentProject.id}/onboard`} title="Onboard"
              className={({ isActive }) => `w-10 h-10 rounded-lg flex items-center justify-center transition-colors ${isActive ? 'bg-[hsla(var(--accent)/0.2)] text-[hsl(var(--accent))]' : 'text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]'}`}
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" /><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
              </svg>
            </NavLink>
          </>
        )}

        <div className="mt-auto">
          <ThemePicker />
        </div>
      </nav>

      {/* Main content */}
      <main className="flex-1 overflow-hidden">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.2 }}
          className="h-full"
        >
          <Outlet />
        </motion.div>
      </main>
    </div>
  );
}
