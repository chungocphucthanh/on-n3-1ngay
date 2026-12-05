import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  ArrowLeft,
  BookMarked,
  BookmarkCheck,
  BookmarkPlus,
  BookOpen,
  Info,
  Layers,
  Loader2,
  MoreVertical,
  NotebookText,
  Plus,
  RefreshCw,
  Search,
  Volume2,
  X,
} from 'lucide-react';
import { api } from '../lib/api';
import { playQuickAudio } from '../lib/format';
import { useDictStore } from '../stores/dictStore';
import type {
  Flashcard,
  FlashcardMasteryBuckets,
  GrammarEntry,
  KanjiEntry,
  MasteryBucketKey,
} from '../types/api';
import type { FlashcardLaunchConfig } from '../components/FlashcardStudyView';
import { RichJapaneseText } from '../components/RichJapaneseText';

type LearningSubTab = 'notebooks' | 'vocab' | 'kanji' | 'grammar';

interface NotebookDeck {
  id: string;
  name: string;
  count: number;
  subtitle: string;
  category?: string;
  savedOnly?: boolean;
  isMistakeDeck?: boolean;
}

interface LearningHubPageProps {
  mistakesDueCount: number;
  onLaunchFlashcards: (config: FlashcardLaunchConfig) => void;
  onNavigateMistakes: () => void;
}

const DEFAULT_CATEGORIES = ['Hán Việt', 'Thuần Nhật', 'Katakana', 'Phó từ', 'Từ láy'];

export const LearningHubPage: React.FC<LearningHubPageProps> = ({
  mistakesDueCount,
  onLaunchFlashcards,
  onNavigateMistakes,
}) => {
  const { openDrawer, selectKanji } = useDictStore();

  const [activeTab, setActiveTab] = useState<LearningSubTab>('notebooks');
  const [srsEnabled, setSrsEnabled] = useState(false);

  // Mastery summary & notebook list state
  const [summaryLoading, setSummaryLoading] = useState(true);
  const [buckets, setBuckets] = useState<FlashcardMasteryBuckets>({
    unlearned: 0,
    fuzzy: 0,
    familiar: 0,
    mastered: 0,
  });
  const [notebooks, setNotebooks] = useState<NotebookDeck[]>([]);
  const [notebookSearch, setNotebookSearch] = useState('');
  const [selectedNotebook, setSelectedNotebook] = useState<NotebookDeck | null>(null);
  const [notebookCards, setNotebookCards] = useState<Flashcard[]>([]);
  const [notebookCardsLoading, setNotebookCardsLoading] = useState(false);

  // Add custom word modal
  const [addModalOpen, setAddModalOpen] = useState(false);
  const [newWordJa, setNewWordJa] = useState('');
  const [newReading, setNewReading] = useState('');
  const [newHanViet, setNewHanViet] = useState('');
  const [newMeaningVi, setNewMeaningVi] = useState('');
  const [savingWord, setSavingWord] = useState(false);

  // Tab 2: Vocab N3 directory
  const [vocabQuery, setVocabQuery] = useState('');
  const [vocabCategory, setVocabCategory] = useState<string>('ALL');
  const [vocabCards, setVocabCards] = useState<Flashcard[]>([]);
  const [vocabTotal, setVocabTotal] = useState(0);
  const [vocabLoading, setVocabLoading] = useState(false);
  const [savedVocabIds, setSavedVocabIds] = useState<Record<number, boolean>>({});

  // Tab 3: Kanji directory
  const [kanjiQuery, setKanjiQuery] = useState('');
  const [kanjiList, setKanjiList] = useState<KanjiEntry[]>([]);
  const [kanjiLoading, setKanjiLoading] = useState(false);

  // Tab 4: Grammar directory
  const [grammarQuery, setGrammarQuery] = useState('');
  const [grammarList, setGrammarList] = useState<GrammarEntry[]>([]);
  const [grammarLoading, setGrammarLoading] = useState(false);

  // Fetch Mastery Buckets & Notebooks (uses /api/flashcards/summary with graceful fallback)
  const loadSummaryAndNotebooks = useCallback(async () => {
    setSummaryLoading(true);
    try {
      const summary = await api.getFlashcardsSummary();
      setBuckets(summary.buckets);

      const decks: NotebookDeck[] = [];
      decks.push({
        id: 'saved',
        name: 'Sổ tay đã lưu',
        count: summary.saved_count ?? 0,
        subtitle: 'Từ bạn đánh dấu',
        savedOnly: true,
      });
      decks.push({
        id: 'all-n3',
        name: 'Tất cả từ vựng N3',
        count: summary.total,
        subtitle: 'Kho từ vựng cốt lõi',
      });
      if (summary.categories && summary.categories.length > 0) {
        for (const c of summary.categories) {
          if (c.count > 0 && c.name) {
            decks.push({
              id: `cat-${c.name}`,
              name: c.name,
              count: c.count,
              subtitle: 'Phân loại N3',
              category: c.name,
            });
          }
        }
      }
      setNotebooks(decks);
    } catch {
      // Fallback when /api/flashcards/summary is unavailable
      try {
        const [allRes, savedRes, ...catResults] = await Promise.all([
          api.getFlashcards({ limit: 200 }),
          api.getFlashcards({ saved_only: true, limit: 1 }),
          ...DEFAULT_CATEGORIES.map((cat) =>
            api.getFlashcards({ category: cat, limit: 1 }).then((r) => ({ name: cat, count: r.total })),
          ),
        ]);
        const computed: FlashcardMasteryBuckets = {
          unlearned: 0,
          fuzzy: 0,
          familiar: 0,
          mastered: 0,
        };
        for (const c of allRes.cards) {
          if (c.srs_repetitions <= 0) computed.unlearned++;
          else if (c.srs_repetitions === 1) computed.fuzzy++;
          else if (c.srs_repetitions === 2) computed.familiar++;
          else computed.mastered++;
        }
        // Scale unlearned to total if DB has more than 200 cards
        if (allRes.total > allRes.cards.length) {
          computed.unlearned += allRes.total - allRes.cards.length;
        }
        setBuckets(computed);

        const decks: NotebookDeck[] = [
          {
            id: 'saved',
            name: 'Sổ tay đã lưu',
            count: savedRes.total,
            subtitle: 'Từ bạn đánh dấu',
            savedOnly: true,
          },
          {
            id: 'all-n3',
            name: 'Tất cả từ vựng N3',
            count: allRes.total,
            subtitle: 'Kho từ vựng cốt lõi',
          },
          ...catResults
            .filter((c) => c.count > 0)
            .map((c) => ({
              id: `cat-${c.name}`,
              name: c.name,
              count: c.count,
              subtitle: 'Phân loại N3',
              category: c.name,
            })),
        ];
        setNotebooks(decks);
      } catch {
        setNotebooks([]);
      }
    } finally {
      setSummaryLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSummaryAndNotebooks();
  }, [loadSummaryAndNotebooks]);

  const openNotebookDetail = async (deck: NotebookDeck) => {
    if (deck.isMistakeDeck) {
      onNavigateMistakes();
      return;
    }
    setSelectedNotebook(deck);
    setNotebookCardsLoading(true);
    try {
      const res = await api.getFlashcards({
        category: deck.category,
        saved_only: deck.savedOnly,
        due_only: srsEnabled || undefined,
        limit: 80,
      });
      setNotebookCards(res.cards);
    } catch {
      setNotebookCards([]);
    } finally {
      setNotebookCardsLoading(false);
    }
  };

  // Load Vocab tab
  const loadVocabTab = useCallback(async () => {
    setVocabLoading(true);
    try {
      const res = await api.getFlashcards({
        category: vocabCategory !== 'ALL' && vocabCategory !== 'SAVED' ? vocabCategory : undefined,
        saved_only: vocabCategory === 'SAVED' ? true : undefined,
        q: vocabQuery.trim() || undefined,
        limit: 60,
      });
      setVocabCards(res.cards);
      setVocabTotal(res.total);
    } catch {
      setVocabCards([]);
    } finally {
      setVocabLoading(false);
    }
  }, [vocabCategory, vocabQuery]);

  useEffect(() => {
    if (activeTab === 'vocab') {
      void loadVocabTab();
    }
  }, [activeTab, vocabCategory]);

  // Load Kanji tab
  const loadKanjiTab = useCallback(async (q: string) => {
    setKanjiLoading(true);
    try {
      const res = await api.dictSearch(q.trim() || '人', 'kanji', 40);
      setKanjiList(res.kanji);
    } catch {
      setKanjiList([]);
    } finally {
      setKanjiLoading(false);
    }
  }, []);

  useEffect(() => {
    if (activeTab === 'kanji' && kanjiList.length === 0) {
      void loadKanjiTab(kanjiQuery);
    }
  }, [activeTab]);

  // Load Grammar tab
  const loadGrammarTab = useCallback(async (q: string) => {
    setGrammarLoading(true);
    try {
      const res = await api.dictSearch(q.trim() || 'て', 'grammar', 36);
      setGrammarList(res.grammar);
    } catch {
      setGrammarList([]);
    } finally {
      setGrammarLoading(false);
    }
  }, []);

  useEffect(() => {
    if (activeTab === 'grammar' && grammarList.length === 0) {
      void loadGrammarTab(grammarQuery);
    }
  }, [activeTab]);

  const handleCreateCustomWord = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newWordJa.trim()) return;
    setSavingWord(true);
    try {
      await api.saveFlashcard({
        vocab_id: null,
        word_ja: newWordJa.trim(),
        reading_kana: newReading.trim(),
        han_viet: newHanViet.trim(),
        meaning_vi: newMeaningVi.trim(),
      });
      setNewWordJa('');
      setNewReading('');
      setNewHanViet('');
      setNewMeaningVi('');
      setAddModalOpen(false);
      void loadSummaryAndNotebooks();
    } catch {
      // ignore
    } finally {
      setSavingWord(false);
    }
  };

  const handleQuickSaveCard = async (c: Flashcard) => {
    try {
      await api.saveFlashcard({
        vocab_id: c.id,
        word_ja: c.word_ja,
        reading_kana: c.reading_kana,
        han_viet: c.han_viet,
        meaning_vi: c.meaning_vi || c.meaning_en,
      });
      setSavedVocabIds((prev) => ({ ...prev, [c.id]: true }));
    } catch {
      // ignore
    }
  };

  const filteredNotebooks = useMemo(() => {
    const allDecks: NotebookDeck[] = [
      ...notebooks,
      {
        id: 'mistakes-srs',
        name: 'Sổ tay câu sai JLPT',
        count: mistakesDueCount,
        subtitle: 'Ôn câu làm sai (0/3 → 3/3)',
        isMistakeDeck: true,
      },
    ];
    const q = notebookSearch.trim().toLowerCase();
    if (!q) return allDecks;
    return allDecks.filter(
      (d) => d.name.toLowerCase().includes(q) || d.subtitle.toLowerCase().includes(q),
    );
  }, [notebooks, mistakesDueCount, notebookSearch]);

  const masteryCards: {
    key: MasteryBucketKey;
    label: string;
    count: number;
    barCls: string;
  }[] = [
    { key: 'unlearned', label: 'Chưa thuộc', count: buckets.unlearned, barCls: 'bg-[#ef4444]' },
    { key: 'fuzzy', label: 'Thuộc lơ mơ', count: buckets.fuzzy, barCls: 'bg-[#f59e0b]' },
    { key: 'familiar', label: 'Thuộc kha khá', count: buckets.familiar, barCls: 'bg-[#1d6ae5]' },
    { key: 'mastered', label: 'Thuộc lâu lâu', count: buckets.mastered, barCls: 'bg-[#22c55e]' },
  ];

  const subTabs: { id: LearningSubTab; label: string }[] = [
    { id: 'notebooks', label: 'Sổ tay của tôi' },
    { id: 'vocab', label: 'Từ vựng N3' },
    { id: 'kanji', label: 'Hán tự' },
    { id: 'grammar', label: 'Ngữ pháp' },
  ];

  return (
    <div className="mx-auto max-w-[1080px] space-y-5">
      {/* Top Sub-tabs matching Screenshot 6 */}
      <div className="inline-flex flex-wrap items-center gap-1 rounded-2xl border border-slate-200/80 bg-white p-1.5 shadow-[0_1px_2px_rgba(15,23,42,0.03)] dark:border-slate-800 dark:bg-slate-900">
        {subTabs.map((t) => {
          const active = activeTab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => {
                setActiveTab(t.id);
                setSelectedNotebook(null);
              }}
              className={`rounded-xl px-4 py-2 text-xs font-bold transition ${
                active
                  ? 'bg-[#1d6ae5] text-white shadow-xs'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800'
              }`}
            >
              {t.label}
            </button>
          );
        })}
      </div>

      {/* ==================== TAB 1: SỔ TAY CỦA TÔI (Screenshot 6) ==================== */}
      {activeTab === 'notebooks' && !selectedNotebook && (
        <div className="space-y-5">
          {/* Card 1: Tổng quan + 4 Mastery Color-Bar Cards */}
          <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-3">
                <h2 className="text-[15px] font-bold text-slate-900 dark:text-white">
                  Tổng quan
                </h2>
                <span className="hidden h-4 w-px bg-slate-200 sm:inline-block dark:bg-slate-700" />
                <label className="flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-600 dark:text-slate-300">
                  <span>Học lặp lại ngắt quãng</span>
                  <span
                    title="Chỉ lấy các thẻ đã đến hạn ôn tập theo thuật toán SM-2"
                    className="text-slate-400"
                  >
                    <Info className="h-3.5 w-3.5" />
                  </span>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={srsEnabled}
                    onClick={() => setSrsEnabled((v) => !v)}
                    className={`relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors ${
                      srsEnabled ? 'bg-[#1d6ae5]' : 'bg-slate-300 dark:bg-slate-700'
                    }`}
                  >
                    <span
                      className={`inline-block h-3.5 w-3.5 transform rounded-full bg-white shadow-xs transition-transform ${
                        srsEnabled ? 'translate-x-[18px]' : 'translate-x-0.5'
                      }`}
                    />
                  </button>
                </label>
              </div>

              <button
                type="button"
                onClick={() =>
                  onLaunchFlashcards({
                    title: 'Ôn tập sổ tay N3',
                    dueOnly: srsEnabled,
                  })
                }
                className="inline-flex items-center gap-2 rounded-xl bg-[#1d6ae5] px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-[#1557c0]"
              >
                <Layers className="h-4 w-4" />
                <span>Ôn tập sổ tay</span>
              </button>
            </div>

            {/* 4 Color-Bar Mastery Cards matching Screenshot 6 */}
            <div className="mt-4 grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
              {masteryCards.map((m) => (
                <button
                  key={m.key}
                  type="button"
                  onClick={() =>
                    onLaunchFlashcards({
                      title: m.label,
                      mastery: m.key,
                      dueOnly: srsEnabled,
                    })
                  }
                  className="group flex items-stretch gap-3.5 rounded-xl border border-slate-200/80 bg-white px-4 py-3.5 text-left transition hover:border-[#1d6ae5]/50 hover:shadow-xs dark:border-slate-800 dark:bg-slate-900/80 dark:hover:border-sky-500/60"
                >
                  <span className={`w-1 shrink-0 rounded-full ${m.barCls}`} />
                  <div>
                    <p className="text-xs font-medium text-slate-600 dark:text-slate-400">
                      {m.label}
                    </p>
                    <p className="mt-1 flex items-baseline gap-1">
                      <span className="text-lg font-extrabold text-slate-900 tabular-nums dark:text-white">
                        {summaryLoading ? '—' : m.count.toLocaleString()}
                      </span>
                      <span className="text-xs font-medium text-slate-400">từ</span>
                    </p>
                  </div>
                </button>
              ))}
            </div>
          </section>

          {/* Card 2: Danh sách sổ tay (Screenshot 6) */}
          <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <h2 className="text-[15px] font-bold text-slate-900 dark:text-white">
                  Danh sách sổ tay
                </h2>
                <button
                  type="button"
                  onClick={() => void loadSummaryAndNotebooks()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200/80 bg-[#f4f7fa] px-2.5 py-1 text-[11px] font-semibold text-slate-600 transition hover:bg-slate-200/70 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                >
                  <RefreshCw className={`h-3 w-3 ${summaryLoading ? 'animate-spin' : ''}`} />
                  <span>Đồng bộ sổ tay</span>
                </button>
              </div>

              <div className="flex items-center gap-2">
                <div className="relative">
                  <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                  <input
                    type="text"
                    value={notebookSearch}
                    onChange={(e) => setNotebookSearch(e.target.value)}
                    placeholder="Tìm kiếm"
                    className="w-44 rounded-xl border border-slate-200 bg-white py-1.5 pl-8 pr-3 text-xs text-slate-800 placeholder-slate-400 focus:border-[#1d6ae5] focus:outline-none sm:w-56 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
                  />
                </div>
                <button
                  type="button"
                  onClick={() => setAddModalOpen(true)}
                  className="flex h-8 w-8 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-700 transition hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                  title="Thêm từ mới vào sổ tay"
                  aria-label="Thêm từ mới vào sổ tay"
                >
                  <Plus className="h-4 w-4" />
                </button>
              </div>
            </div>

            {summaryLoading ? (
              <div className="flex items-center justify-center py-12 text-[#1d6ae5]">
                <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Đang tải sổ tay...
              </div>
            ) : (
              <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {filteredNotebooks.map((deck) => (
                  <div
                    key={deck.id}
                    onClick={() => void openNotebookDetail(deck)}
                    className="group cursor-pointer rounded-xl border border-slate-200/75 bg-[#f4f7fa]/85 p-4 transition hover:border-[#1d6ae5]/60 hover:bg-white hover:shadow-xs dark:border-slate-800 dark:bg-slate-800/60 dark:hover:border-sky-500/60 dark:hover:bg-slate-800"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2.5 min-w-0">
                        <span
                          className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg ${
                            deck.isMistakeDeck
                              ? 'bg-rose-100 text-rose-600 dark:bg-rose-950/60 dark:text-rose-400'
                              : 'bg-amber-100 text-amber-500 dark:bg-amber-950/60 dark:text-amber-400'
                          }`}
                        >
                          {deck.isMistakeDeck ? (
                            <BookMarked className="h-4 w-4" />
                          ) : (
                            <NotebookText className="h-4 w-4" />
                          )}
                        </span>
                        <h3 className="truncate text-[13.5px] font-bold text-slate-800 group-hover:text-[#1d6ae5] dark:text-slate-100 dark:group-hover:text-sky-400">
                          {deck.name}
                        </h3>
                      </div>

                      {!deck.isMistakeDeck && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onLaunchFlashcards({
                              title: deck.name,
                              category: deck.category,
                              savedOnly: deck.savedOnly,
                              dueOnly: srsEnabled,
                            });
                          }}
                          className="rounded-lg p-1 text-slate-400 transition hover:bg-blue-50 hover:text-[#1d6ae5] dark:hover:bg-slate-700"
                          title="Mở FlashCard ngay"
                        >
                          <MoreVertical className="h-4 w-4" />
                        </button>
                      )}
                    </div>

                    <div className="mt-4 flex items-center justify-between border-t border-slate-200/70 pt-3 text-xs dark:border-slate-700/70">
                      <span className="font-semibold text-slate-700 dark:text-slate-200">
                        {deck.count.toLocaleString()} {deck.isMistakeDeck ? 'câu đến hạn' : 'từ'}
                      </span>
                      <span className="text-[11px] font-medium text-slate-400">
                        {deck.subtitle}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}

      {/* ==================== NOTEBOOK DETAIL VIEW ==================== */}
      {activeTab === 'notebooks' && selectedNotebook && (
        <section className="space-y-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4 dark:border-slate-800">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setSelectedNotebook(null)}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-[#f4f7fa] px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200/70 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                <span>Sổ tay</span>
              </button>
              <div>
                <h2 className="text-base font-extrabold text-slate-900 dark:text-white">
                  {selectedNotebook.name}
                </h2>
                <p className="text-xs text-slate-500">
                  {notebookCards.length} từ đang hiển thị · Nhấn vào bất kỳ từ nào để mở Chi tiết từ
                </p>
              </div>
            </div>

            <button
              type="button"
              disabled={notebookCards.length === 0}
              onClick={() =>
                onLaunchFlashcards({
                  title: selectedNotebook.name,
                  category: selectedNotebook.category,
                  savedOnly: selectedNotebook.savedOnly,
                  dueOnly: srsEnabled,
                  initialCards: notebookCards,
                })
              }
              className="inline-flex items-center gap-2 rounded-xl bg-[#1d6ae5] px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-[#1557c0] disabled:opacity-40"
            >
              <Layers className="h-4 w-4" />
              <span>Học FlashCard ({notebookCards.length})</span>
            </button>
          </div>

          {notebookCardsLoading ? (
            <div className="flex items-center justify-center py-12 text-[#1d6ae5]">
              <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Đang tải danh sách từ...
            </div>
          ) : notebookCards.length === 0 ? (
            <div className="py-12 text-center text-sm text-slate-500">
              Sổ tay này chưa có từ nào. Hãy tra từ hoặc bấm nút &ldquo;+&rdquo; để lưu từ mới!
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {notebookCards.map((c) => (
                <div
                  key={c.id}
                  onClick={() => openDrawer({ query: c.word_ja, tab: 'vocab', kanjiLiteral: null })}
                  className="flex cursor-pointer items-start justify-between gap-3 rounded-xl border border-slate-200/80 bg-[#f8fafc]/70 p-4 transition hover:border-[#1d6ae5] hover:bg-white dark:border-slate-800 dark:bg-slate-800/50 dark:hover:border-sky-500"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-baseline gap-2">
                      <span className="font-jp text-lg font-bold text-[#1d6ae5] dark:text-sky-400">
                        {c.word_ja}
                      </span>
                      {c.reading_kana && (
                        <span className="font-jp text-xs text-slate-500 dark:text-slate-400">
                          {c.reading_kana}
                        </span>
                      )}
                      {c.han_viet && (
                        <span className="rounded border border-slate-200 bg-white px-1.5 py-0.5 text-[10px] font-bold uppercase text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-amber-300">
                          {c.han_viet}
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-xs font-semibold text-slate-800 dark:text-slate-100">
                      {c.meaning_vi || c.meaning_en}
                    </p>
                    {c.example_ja && (
                      <p className="mt-1 line-clamp-1 font-jp text-[11px] text-slate-500 dark:text-slate-400">
                        VD: {c.example_ja}
                      </p>
                    )}
                  </div>
                  {c.audio_url && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        playQuickAudio(c.audio_url);
                      }}
                      className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-slate-200 bg-white text-[#1d6ae5] hover:bg-blue-50 dark:border-slate-700 dark:bg-slate-900 dark:text-sky-400"
                      title="Nghe phát âm"
                    >
                      <Volume2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* ==================== TAB 2: TỪ VỰNG N3 ==================== */}
      {activeTab === 'vocab' && (
        <section className="space-y-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-[15px] font-bold text-slate-900 dark:text-white">
                Kho từ vựng JLPT N3 ({vocabTotal.toLocaleString()} từ)
              </h2>
              <p className="text-xs text-slate-500">
                Nhấn vào bất kỳ từ nào để mở chi tiết Mazii hoặc bắt đầu học FlashCard.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void loadVocabTab();
                }}
                className="relative flex items-center"
              >
                <Search className="pointer-events-none absolute left-3 h-3.5 w-3.5 text-slate-400" />
                <input
                  type="text"
                  value={vocabQuery}
                  onChange={(e) => setVocabQuery(e.target.value)}
                  placeholder="Tìm từ, Hán-Việt, nghĩa..."
                  className="w-52 rounded-xl border border-slate-200 bg-[#f4f7fa] py-1.5 pl-8 pr-3 text-xs focus:border-[#1d6ae5] focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800"
                />
              </form>
              <button
                type="button"
                onClick={() =>
                  onLaunchFlashcards({
                    title: vocabCategory === 'ALL' ? 'Từ vựng N3' : vocabCategory,
                    category:
                      vocabCategory !== 'ALL' && vocabCategory !== 'SAVED'
                        ? vocabCategory
                        : undefined,
                    savedOnly: vocabCategory === 'SAVED',
                    initialCards: vocabCards.length > 0 ? vocabCards : undefined,
                  })
                }
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#1d6ae5] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-[#1557c0]"
              >
                <Layers className="h-3.5 w-3.5" /> FlashCard
              </button>
            </div>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {['ALL', ...DEFAULT_CATEGORIES, 'SAVED'].map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setVocabCategory(cat)}
                className={`rounded-lg px-3 py-1 text-xs font-semibold transition ${
                  vocabCategory === cat
                    ? 'bg-[#eff6ff] font-bold text-[#1d6ae5] ring-1 ring-[#1d6ae5]/30 dark:bg-sky-900/40 dark:text-sky-300'
                    : 'bg-[#f4f7fa] text-slate-600 hover:bg-slate-200/70 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {cat === 'ALL' ? 'Tất cả' : cat === 'SAVED' ? 'Đã lưu' : cat}
              </button>
            ))}
          </div>

          {vocabLoading ? (
            <div className="flex justify-center py-10 text-[#1d6ae5]">
              <Loader2 className="h-5 w-5 animate-spin" />
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {vocabCards.map((c) => {
                const isSaved = c.is_user_saved || savedVocabIds[c.id];
                return (
                  <div
                    key={c.id}
                    onClick={() => openDrawer({ query: c.word_ja, tab: 'vocab', kanjiLiteral: null })}
                    className="flex cursor-pointer items-start justify-between gap-3 rounded-xl border border-slate-200/80 bg-[#f8fafc]/70 p-3.5 transition hover:border-[#1d6ae5] hover:bg-white dark:border-slate-800 dark:bg-slate-800/50"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-baseline gap-2">
                        <span className="font-jp text-lg font-bold text-[#1d6ae5] dark:text-sky-400">
                          {c.word_ja}
                        </span>
                        <span className="font-jp text-xs text-slate-500">{c.reading_kana}</span>
                        {c.han_viet && (
                          <span className="rounded border border-slate-200 bg-white px-1.5 py-0.5 text-[10px] font-bold uppercase text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-amber-300">
                            {c.han_viet}
                          </span>
                        )}
                      </div>
                      <p className="mt-1 text-xs font-semibold text-slate-800 dark:text-slate-100">
                        {c.meaning_vi || c.meaning_en}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-1">
                      {c.audio_url && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            playQuickAudio(c.audio_url);
                          }}
                          className="rounded-lg p-1.5 text-[#1d6ae5] hover:bg-blue-50 dark:text-sky-400"
                          title="Nghe phát âm"
                        >
                          <Volume2 className="h-4 w-4" />
                        </button>
                      )}
                      <button
                        type="button"
                        disabled={isSaved}
                        onClick={(e) => {
                          e.stopPropagation();
                          void handleQuickSaveCard(c);
                        }}
                        className={`rounded-lg p-1.5 ${
                          isSaved
                            ? 'text-emerald-600'
                            : 'text-slate-400 hover:bg-blue-50 hover:text-[#1d6ae5]'
                        }`}
                        title={isSaved ? 'Đã lưu' : 'Lưu vào sổ tay'}
                      >
                        {isSaved ? (
                          <BookmarkCheck className="h-4 w-4" />
                        ) : (
                          <BookmarkPlus className="h-4 w-4" />
                        )}
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}

      {/* ==================== TAB 3: HÁN TỰ ==================== */}
      {activeTab === 'kanji' && (
        <section className="space-y-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-[15px] font-bold text-slate-900 dark:text-white">
                Tra cứu &amp; Học Hán tự JLPT
              </h2>
              <p className="text-xs text-slate-500">
                Bấm vào từng chữ Hán để xem âm Kun/On, bộ thủ và nét viết KanjiVG chi tiết.
              </p>
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void loadKanjiTab(kanjiQuery);
              }}
              className="flex items-center gap-2"
            >
              <input
                type="text"
                value={kanjiQuery}
                onChange={(e) => setKanjiQuery(e.target.value)}
                placeholder="Tìm Hán tự, Hán-Việt (vd: học, chuẩn, 日)..."
                className="w-60 rounded-xl border border-slate-200 bg-[#f4f7fa] px-3 py-1.5 text-xs focus:border-[#1d6ae5] focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800"
              />
              <button
                type="submit"
                className="rounded-xl bg-[#1d6ae5] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-[#1557c0]"
              >
                Tìm
              </button>
            </form>
          </div>

          {kanjiLoading ? (
            <div className="flex justify-center py-10 text-[#1d6ae5]">
              <Loader2 className="h-5 w-5 animate-spin" />
            </div>
          ) : kanjiList.length === 0 ? (
            <p className="py-10 text-center text-sm text-slate-500">
              Không tìm thấy chữ Hán khớp với từ khóa.
            </p>
          ) : (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5">
              {kanjiList.map((k) => (
                <button
                  key={k.id}
                  type="button"
                  onClick={() => selectKanji(k.literal)}
                  className="group flex flex-col items-center rounded-xl border border-slate-200/80 bg-[#f8fafc]/80 p-4 text-center transition hover:border-[#1d6ae5] hover:bg-white hover:shadow-xs dark:border-slate-800 dark:bg-slate-800/60"
                >
                  <span className="font-jp text-4xl font-bold text-[#1d6ae5] transition group-hover:scale-105 dark:text-sky-400">
                    {k.literal}
                  </span>
                  <span className="mt-2 rounded border border-slate-200 bg-white px-2 py-0.5 text-[10px] font-bold uppercase text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-amber-300">
                    {k.han_viet || 'Hán tự'}
                  </span>
                  <p className="mt-1.5 line-clamp-1 text-xs font-medium text-slate-600 dark:text-slate-300">
                    {k.meaning_vi || k.meaning_en}
                  </p>
                  <span className="mt-1 text-[10px] text-slate-400">
                    {k.stroke_count} nét · {k.jlpt_level || 'N3'}
                  </span>
                </button>
              ))}
            </div>
          )}
        </section>
      )}

      {/* ==================== TAB 4: NGỮ PHÁP ==================== */}
      {activeTab === 'grammar' && (
        <section className="space-y-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-[#1d6ae5]" />
              <h2 className="text-[15px] font-bold text-slate-900 dark:text-white">
                Kho Ngữ pháp JLPT N3
              </h2>
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void loadGrammarTab(grammarQuery);
              }}
              className="flex items-center gap-2"
            >
              <input
                type="text"
                value={grammarQuery}
                onChange={(e) => setGrammarQuery(e.target.value)}
                placeholder="Tìm mẫu ngữ pháp (vd: わけ, ように, うちに)..."
                className="w-60 rounded-xl border border-slate-200 bg-[#f4f7fa] px-3 py-1.5 text-xs focus:border-[#1d6ae5] focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800"
              />
              <button
                type="submit"
                className="rounded-xl bg-[#1d6ae5] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-[#1557c0]"
              >
                Tìm
              </button>
            </form>
          </div>

          {grammarLoading ? (
            <div className="flex justify-center py-10 text-[#1d6ae5]">
              <Loader2 className="h-5 w-5 animate-spin" />
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2">
              {grammarList.map((g) => (
                <div
                  key={g.id}
                  className="rounded-xl border border-slate-200/80 bg-[#f8fafc]/70 p-4 dark:border-slate-800 dark:bg-slate-800/50"
                >
                  <div className="flex items-center justify-between gap-2">
                    <RichJapaneseText
                      inline
                      enableWordClick
                      text={g.pattern_ja}
                      className="text-base font-bold text-[#1d6ae5] dark:text-sky-400"
                    />
                    <span className="rounded-full bg-blue-50 px-2 py-0.5 text-[10px] font-bold text-[#1d6ae5] dark:bg-sky-900/40 dark:text-sky-300">
                      {g.jlpt_level || 'N3'}
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs font-bold text-slate-900 dark:text-slate-100">
                    {g.meaning_vi}
                  </p>
                  {g.formation_rule && (
                    <div className="mt-2 rounded-lg bg-white px-2.5 py-1.5 text-[11px] text-slate-600 dark:bg-slate-900 dark:text-slate-300">
                      <RichJapaneseText inline text={g.formation_rule} enableWordClick />
                    </div>
                  )}
                  {g.examples?.[0] && (
                    <div className="mt-2 text-xs text-slate-600 dark:text-slate-300">
                      <RichJapaneseText enableWordClick text={`・${g.examples[0].ja}`} />
                      {g.examples[0].vi && (
                        <p className="mt-0.5 pl-3 text-[11px] text-slate-400">{g.examples[0].vi}</p>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* ==================== ADD CUSTOM WORD MODAL ==================== */}
      {addModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/45 p-4 backdrop-blur-[2px]"
          onClick={(e) => {
            if (e.target === e.currentTarget) setAddModalOpen(false);
          }}
        >
          <form
            onSubmit={handleCreateCustomWord}
            className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-5 shadow-2xl dark:border-slate-700 dark:bg-slate-900"
          >
            <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3 dark:border-slate-800">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Thêm từ mới vào Sổ tay
              </h3>
              <button
                type="button"
                onClick={() => setAddModalOpen(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">
                  Từ tiếng Nhật (Kanji / Kana) *
                </label>
                <input
                  type="text"
                  required
                  value={newWordJa}
                  onChange={(e) => setNewWordJa(e.target.value)}
                  placeholder="vd: 準備"
                  className="font-jp w-full rounded-xl border border-slate-200 bg-[#f4f7fa] px-3 py-2 text-sm focus:border-[#1d6ae5] focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">
                    Cách đọc (Kana)
                  </label>
                  <input
                    type="text"
                    value={newReading}
                    onChange={(e) => setNewReading(e.target.value)}
                    placeholder="vd: じゅんび"
                    className="font-jp w-full rounded-xl border border-slate-200 bg-[#f4f7fa] px-3 py-2 text-xs focus:border-[#1d6ae5] focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800"
                  />
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">
                    Âm Hán-Việt
                  </label>
                  <input
                    type="text"
                    value={newHanViet}
                    onChange={(e) => setNewHanViet(e.target.value)}
                    placeholder="vd: CHUẨN BỊ"
                    className="w-full rounded-xl border border-slate-200 bg-[#f4f7fa] px-3 py-2 text-xs focus:border-[#1d6ae5] focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">
                  Nghĩa tiếng Việt
                </label>
                <input
                  type="text"
                  value={newMeaningVi}
                  onChange={(e) => setNewMeaningVi(e.target.value)}
                  placeholder="vd: Sự chuẩn bị"
                  className="w-full rounded-xl border border-slate-200 bg-[#f4f7fa] px-3 py-2 text-xs focus:border-[#1d6ae5] focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800"
                />
              </div>
            </div>

            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setAddModalOpen(false)}
                className="rounded-xl border border-slate-200 px-3.5 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300"
              >
                Hủy
              </button>
              <button
                type="submit"
                disabled={savingWord || !newWordJa.trim()}
                className="rounded-xl bg-[#1d6ae5] px-4 py-2 text-xs font-bold text-white hover:bg-[#1557c0] disabled:opacity-50"
              >
                {savingWord ? 'Đang lưu...' : 'Lưu vào Sổ tay'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
