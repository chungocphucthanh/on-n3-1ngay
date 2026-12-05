import { create } from 'zustand';

export type DictDrawerTab = 'vocab' | 'kanji' | 'examples' | 'grammar';

interface DictState {
  isOpen: boolean;
  query: string;
  activeTab: DictDrawerTab;
  selectedKanjiLiteral: string | null;
  openDrawer: (opts?: { query?: string; tab?: DictDrawerTab; kanjiLiteral?: string | null }) => void;
  closeDrawer: () => void;
  setQuery: (query: string) => void;
  setActiveTab: (tab: DictDrawerTab) => void;
  selectKanji: (literal: string | null) => void;
}

export const useDictStore = create<DictState>((set) => ({
  isOpen: false,
  query: '',
  activeTab: 'vocab',
  selectedKanjiLiteral: null,
  openDrawer: (opts) =>
    set((state) => ({
      isOpen: true,
      query: opts?.query !== undefined ? opts.query : state.query,
      activeTab: opts?.tab !== undefined ? opts.tab : state.activeTab,
      selectedKanjiLiteral:
        opts?.kanjiLiteral !== undefined ? opts.kanjiLiteral : state.selectedKanjiLiteral,
    })),
  closeDrawer: () => set({ isOpen: false }),
  setQuery: (query) => set({ query }),
  setActiveTab: (activeTab) => set({ activeTab }),
  selectKanji: (selectedKanjiLiteral) =>
    set((state) => ({
      isOpen: selectedKanjiLiteral ? true : state.isOpen,
      activeTab: selectedKanjiLiteral ? 'kanji' : state.activeTab,
      selectedKanjiLiteral,
    })),
}));
