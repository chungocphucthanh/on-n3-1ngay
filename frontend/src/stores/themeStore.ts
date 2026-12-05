import { create } from 'zustand';

interface ThemeState {
  isDark: boolean;
  toggleTheme: () => void;
  setDark: (dark: boolean) => void;
}

const STORAGE_KEY = 'n3_mazii_theme';

function applyHtmlDarkClass(dark: boolean): void {
  if (typeof document === 'undefined') return;
  const root = document.documentElement;
  if (dark) {
    root.classList.add('dark');
  } else {
    root.classList.remove('dark');
  }
}

function getInitialDark(): boolean {
  if (typeof window === 'undefined') return false;
  const saved = localStorage.getItem(STORAGE_KEY);
  return saved === 'dark';
}

const initialDark = getInitialDark();
applyHtmlDarkClass(initialDark);

export const useThemeStore = create<ThemeState>((set) => ({
  isDark: initialDark,
  toggleTheme: () =>
    set((state) => {
      const next = !state.isDark;
      localStorage.setItem(STORAGE_KEY, next ? 'dark' : 'light');
      applyHtmlDarkClass(next);
      return { isDark: next };
    }),
  setDark: (dark: boolean) => {
    localStorage.setItem(STORAGE_KEY, dark ? 'dark' : 'light');
    applyHtmlDarkClass(dark);
    set({ isDark: dark });
  },
}));
