/* Theme engine — CSS custom property presets + runtime switching */

export interface ThemePreset {
  id: string;
  name: string;
  vars: Record<string, string>;
}

export const themes: ThemePreset[] = [
  {
    id: 'midnight',
    name: 'Midnight',
    vars: {
      '--bg-primary': '222 47% 6%',
      '--bg-secondary': '222 47% 10%',
      '--bg-glass': '222 47% 14%',
      '--text-primary': '210 40% 96%',
      '--text-secondary': '215 20% 65%',
      '--accent': '217 91% 60%',
      '--accent-muted': '217 91% 40%',
      '--border': '215 20% 20%',
      '--danger': '0 84% 60%',
      '--success': '142 71% 45%',
      '--warning': '38 92% 50%',
      '--glass-opacity': '0.6',
      '--blur': '12px',
    },
  },
  {
    id: 'aurora',
    name: 'Aurora',
    vars: {
      '--bg-primary': '240 20% 5%',
      '--bg-secondary': '250 25% 10%',
      '--bg-glass': '255 30% 15%',
      '--text-primary': '280 40% 95%',
      '--text-secondary': '270 15% 60%',
      '--accent': '280 80% 65%',
      '--accent-muted': '280 80% 40%',
      '--border': '270 20% 22%',
      '--danger': '350 80% 60%',
      '--success': '160 70% 45%',
      '--warning': '40 90% 55%',
      '--glass-opacity': '0.55',
      '--blur': '14px',
    },
  },
  {
    id: 'daylight',
    name: 'Daylight',
    vars: {
      '--bg-primary': '0 0% 97%',
      '--bg-secondary': '0 0% 93%',
      '--bg-glass': '0 0% 100%',
      '--text-primary': '222 47% 11%',
      '--text-secondary': '215 14% 45%',
      '--accent': '217 91% 50%',
      '--accent-muted': '217 91% 70%',
      '--border': '214 12% 82%',
      '--danger': '0 84% 50%',
      '--success': '142 71% 35%',
      '--warning': '38 92% 45%',
      '--glass-opacity': '0.85',
      '--blur': '8px',
    },
  },
  {
    id: 'sunset',
    name: 'Sunset',
    vars: {
      '--bg-primary': '15 30% 5%',
      '--bg-secondary': '15 25% 10%',
      '--bg-glass': '15 20% 14%',
      '--text-primary': '30 60% 95%',
      '--text-secondary': '20 20% 60%',
      '--accent': '25 100% 55%',
      '--accent-muted': '25 80% 35%',
      '--border': '15 15% 22%',
      '--danger': '0 80% 55%',
      '--success': '145 65% 42%',
      '--warning': '45 95% 55%',
      '--glass-opacity': '0.55',
      '--blur': '12px',
    },
  },
  {
    id: 'monochrome',
    name: 'Monochrome',
    vars: {
      '--bg-primary': '0 0% 5%',
      '--bg-secondary': '0 0% 10%',
      '--bg-glass': '0 0% 14%',
      '--text-primary': '0 0% 92%',
      '--text-secondary': '0 0% 55%',
      '--accent': '0 0% 75%',
      '--accent-muted': '0 0% 45%',
      '--border': '0 0% 20%',
      '--danger': '0 70% 55%',
      '--success': '120 40% 45%',
      '--warning': '45 70% 50%',
      '--glass-opacity': '0.6',
      '--blur': '10px',
    },
  },
];

export function applyTheme(themeId: string): void {
  const theme = themes.find((t) => t.id === themeId);
  if (!theme) return;

  const root = document.documentElement;
  for (const [key, value] of Object.entries(theme.vars)) {
    root.style.setProperty(key, value);
  }
  localStorage.setItem('theme', themeId);
}

export function getStoredTheme(): string {
  return localStorage.getItem('theme') || 'midnight';
}
