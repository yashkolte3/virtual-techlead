import { create } from 'zustand';
import { applyTheme, getStoredTheme } from '../theme/presets';

interface ThemeStore {
  themeId: string;
  setTheme: (id: string) => void;
}

export const useThemeStore = create<ThemeStore>((set) => ({
  themeId: getStoredTheme(),
  setTheme: (id) => {
    applyTheme(id);
    set({ themeId: id });
  },
}));
