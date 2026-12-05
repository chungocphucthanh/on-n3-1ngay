import React, { useCallback, useEffect, useState } from 'react';
import {
  Check,
  CheckCircle2,
  HelpCircle,
  Loader2,
  Play,
  RotateCcw,
  Search,
  Settings,
  Shuffle,
  Volume2,
  X,
} from 'lucide-react';
import { api } from '../lib/api';
import { formatUserCategoryTag, playQuickAudio } from '../lib/format';
import { useDictStore } from '../stores/dictStore';
import type { Flashcard, MasteryBucketKey } from '../types/api';
import { RichJapaneseText } from './RichJapaneseText';

export interface FlashcardLaunchConfig {
  title?: string;
  category?: string;
  savedOnly?: boolean;
  dueOnly?: boolean;
  mastery?: MasteryBucketKey;
  initialCards?: Flashcard[];
}

interface FlashcardStudyViewProps {
  config: FlashcardLaunchConfig;
  onExit: () => void;
}

const SINGLE_KANJI_RE = /^[\u3400-\u4dbf\u4e00-\u9faf]$/;

export const FlashcardStudyView: React.FC<FlashcardStudyViewProps> = ({
  config,
  onExit,
}) => {
  const { openDrawer, selectKanji } = useDictStore();

  const [cards, setCards] = useState<Flashcard[]>(config.initialCards ?? []);
  const [loading, setLoading] = useState(!config.initialCards?.length);
  const [idx, setIdx] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [history, setHistory] = useState<number[]>([]);
  const [sessionStats, setSessionStats] = useState({ forgot: 0, fuzzy: 0, known: 0 });
  const [finished, setFinished] = useState(false);

  // Study preferences
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [autoAudio, setAutoAudio] = useState(false);
  const [showFrontHints, setShowFrontHints] = useState(true);
  const [dueOnly, setDueOnly] = useState(Boolean(config.dueOnly));

  const fetchCards = useCallback(
    async (forceDueOnly = dueOnly) => {
      setLoading(true);
      setFinished(false);
      setIdx(0);
      setFlipped(false);
      setHistory([]);
      setSessionStats({ forgot: 0, fuzzy: 0, known: 0 });
      try {
        const res = await api.getFlashcards({
          category: config.category,
          saved_only: config.savedOnly || undefined,
          due_only: forceDueOnly || undefined,
          mastery: config.mastery,
          limit: 60,
        });
        let loaded = res.cards;
        // Client-side fallback filter if backend ignored `mastery`
        if (config.mastery && loaded.length > 0) {
          const filtered = loaded.filter((c) => {
            if (config.mastery === 'unlearned') return c.srs_repetitions === 0;
            if (config.mastery === 'fuzzy') return c.srs_repetitions === 1;
            if (config.mastery === 'familiar') return c.srs_repetitions === 2;
            return c.srs_repetitions >= 3;
          });
          if (filtered.length > 0 || res.total === 0) {
            loaded = filtered;
          }
        }
        setCards(loaded);
      } catch {
        setCards([]);
      } finally {
        setLoading(false);
      }
    },
    [config.category, config.savedOnly, config.mastery, dueOnly],
  );

  useEffect(() => {
    if (config.initialCards && config.initialCards.length > 0) {
      setCards(config.initialCards);
      setLoading(false);
      return;
    }
    void fetchCards(dueOnly);
  }, [config.initialCards, dueOnly, fetchCards]);

  const currentCard = cards[idx] ?? null;

  // Auto-play audio when changing cards if enabled
  useEffect(() => {
    if (autoAudio && currentCard?.audio_url && !finished) {
      playQuickAudio(currentCard.audio_url);
    }
  }, [autoAudio, currentCard?.id, currentCard?.audio_url, finished]);

  const handleShuffle = () => {
    if (cards.length <= 1) return;
    setCards((prev) => {
      const next = [...prev];
      for (let i = next.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [next[i], next[j]] = [next[j], next[i]];
      }
      return next;
    });
    setIdx(0);
    setFlipped(false);
    setHistory([]);
    setFinished(false);
  };

  const handleUndo = useCallback(() => {
    if (history.length === 0) return;
    const prevIdx = history[history.length - 1];
    setHistory((h) => h.slice(0, -1));
    setIdx(prevIdx);
    setFlipped(false);
    setFinished(false);
  }, [history]);

  const handleRate = useCallback(
    async (quality: 1 | 3 | 5) => {
      if (!currentCard || finished) return;
      const bucketKey = quality === 1 ? 'forgot' : quality === 3 ? 'fuzzy' : 'known';
      setSessionStats((s) => ({ ...s, [bucketKey]: s[bucketKey] + 1 }));
      setHistory((h) => [...h, idx]);

      // Optimistic move to next card while persisting SRS rating
      if (idx < cards.length - 1) {
        setIdx((i) => i + 1);
        setFlipped(false);
      } else {
        setFinished(true);
      }

      try {
        await api.reviewFlashcard(currentCard.id, quality);
      } catch {
        // non-blocking
      }
    },
    [currentCard, finished, idx, cards.length],
  );

  const handleLookupCurrent = useCallback(() => {
    if (!currentCard) return;
    const word = currentCard.word_ja.trim();
    if (SINGLE_KANJI_RE.test(word)) {
      selectKanji(word);
    } else {
      openDrawer({ query: word, tab: 'vocab', kanjiLiteral: null });
    }
  }, [currentCard, openDrawer, selectKanji]);

  // Keyboard shortcuts
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (useDictStore.getState().isOpen) return;

      if (e.key === 'Escape') {
        if (settingsOpen) {
          setSettingsOpen(false);
        } else {
          onExit();
        }
      } else if (e.key === ' ' || e.key === 'Enter') {
        e.preventDefault();
        if (!finished && currentCard) setFlipped((f) => !f);
      } else if (e.key === 'ArrowLeft' || e.key === 'Backspace') {
        e.preventDefault();
        handleUndo();
      } else if (e.key === '1') {
        e.preventDefault();
        void handleRate(1);
      } else if (e.key === '2') {
        e.preventDefault();
        void handleRate(3);
      } else if (e.key === '3' || e.key === '4') {
        e.preventDefault();
        void handleRate(5);
      } else if (e.key.toLowerCase() === 'a' && currentCard?.audio_url) {
        playQuickAudio(currentCard.audio_url);
      } else if (e.key.toLowerCase() === 'd') {
        handleLookupCurrent();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [
    currentCard,
    finished,
    handleLookupCurrent,
    handleRate,
    handleUndo,
    onExit,
    settingsOpen,
  ]);

  const progressPct =
    cards.length > 0
      ? finished
        ? 100
        : Math.round(((idx + 1) / cards.length) * 100)
      : 0;

  return (
    <div className="flex min-h-screen flex-col bg-[#eef2f6] dark:bg-[#0b1120]">
      {/* Top White Bar matching Screenshot 2 */}
      <header className="sticky top-0 z-30 bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)] dark:bg-slate-900">
        <div className="flex h-14 items-center justify-between px-4 sm:px-6">
          {/* Left Exit Button */}
          <button
            type="button"
            onClick={onExit}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200/80 bg-[#f4f7fa] px-3.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-200/70 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            <X className="h-3.5 w-3.5" />
            <span>Thoát</span>
          </button>

          {/* Center Title: FlashCard - X/Y */}
          <div className="flex items-center gap-1.5 text-sm">
            <span className="font-extrabold text-[#1d6ae5] dark:text-sky-400">FlashCard</span>
            <span className="font-bold text-slate-700 tabular-nums dark:text-slate-200">
              - {cards.length > 0 ? `${Math.min(idx + 1, cards.length)}/${cards.length}` : '0/0'}
            </span>
            {config.title && (
              <span className="hidden rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-500 sm:inline-block dark:bg-slate-800 dark:text-slate-400">
                {config.title}
              </span>
            )}
          </div>

          {/* Right Settings */}
          <div className="relative flex items-center gap-2">
            <button
              type="button"
              onClick={() => setSettingsOpen((o) => !o)}
              className={`flex h-9 w-9 items-center justify-center rounded-lg border transition ${
                settingsOpen
                  ? 'border-[#1d6ae5] bg-blue-50 text-[#1d6ae5] dark:border-sky-400 dark:bg-sky-950/50 dark:text-sky-300'
                  : 'border-slate-200/80 bg-[#f4f7fa] text-slate-600 hover:bg-slate-200/70 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300'
              }`}
              title="Cài đặt FlashCard"
              aria-label="Cài đặt FlashCard"
            >
              <Settings className="h-4 w-4" />
            </button>

            {settingsOpen && (
              <div className="absolute right-0 top-11 z-40 w-64 rounded-2xl border border-slate-200 bg-white p-4 shadow-xl dark:border-slate-700 dark:bg-slate-900">
                <p className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-400">
                  Tùy chọn học thẻ
                </p>
                <div className="space-y-3 text-xs">
                  <label className="flex cursor-pointer items-center justify-between gap-2">
                    <span className="font-medium text-slate-700 dark:text-slate-200">
                      Hiện Hán-Việt &amp; Kana mặt trước
                    </span>
                    <input
                      type="checkbox"
                      checked={showFrontHints}
                      onChange={(e) => setShowFrontHints(e.target.checked)}
                      className="h-4 w-4 accent-[#1d6ae5]"
                    />
                  </label>
                  <label className="flex cursor-pointer items-center justify-between gap-2">
                    <span className="font-medium text-slate-700 dark:text-slate-200">
                      Tự động phát âm
                    </span>
                    <input
                      type="checkbox"
                      checked={autoAudio}
                      onChange={(e) => setAutoAudio(e.target.checked)}
                      className="h-4 w-4 accent-[#1d6ae5]"
                    />
                  </label>
                  <label className="flex cursor-pointer items-center justify-between gap-2">
                    <span className="font-medium text-slate-700 dark:text-slate-200">
                      Chỉ ôn thẻ đến hạn SRS
                    </span>
                    <input
                      type="checkbox"
                      checked={dueOnly}
                      onChange={(e) => setDueOnly(e.target.checked)}
                      className="h-4 w-4 accent-[#1d6ae5]"
                    />
                  </label>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Thin Royal-Blue Progress Bar matching Screenshot 2 */}
        <div className="h-[3px] w-full bg-slate-200/80 dark:bg-slate-800">
          <div
            className="h-full bg-[#1d6ae5] transition-all duration-300 dark:bg-sky-400"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </header>

      {/* Main Centered Study Area */}
      <div className="flex flex-1 flex-col items-center justify-center px-4 py-8">
        {loading ? (
          <div className="flex items-center gap-2 text-sm font-semibold text-[#1d6ae5]">
            <Loader2 className="h-5 w-5 animate-spin" />
            <span>Đang chuẩn bị bộ thẻ FlashCard...</span>
          </div>
        ) : cards.length === 0 ? (
          <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <p className="text-base font-bold text-slate-900 dark:text-white">
              Không có thẻ nào trong bộ lọc này
            </p>
            <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">
              Thử tắt chế độ &ldquo;Chỉ ôn thẻ đến hạn&rdquo; hoặc chọn một sổ tay khác.
            </p>
            <div className="mt-5 flex justify-center gap-2">
              {dueOnly && (
                <button
                  type="button"
                  onClick={() => setDueOnly(false)}
                  className="rounded-xl bg-[#1d6ae5] px-4 py-2 text-xs font-bold text-white hover:bg-[#1557c0]"
                >
                  Học tất cả thẻ
                </button>
              )}
              <button
                type="button"
                onClick={onExit}
                className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200"
              >
                Quay lại Học tập
              </button>
            </div>
          </div>
        ) : finished ? (
          <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 text-center shadow-md dark:border-slate-800 dark:bg-slate-900">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-emerald-50 text-emerald-600 dark:bg-emerald-950/50 dark:text-emerald-400">
              <CheckCircle2 className="h-8 w-8" />
            </div>
            <h2 className="mt-4 text-xl font-extrabold text-slate-900 dark:text-white">
              Hoàn thành phiên FlashCard!
            </h2>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Lịch ôn tập SM-2 đã được cập nhật cho toàn bộ {cards.length} thẻ.
            </p>

            <div className="mt-5 grid grid-cols-3 gap-2.5">
              <div className="rounded-xl bg-rose-50 p-3 dark:bg-rose-950/40">
                <p className="text-[11px] font-semibold text-rose-600 dark:text-rose-300">Chưa thuộc</p>
                <p className="mt-0.5 text-xl font-black text-rose-700 dark:text-rose-200">
                  {sessionStats.forgot}
                </p>
              </div>
              <div className="rounded-xl bg-amber-50 p-3 dark:bg-amber-950/40">
                <p className="text-[11px] font-semibold text-amber-600 dark:text-amber-300">Lơ mơ</p>
                <p className="mt-0.5 text-xl font-black text-amber-700 dark:text-amber-200">
                  {sessionStats.fuzzy}
                </p>
              </div>
              <div className="rounded-xl bg-emerald-50 p-3 dark:bg-emerald-950/40">
                <p className="text-[11px] font-semibold text-emerald-600 dark:text-emerald-300">Đã thuộc</p>
                <p className="mt-0.5 text-xl font-black text-emerald-700 dark:text-emerald-200">
                  {sessionStats.known}
                </p>
              </div>
            </div>

            <div className="mt-6 flex items-center justify-center gap-2.5">
              <button
                type="button"
                onClick={handleShuffle}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs font-bold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              >
                Học lại (Xáo trộn)
              </button>
              <button
                type="button"
                onClick={onExit}
                className="rounded-xl bg-[#1d6ae5] px-5 py-2.5 text-xs font-bold text-white shadow-xs hover:bg-[#1557c0]"
              >
                Về Sổ tay
              </button>
            </div>
          </div>
        ) : (
          currentCard && (
            <div className="flex w-full max-w-[440px] flex-col items-center">
              {/* Centered Utility Row directly above card matching Screenshot 2 */}
              <div className="mb-4 flex w-full items-center justify-between">
                <button
                  type="button"
                  onClick={handleLookupCurrent}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200/80 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                >
                  <Search className="h-3.5 w-3.5" />
                  <span>Tra cứu từ</span>
                </button>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleShuffle}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200/80 bg-white text-slate-700 shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                    title="Xáo trộn thứ tự thẻ"
                    aria-label="Xáo trộn thẻ"
                  >
                    <Shuffle className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      if (currentCard.audio_url) {
                        playQuickAudio(currentCard.audio_url);
                      } else {
                        setAutoAudio((v) => !v);
                      }
                    }}
                    className={`flex h-8 w-8 items-center justify-center rounded-lg border shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition ${
                      autoAudio
                        ? 'border-[#1d6ae5] bg-blue-50 text-[#1d6ae5] dark:border-sky-400 dark:bg-sky-950/50 dark:text-sky-300'
                        : 'border-slate-200/80 bg-white text-slate-700 hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200'
                    }`}
                    title={currentCard.audio_url ? 'Phát âm từ vựng (A)' : 'Bật/tắt tự động phát âm'}
                    aria-label="Phát âm"
                  >
                    {currentCard.audio_url ? (
                      <Volume2 className="h-3.5 w-3.5" />
                    ) : (
                      <Play className="h-3.5 w-3.5 fill-current" />
                    )}
                  </button>
                </div>
              </div>

              {/* Iconic Tall Centered Mazii Royal-Blue Patterned Border Card (Screenshot 2) */}
              <div className="mazii-flashcard-frame w-full rounded-[22px] p-[11px] shadow-[0_14px_34px_rgba(29,106,229,0.2)]">
                <div
                  role="button"
                  tabIndex={0}
                  onClick={() => setFlipped((f) => !f)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      setFlipped((f) => !f);
                    }
                  }}
                  className="relative flex min-h-[430px] w-full cursor-pointer flex-col items-center justify-center rounded-[13px] bg-white px-7 py-8 text-center transition-all select-none dark:bg-slate-900"
                >
                  {!flipped ? (
                    <>
                      {/* Front Face matching Screenshot 2 */}
                      <div className="font-jp text-4xl font-bold leading-snug text-[#1565c0] sm:text-[46px] dark:text-sky-400">
                        {currentCard.word_ja}
                      </div>

                      {showFrontHints && (
                        <div className="mt-4 flex flex-col items-center gap-2">
                          {currentCard.han_viet && (
                            <span className="mazii-bracket text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-amber-300">
                              {currentCard.han_viet}
                            </span>
                          )}
                          {currentCard.reading_kana &&
                            currentCard.reading_kana !== currentCard.word_ja && (
                              <span className="mazii-bracket font-jp text-[15px] font-medium text-slate-600 dark:text-slate-300">
                                {currentCard.reading_kana}
                              </span>
                            )}
                        </div>
                      )}

                      {currentCard.audio_url && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            playQuickAudio(currentCard.audio_url);
                          }}
                          className="mt-6 inline-flex items-center gap-1.5 rounded-full bg-blue-50 px-3.5 py-1.5 text-xs font-bold text-[#1d6ae5] transition hover:bg-blue-100 dark:bg-sky-900/40 dark:text-sky-300"
                        >
                          <Volume2 className="h-3.5 w-3.5" />
                          <span>Nghe phát âm</span>
                        </button>
                      )}

                      <p className="absolute bottom-5 text-[11px] font-medium text-slate-400">
                        Chạm vào thẻ hoặc nhấn Space để xem nghĩa
                      </p>
                    </>
                  ) : (
                    <>
                      {/* Back Face */}
                      <div className="flex w-full flex-col items-center">
                        <div className="flex flex-wrap items-center justify-center gap-2">
                          <span className="font-jp text-2xl font-bold text-[#1d6ae5] dark:text-sky-400">
                            {currentCard.word_ja}
                          </span>
                          {currentCard.reading_kana && (
                            <span className="font-jp text-sm text-slate-500 dark:text-slate-400">
                              [{currentCard.reading_kana}]
                            </span>
                          )}
                          {currentCard.audio_url && (
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation();
                                playQuickAudio(currentCard.audio_url);
                              }}
                              className="rounded-full p-1.5 text-[#1d6ae5] hover:bg-blue-50 dark:text-sky-400"
                              title="Nghe phát âm"
                            >
                              <Volume2 className="h-4 w-4" />
                            </button>
                          )}
                        </div>

                        {currentCard.han_viet && (
                          <span className="mt-1.5 rounded border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-bold uppercase text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-amber-300">
                            {currentCard.han_viet}
                          </span>
                        )}

                        <div className="my-5 w-full border-t border-slate-100 pt-5 dark:border-slate-800">
                          <p className="text-xl font-extrabold leading-snug text-slate-900 dark:text-white">
                            {currentCard.meaning_vi || currentCard.meaning_en || '—'}
                          </p>
                          {currentCard.meaning_en && currentCard.meaning_vi && (
                            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                              {currentCard.meaning_en}
                            </p>
                          )}
                        </div>

                        {currentCard.example_ja && (
                          <div
                            onClick={(e) => e.stopPropagation()}
                            className="w-full rounded-xl bg-[#f4f7fa] p-3.5 text-left text-xs dark:bg-slate-800/80"
                          >
                            <div className="flex items-start justify-between gap-2">
                              <RichJapaneseText
                                enableWordClick
                                text={currentCard.example_ja}
                                className="font-medium leading-relaxed text-slate-800 dark:text-slate-200"
                              />
                              {currentCard.example_audio_url && (
                                <button
                                  type="button"
                                  onClick={() => playQuickAudio(currentCard.example_audio_url)}
                                  className="shrink-0 rounded p-1 text-[#1d6ae5] hover:bg-blue-100/60 dark:text-sky-400"
                                  title="Nghe ví dụ"
                                >
                                  <Volume2 className="h-3.5 w-3.5" />
                                </button>
                              )}
                            </div>
                            {currentCard.example_vi && (
                              <p className="mt-1.5 text-slate-500 dark:text-slate-400">
                                {currentCard.example_vi}
                              </p>
                            )}
                          </div>
                        )}

                        <p className="mt-4 text-[11px] font-medium text-slate-400">
                          {formatUserCategoryTag(currentCard.category_tags)
                            ? `${formatUserCategoryTag(currentCard.category_tags)} · `
                            : ''}
                          SRS: Lặp {currentCard.srs_repetitions} · Chu kỳ {currentCard.srs_interval_days} ngày
                        </p>
                      </div>
                    </>
                  )}

                  {/* Bottom-right Mazii watermark square (Screenshot 2) */}
                  <span className="pointer-events-none absolute bottom-3 right-3 rounded-md bg-blue-50/90 px-1.5 py-0.5 text-[9px] font-black tracking-tight text-[#1d6ae5]/55 dark:bg-sky-900/30 dark:text-sky-400/50">
                    mazii
                  </span>
                </div>
              </div>

              {/* Bottom 4 Circular Shadow Control Buttons matching Screenshot 2 */}
              <div className="mt-7 flex items-center justify-center gap-4">
                <button
                  type="button"
                  disabled={history.length === 0}
                  onClick={handleUndo}
                  title="Quay lại thẻ trước (←)"
                  aria-label="Hoàn tác"
                  className="flex h-12 w-12 items-center justify-center rounded-full border border-slate-100 bg-white text-slate-500 shadow-[0_4px_14px_rgba(15,23,42,0.08)] transition hover:scale-105 hover:text-slate-800 disabled:opacity-40 disabled:hover:scale-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                >
                  <RotateCcw className="h-5 w-5" />
                </button>

                <button
                  type="button"
                  onClick={() => void handleRate(1)}
                  title="Chưa thuộc / Quên (Phím 1)"
                  aria-label="Chưa thuộc"
                  className="flex h-12 w-12 items-center justify-center rounded-full border border-slate-100 bg-white text-[#dc2626] shadow-[0_4px_14px_rgba(15,23,42,0.08)] transition hover:scale-105 hover:bg-rose-50 dark:border-slate-700 dark:bg-slate-800 dark:hover:bg-rose-950/60"
                >
                  <X className="h-6 w-6 stroke-[2.8]" />
                </button>

                <button
                  type="button"
                  onClick={() => void handleRate(3)}
                  title="Thuộc lơ mơ / Khó (Phím 2)"
                  aria-label="Thuộc lơ mơ"
                  className="flex h-12 w-12 items-center justify-center rounded-full border border-slate-100 bg-white text-[#f59e0b] shadow-[0_4px_14px_rgba(15,23,42,0.08)] transition hover:scale-105 hover:bg-amber-50 dark:border-slate-700 dark:bg-slate-800 dark:hover:bg-amber-950/60"
                >
                  <HelpCircle className="h-6 w-6 stroke-[2.5]" />
                </button>

                <button
                  type="button"
                  onClick={() => void handleRate(5)}
                  title="Đã thuộc / Tốt (Phím 3)"
                  aria-label="Đã thuộc"
                  className="flex h-12 w-12 items-center justify-center rounded-full border border-slate-100 bg-white text-[#16a34a] shadow-[0_4px_14px_rgba(15,23,42,0.08)] transition hover:scale-105 hover:bg-emerald-50 dark:border-slate-700 dark:bg-slate-800 dark:hover:bg-emerald-950/60"
                >
                  <Check className="h-6 w-6 stroke-[2.8]" />
                </button>
              </div>

              <p className="mt-4 text-center text-[11px] text-slate-400">
                Phím tắt: <span className="font-semibold">Space</span> lật thẻ ·{' '}
                <span className="font-semibold">1</span> chưa thuộc ·{' '}
                <span className="font-semibold">2</span> lơ mơ ·{' '}
                <span className="font-semibold">3</span> đã thuộc ·{' '}
                <span className="font-semibold">←</span> quay lại
              </p>
            </div>
          )
        )}
      </div>
    </div>
  );
};
