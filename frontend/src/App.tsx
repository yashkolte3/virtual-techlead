import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { useEffect } from 'react';
import { Layout } from './components/Layout';
import { ProjectsPage } from './pages/ProjectsPage';
import { DashboardPage } from './pages/DashboardPage';
import { ChatPage } from './pages/ChatPage';
import { DiffPage } from './pages/DiffPage';
import { OnboardPage } from './pages/OnboardPage';
import { applyTheme, getStoredTheme } from './theme/presets';

export default function App() {
  useEffect(() => {
    applyTheme(getStoredTheme());
  }, []);

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<ProjectsPage />} />
          <Route path="/project/:projectId" element={<DashboardPage />} />
          <Route path="/project/:projectId/chat" element={<ChatPage />} />
          <Route path="/project/:projectId/diff" element={<DiffPage />} />
          <Route path="/project/:projectId/onboard" element={<OnboardPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
