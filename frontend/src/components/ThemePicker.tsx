import { useThemeStore } from '../stores/themeStore';
import { themes } from '../theme/presets';

export function ThemePicker() {
  const { themeId, setTheme } = useThemeStore();

  return (
    <div className="relative group">
      <button
        className="w-10 h-10 rounded-lg flex items-center justify-center text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))] transition-colors"
        title="Theme"
      >
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="12" cy="12" r="5" />
          <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
        </svg>
      </button>

      <div className="glass-strong absolute bottom-0 left-14 hidden group-hover:flex flex-col gap-1 p-2 rounded-lg z-50 min-w-[140px]">
        {themes.map((t) => (
          <button
            key={t.id}
            onClick={() => setTheme(t.id)}
            className={`px-3 py-1.5 rounded text-sm text-left transition-colors ${
              themeId === t.id
                ? 'bg-[hsla(var(--accent)/0.2)] text-[hsl(var(--accent))]'
                : 'text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))] hover:bg-[hsla(var(--bg-glass)/0.5)]'
            }`}
          >
            {t.name}
          </button>
        ))}
      </div>
    </div>
  );
}
