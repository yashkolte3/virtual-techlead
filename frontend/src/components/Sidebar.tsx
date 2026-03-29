import { motion, AnimatePresence } from 'framer-motion';
import { useDashboardStore } from '../stores/dashboardStore';
import { NodeInfo } from './NodeInfo';
import { SearchBar } from './SearchBar';
import { LayerFilter } from './LayerFilter';
import { TourView } from './TourView';

const TABS = [
  { key: 'info' as const, label: 'Info' },
  { key: 'search' as const, label: 'Search' },
  { key: 'layers' as const, label: 'Layers' },
  { key: 'tour' as const, label: 'Tour' },
];

export function Sidebar() {
  const sidebarTab = useDashboardStore((s) => s.sidebarTab);
  const setSidebarTab = useDashboardStore((s) => s.setSidebarTab);

  return (
    <div className="glass-strong w-80 shrink-0 flex flex-col h-full overflow-hidden">
      {/* Tab bar */}
      <div className="flex border-b border-[hsla(var(--border)/0.5)]">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setSidebarTab(tab.key)}
            className={`flex-1 py-2.5 text-xs font-medium transition-colors relative ${
              sidebarTab === tab.key
                ? 'text-[hsl(var(--accent))]'
                : 'text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]'
            }`}
          >
            {tab.label}
            {sidebarTab === tab.key && (
              <motion.div
                layoutId="sidebar-tab-indicator"
                className="absolute bottom-0 left-0 right-0 h-0.5 bg-[hsl(var(--accent))]"
              />
            )}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <div className="flex-1 overflow-y-auto p-3">
        <AnimatePresence mode="wait">
          <motion.div
            key={sidebarTab}
            initial={{ opacity: 0, x: 10 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -10 }}
            transition={{ duration: 0.15 }}
          >
            {sidebarTab === 'info' && <NodeInfo />}
            {sidebarTab === 'search' && <SearchBar />}
            {sidebarTab === 'layers' && <LayerFilter />}
            {sidebarTab === 'tour' && <TourView />}
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}
