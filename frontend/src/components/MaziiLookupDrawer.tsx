import React, { useEffect, useMemo, useState } from 'react';
import {
  BookmarkCheck,
  BookmarkPlus,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Search,
  Volume2,
  X,
} from 'lucide-react';
import { api } from '../lib/api';
import { playQuickAudio } from '../lib/format';
import { useDictStore, type DictDrawerTab } from '../stores/dictStore';
import type {
  DictSearchResponse,
  KanjiDetailResponse,
  VocabEntry,
} from '../types/api';
import { KanjiStrokePlayer } from './KanjiStrokePlayer';
import { RichJapaneseText } from './RichJapaneseText';

const KANJI_CHAR_RE = /[\u3400-\u4dbf\u4e00-\u9faf]/g;

export const MaziiLookupDrawer: React.FC = () => {
  const {
    isOpen,
    query,
    activeTab,
    selectedKanjiLiteral,
    closeDrawer,
    setQuery,
    setActiveTab,
    selectKanji,
  } = useDictStore();

  const [inputVal, setInputVal] = useState(query);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<DictSearchResponse | null>(null);
  const [kanjiDetail, setKanjiDetail] = useState<KanjiDetailResponse | null>(null);
  const [kanjiLoading, setKanjiLoading] = useState(false);
  const [savedIds, setSavedIds] = useState<Record<number, boolean>>({});
  const [savingId, setSavingId] = useState<number | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    setInputVal(query);
  }, [query]);

  // Close modal on Escape
  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closeDrawer();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [isOpen, closeDrawer]);

  // Execute search whenever modal opens with a query or query changes
  useEffect(() => {
    if (!isOpen) return;
    const q = query.trim();
    if (!q) {
      setResult(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setErrorMsg(null);
    api
      .dictSearch(q, 'all', 25)
      .then((res) => {
        if (!cancelled) {
          setResult(res);
          // Auto-select single kanji detail if user searched a single Kanji in Kanji tab
          if (activeTab === 'kanji' && !selectedKanjiLiteral && res.kanji.length > 0) {
            selectKanji(res.kanji[0].literal);
          }
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setErrorMsg(err instanceof Error ? err.message : 'Lỗi tra cứu từ điển');
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [isOpen, query]);

  // Fetch Kanji detail when selectedKanjiLiteral changes
  useEffect(() => {
    if (!isOpen || !selectedKanjiLiteral) {
      setKanjiDetail(null);
      return;
    }
    let cancelled = false;
    setKanjiLoading(true);
    api
      .getKanjiDetail(selectedKanjiLiteral)
      .then((res) => {
        if (!cancelled) setKanjiDetail(res);
      })
      .catch(() => {
        if (!cancelled) setKanjiDetail(null);
      })
      .finally(() => {
        if (!cancelled) setKanjiLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [isOpen, selectedKanjiLiteral]);

  const combinedExamples = useMemo(() => {
    if (!result) return [];
    const list: { ja: string; vi: string; source: string; audioUrl?: string | null }[] = [];
    for (const v of result.vocab) {
      if (v.example_ja) {
        list.push({
          ja: v.example_ja,
          vi: v.example_vi || '',
          source: v.word_ja,
          audioUrl: v.audio_url,
        });
      }
    }
    for (const g of result.grammar) {
      for (const ex of g.examples ?? []) {
        if (ex.ja) {
          list.push({ ja: ex.ja, vi: ex.vi || '', source: g.pattern_ja });
        }
      }
    }
    return list;
  }, [result]);

  // Kanji carousel index for `< 1/5 >` header navigation (Screenshot 9)
  const kanjiList = result?.kanji ?? [];
  const activeKanjiIdx = useMemo(() => {
    if (!selectedKanjiLiteral || kanjiList.length === 0) return -1;
    return kanjiList.findIndex((k) => k.literal === selectedKanjiLiteral);
  }, [kanjiList, selectedKanjiLiteral]);

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = inputVal.trim();
    if (!cleaned) return;
    if (cleaned.length === 1 && KANJI_CHAR_RE.test(cleaned)) {
      selectKanji(cleaned);
    } else {
      selectKanji(null);
    }
    setQuery(cleaned);
  };

  const handleSaveVocab = async (v: VocabEntry) => {
    setSavingId(v.id);
    try {
      await api.saveFlashcard({
        vocab_id: v.id,
        word_ja: v.word_ja,
        reading_kana: v.reading_kana,
        han_viet: v.han_viet,
        meaning_vi: v.meaning_vi || v.meaning_en,
      });
      setSavedIds((prev) => ({ ...prev, [v.id]: true }));
    } catch {
      // ignore
    } finally {
      setSavingId(null);
    }
  };

  const vocabCount = result?.vocab.length ?? 0;
  const kanjiCount = result?.kanji.length ?? 0;
  const exampleCount = combinedExamples.length;
  const grammarCount = result?.grammar.length ?? 0;

  const tabs: { id: DictDrawerTab; label: string; count: number }[] = [
    { id: 'vocab', label: 'Từ vựng', count: vocabCount },
    { id: 'kanji', label: 'Hán tự', count: kanjiCount },
    { id: 'examples', label: 'Mẫu câu', count: exampleCount },
    { id: 'grammar', label: 'Ngữ pháp', count: grammarCount },
  ];

  const displayTitleTerm = selectedKanjiLiteral || result?.query || query.trim();

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/45 p-3 backdrop-blur-[2px] sm:p-5"
      onClick={(e) => {
        if (e.target === e.currentTarget) closeDrawer();
      }}
    >
      <div className="flex max-h-[88vh] w-full max-w-[780px] flex-col overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-2xl dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100">
        {/* Modal Top Header matching Screenshot 9: "Chi tiết từ 潔" + "< 1/5 > ×" */}
        <div className="flex items-center justify-between gap-3 border-b border-slate-100 px-6 py-3.5 dark:border-slate-800">
          <div className="flex min-w-0 items-center gap-2">
            <h2 className="text-[15px] font-bold text-slate-900 dark:text-white">
              Chi tiết từ
            </h2>
            {displayTitleTerm && (
              <span className="truncate font-jp text-[16px] font-extrabold text-[#1d6ae5] dark:text-sky-400">
                {displayTitleTerm}
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            {activeTab === 'kanji' && activeKanjiIdx >= 0 && kanjiList.length > 1 && (
              <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
                <button
                  type="button"
                  disabled={activeKanjiIdx <= 0}
                  onClick={() => selectKanji(kanjiList[activeKanjiIdx - 1].literal)}
                  className="flex h-7 w-7 items-center justify-center rounded-full border border-slate-200 bg-slate-50 text-slate-600 transition hover:bg-slate-100 disabled:opacity-35 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                  aria-label="Hán tự trước"
                >
                  <ChevronLeft className="h-4 w-4" />
                </button>
                <span className="tabular-nums">
                  {activeKanjiIdx + 1}/{kanjiList.length}
                </span>
                <button
                  type="button"
                  disabled={activeKanjiIdx >= kanjiList.length - 1}
                  onClick={() => selectKanji(kanjiList[activeKanjiIdx + 1].literal)}
                  className="flex h-7 w-7 items-center justify-center rounded-full border border-slate-200 bg-slate-50 text-slate-600 transition hover:bg-slate-100 disabled:opacity-35 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                  aria-label="Hán tự tiếp theo"
                >
                  <ChevronRight className="h-4 w-4" />
                </button>
              </div>
            )}
            <button
              type="button"
              onClick={closeDrawer}
              className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-white"
              aria-label="Đóng chi tiết từ"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        {/* Compact Search Bar + Segmented Pill Tabs */}
        <div className="space-y-3 border-b border-slate-100 px-6 py-3 dark:border-slate-800">
          <form onSubmit={handleSubmit} className="relative flex items-center">
            <Search className="pointer-events-none absolute left-3.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={inputVal}
              onChange={(e) => setInputVal(e.target.value)}
              placeholder="Tra Kanji, Kana, Romaji, Tiếng Việt hoặc âm Hán-Việt (vd: 準備, 潔, hy vọng)..."
              className="w-full rounded-xl border border-slate-200 bg-[#f4f7fa] py-2 pl-10 pr-24 text-sm text-slate-900 placeholder-slate-400 transition focus:border-[#1d6ae5] focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <button
              type="submit"
              className="absolute right-1.5 rounded-lg bg-[#1d6ae5] px-3.5 py-1.5 text-xs font-bold text-white transition hover:bg-[#1557c0]"
            >
              Tra từ
            </button>
          </form>

          <div className="flex flex-wrap items-center justify-between gap-2">
            {/* Mazii Segmented Pill Tabs matching Screenshot 9 */}
            <div className="inline-flex rounded-xl bg-[#f1f5f9] p-1 dark:bg-slate-800">
              {tabs.map((t) => {
                const active = activeTab === t.id;
                return (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => {
                      setActiveTab(t.id);
                      if (t.id === 'kanji' && !selectedKanjiLiteral && result?.kanji.length) {
                        selectKanji(result.kanji[0].literal);
                      } else if (t.id !== 'kanji') {
                        selectKanji(null);
                      }
                    }}
                    className={`flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition ${
                      active
                        ? 'bg-white text-slate-900 shadow-xs dark:bg-slate-900 dark:text-white'
                        : 'text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200'
                    }`}
                  >
                    <span>{t.label}</span>
                    {result && t.count > 0 && (
                      <span
                        className={`rounded-full px-1.5 text-[10px] font-bold ${
                          active
                            ? 'bg-blue-50 text-[#1d6ae5] dark:bg-sky-900/50 dark:text-sky-300'
                            : 'text-slate-400'
                        }`}
                      >
                        {t.count}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>

            {result && (
              <span className="text-[11px] text-slate-400">
                {result.latency_ms.toFixed(1)} ms
              </span>
            )}
          </div>
        </div>

        {/* Scrollable Modal Body */}
        <div className="flex-1 overflow-y-auto px-6 py-5">
          {loading && (
            <div className="flex items-center justify-center py-14 text-[#1d6ae5] dark:text-sky-400">
              <Loader2 className="mr-2 h-5 w-5 animate-spin" />
              <span className="text-sm font-semibold">Đang tra cứu từ điển...</span>
            </div>
          )}

          {errorMsg && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-xs font-semibold text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300">
              {errorMsg}
            </div>
          )}

          {/* Empty state when opened fresh */}
          {!loading && !(activeTab === 'kanji' && selectedKanjiLiteral) && !result && !query.trim() && (
            <div className="rounded-2xl border border-dashed border-slate-200 bg-[#f8fafc] p-10 text-center dark:border-slate-700 dark:bg-slate-800/40">
              <Search className="mx-auto mb-2.5 h-8 w-8 text-[#1d6ae5]" />
              <p className="text-sm font-bold text-slate-800 dark:text-slate-100">
                Từ điển Nhật - Việt &amp; Hán tự JLPT N3
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Nhập từ tiếng Nhật, Romaji, tiếng Việt hoặc âm Hán-Việt để xem chi tiết, thứ tự nét và ví dụ.
              </p>
              <div className="mt-4 flex flex-wrap justify-center gap-2">
                {['準備', '経験', '努力', '参加', 'わけ'].map((sample) => (
                  <button
                    key={sample}
                    type="button"
                    onClick={() => {
                      setInputVal(sample);
                      setQuery(sample);
                    }}
                    className="rounded-lg border border-slate-200 bg-white px-3 py-1 font-jp text-xs font-semibold text-slate-700 transition hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                  >
                    {sample}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* TAB: KANJI DETAIL (Matches Screenshot 9) */}
          {!loading && activeTab === 'kanji' && selectedKanjiLiteral && (
            <div className="space-y-4">
              {kanjiList.length > 1 && (
                <div className="flex flex-wrap items-center gap-1.5">
                  {kanjiList.map((k) => {
                    const isCurrent = k.literal === selectedKanjiLiteral;
                    return (
                      <button
                        key={k.id}
                        type="button"
                        onClick={() => selectKanji(k.literal)}
                        className={`rounded-lg border px-2.5 py-1 font-jp text-sm font-bold transition ${
                          isCurrent
                            ? 'border-[#1d6ae5] bg-blue-50 text-[#1d6ae5] dark:border-sky-400 dark:bg-sky-950/50 dark:text-sky-300'
                            : 'border-slate-200 bg-white text-slate-700 hover:border-slate-300 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300'
                        }`}
                      >
                        {k.literal}
                      </button>
                    );
                  })}
                </div>
              )}

              {kanjiLoading ? (
                <div className="flex items-center justify-center py-12 text-[#1d6ae5]">
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Đang tải nét viết KanjiVG...
                </div>
              ) : kanjiDetail ? (
                <KanjiStrokePlayer
                  kanji={kanjiDetail.kanji}
                  relatedVocab={kanjiDetail.related_vocab}
                  onSelectVocab={(word) => {
                    selectKanji(null);
                    setActiveTab('vocab');
                    setQuery(word);
                  }}
                />
              ) : (
                <div className="rounded-xl border border-slate-200 bg-[#f8fafc] p-6 text-center text-sm text-slate-500 dark:border-slate-700 dark:bg-slate-800">
                  Không tìm thấy chi tiết Hán tự cho &ldquo;{selectedKanjiLiteral}&rdquo;.
                </div>
              )}
            </div>
          )}

          {/* TAB: KANJI LIST (when no single literal selected) */}
          {!loading && activeTab === 'kanji' && !selectedKanjiLiteral && result && (
            <div>
              {result.kanji.length === 0 ? (
                <p className="py-10 text-center text-sm text-slate-500">
                  Không tìm thấy chữ Hán phù hợp.
                </p>
              ) : (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {result.kanji.map((k) => (
                    <button
                      key={k.id}
                      type="button"
                      onClick={() => selectKanji(k.literal)}
                      className="flex items-center gap-3.5 rounded-xl border border-slate-200/80 bg-[#f8fafc]/70 p-3.5 text-left transition hover:border-[#1d6ae5] hover:bg-white hover:shadow-xs dark:border-slate-700 dark:bg-slate-800/70"
                    >
                      <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl bg-blue-50 font-jp text-3xl font-bold text-[#1d6ae5] dark:bg-sky-900/40 dark:text-sky-300">
                        {k.literal}
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-1.5">
                          <span className="rounded bg-slate-200/70 px-1.5 py-0.5 text-[11px] font-bold uppercase text-slate-700 dark:bg-slate-700 dark:text-amber-300">
                            {k.han_viet || 'Hán tự'}
                          </span>
                          <span className="text-[11px] text-slate-400">
                            {k.stroke_count} nét · {k.jlpt_level || 'N3'}
                          </span>
                        </div>
                        <p className="mt-1 truncate text-sm font-semibold text-slate-900 dark:text-slate-100">
                          {k.meaning_vi || k.meaning_en}
                        </p>
                        <p className="truncate font-jp text-[11px] text-slate-500 dark:text-slate-400">
                          {[...(k.kunyomi ?? []), ...(k.onyomi ?? [])].slice(0, 3).join(' · ')}
                        </p>
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* TAB: VOCAB */}
          {!loading && activeTab === 'vocab' && result && (
            <div className="space-y-3.5">
              {result.vocab.length === 0 ? (
                <p className="py-10 text-center text-sm text-slate-500">
                  Không tìm thấy từ vựng phù hợp.
                </p>
              ) : (
                result.vocab.map((v) => {
                  const isSaved = v.is_user_saved || savedIds[v.id];
                  const kanjisInWord = Array.from(new Set(v.word_ja.match(KANJI_CHAR_RE) ?? []));
                  return (
                    <div
                      key={v.id}
                      className="rounded-xl border border-slate-200/80 bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.03)] dark:border-slate-700 dark:bg-slate-800/60"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <div className="flex flex-wrap items-baseline gap-2.5">
                            <span className="font-jp text-2xl font-bold text-[#1d6ae5] dark:text-sky-400">
                              {v.word_ja}
                            </span>
                            {v.reading_kana && (
                              <span className="font-jp text-sm text-slate-500 dark:text-slate-300">
                                {v.reading_kana}
                              </span>
                            )}
                            {v.romaji && (
                              <span className="text-xs text-slate-400">{v.romaji}</span>
                            )}
                          </div>
                          <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                            {v.han_viet && (
                              <span className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-bold uppercase text-slate-700 dark:border-slate-600 dark:bg-slate-800 dark:text-amber-300">
                                {v.han_viet}
                              </span>
                            )}
                            {v.jlpt_level && (
                              <span className="rounded bg-blue-50 px-2 py-0.5 text-[11px] font-bold text-[#1d6ae5] dark:bg-sky-900/40 dark:text-sky-300">
                                {v.jlpt_level}
                              </span>
                            )}
                            {v.pos_tags && (
                              <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-600 dark:bg-slate-700 dark:text-slate-300">
                                {v.pos_tags}
                              </span>
                            )}
                          </div>
                        </div>

                        <div className="flex shrink-0 items-center gap-1.5">
                          {v.audio_url && (
                            <button
                              type="button"
                              onClick={() => playQuickAudio(v.audio_url)}
                              className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 text-[#1d6ae5] transition hover:bg-blue-50 dark:border-slate-700 dark:text-sky-400 dark:hover:bg-slate-700"
                              title="Nghe phát âm"
                            >
                              <Volume2 className="h-4 w-4" />
                            </button>
                          )}
                          <button
                            type="button"
                            disabled={isSaved || savingId === v.id}
                            onClick={() => void handleSaveVocab(v)}
                            className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-bold transition ${
                              isSaved
                                ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300'
                                : 'bg-blue-50 text-[#1d6ae5] hover:bg-blue-100 dark:bg-sky-900/40 dark:text-sky-300'
                            }`}
                          >
                            {isSaved ? (
                              <>
                                <BookmarkCheck className="h-3.5 w-3.5" /> Đã lưu
                              </>
                            ) : (
                              <>
                                <BookmarkPlus className="h-3.5 w-3.5" /> Lưu sổ tay
                              </>
                            )}
                          </button>
                        </div>
                      </div>

                      <p className="mt-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
                        ◆ {v.meaning_vi || v.meaning_en}
                      </p>
                      {v.meaning_en && v.meaning_vi && (
                        <p className="mt-0.5 pl-4 text-xs text-slate-500 dark:text-slate-400">
                          {v.meaning_en}
                        </p>
                      )}

                      {/* Quick Kanji Breakdown Pills */}
                      {kanjisInWord.length > 0 && (
                        <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                          <span className="text-[11px] font-semibold text-slate-400">Hán tự:</span>
                          {kanjisInWord.map((ch) => (
                            <button
                              key={ch}
                              type="button"
                              onClick={() => selectKanji(ch)}
                              className="rounded-md border border-slate-200 bg-[#f8fafc] px-2 py-0.5 font-jp text-xs font-bold text-[#1d6ae5] transition hover:border-[#1d6ae5] hover:bg-blue-50 dark:border-slate-700 dark:bg-slate-800 dark:text-sky-300"
                            >
                              {ch}
                            </button>
                          ))}
                        </div>
                      )}

                      {v.example_ja && (
                        <div className="mt-3 rounded-xl bg-[#f4f7fa] p-3 text-xs dark:bg-slate-900/70">
                          <RichJapaneseText
                            text={v.example_ja}
                            className="font-medium text-slate-800 dark:text-slate-200"
                          />
                          {v.example_vi && (
                            <p className="mt-1 text-slate-500 dark:text-slate-400">
                              {v.example_vi}
                            </p>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          )}

          {/* TAB: EXAMPLES (Mẫu câu) */}
          {!loading && activeTab === 'examples' && result && (
            <div className="space-y-3">
              {combinedExamples.length === 0 ? (
                <p className="py-10 text-center text-sm text-slate-500">
                  Chưa có mẫu câu ví dụ cho từ này.
                </p>
              ) : (
                combinedExamples.map((ex, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-slate-200/80 bg-[#f8fafc]/70 p-4 dark:border-slate-700 dark:bg-slate-800/60"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <RichJapaneseText
                        text={ex.ja}
                        className="text-sm font-medium leading-relaxed text-slate-900 dark:text-white"
                      />
                      <span className="shrink-0 rounded-md bg-blue-50 px-2 py-0.5 font-jp text-[11px] font-bold text-[#1d6ae5] dark:bg-sky-900/40 dark:text-sky-300">
                        {ex.source}
                      </span>
                    </div>
                    {ex.vi && (
                      <p className="mt-1.5 text-xs text-slate-600 dark:text-slate-300">
                        {ex.vi}
                      </p>
                    )}
                  </div>
                ))
              )}
            </div>
          )}

          {/* TAB: GRAMMAR */}
          {!loading && activeTab === 'grammar' && result && (
            <div className="space-y-3.5">
              {result.grammar.length === 0 ? (
                <p className="py-10 text-center text-sm text-slate-500">
                  Không tìm thấy mẫu ngữ pháp phù hợp.
                </p>
              ) : (
                result.grammar.map((g) => (
                  <div
                    key={g.id}
                    className="rounded-xl border border-slate-200/80 bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.03)] dark:border-slate-700 dark:bg-slate-800/60"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <RichJapaneseText
                        inline
                        text={g.pattern_ja}
                        className="text-lg font-bold text-[#1d6ae5] dark:text-sky-400"
                      />
                      <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-[11px] font-bold text-[#1d6ae5] dark:bg-sky-900/40 dark:text-sky-300">
                        {g.jlpt_level || 'N3'}
                      </span>
                    </div>
                    {g.reading_kana && (
                      <RichJapaneseText
                        text={g.reading_kana}
                        className="mt-0.5 text-xs text-slate-500 dark:text-slate-400"
                      />
                    )}
                    <p className="mt-2 text-sm font-semibold text-slate-900 dark:text-slate-100">
                      ◆ {g.meaning_vi}
                    </p>
                    {g.formation_rule && (
                      <div className="mt-2 rounded-lg bg-[#f4f7fa] px-3 py-2 text-xs text-slate-700 dark:bg-slate-900 dark:text-slate-300">
                        <span className="font-bold text-[#1d6ae5] dark:text-sky-400">
                          Cấu trúc:{' '}
                        </span>
                        <RichJapaneseText inline text={g.formation_rule} />
                      </div>
                    )}
                    {g.explanation_vi && (
                      <RichJapaneseText
                        mixedViJa
                        text={g.explanation_vi}
                        className="mt-2 text-xs leading-relaxed text-slate-600 dark:text-slate-300"
                      />
                    )}
                    {g.examples?.length > 0 && (
                      <div className="mt-3 space-y-1.5 border-t border-slate-100 pt-2.5 dark:border-slate-700">
                        {g.examples.map((ex, idx) => (
                          <div key={idx} className="text-xs">
                            <RichJapaneseText
                              text={`・${ex.ja}`}
                              className="font-medium text-slate-800 dark:text-slate-200"
                            />
                            <p className="pl-3 text-slate-500 dark:text-slate-400">{ex.vi}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
