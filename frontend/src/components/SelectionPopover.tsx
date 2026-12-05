import React, { useEffect, useRef, useState } from 'react';
import {
  BookmarkCheck,
  BookmarkPlus,
  Loader2,
  Sparkles,
  Volume2,
  X,
} from 'lucide-react';
import { api } from '../lib/api';
import { playQuickAudio } from '../lib/format';
import { useDictStore } from '../stores/dictStore';
import type { AnalyzeSelectionResponse, VocabEntry } from '../types/api';
import { RichJapaneseText } from './RichJapaneseText';

interface SelectionPopoverProps {
  disabled?: boolean;
}

const HAS_JAPANESE_REGEX = /[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9faf]/;

export const SelectionPopover: React.FC<SelectionPopoverProps> = ({
  disabled = false,
}) => {
  const { openDrawer, selectKanji } = useDictStore();
  const popoverRef = useRef<HTMLDivElement | null>(null);

  const [visible, setVisible] = useState(false);
  const [pos, setPos] = useState<{ top: number; left: number }>({ top: 0, left: 0 });
  const [selectedText, setSelectedText] = useState('');
  const [loading, setLoading] = useState(false);
  const [analysis, setAnalysis] = useState<AnalyzeSelectionResponse | null>(null);
  const [savedKeys, setSavedKeys] = useState<Record<string, boolean>>({});
  const [savingKey, setSavingKey] = useState<string | null>(null);

  useEffect(() => {
    if (disabled) {
      setVisible(false);
      setAnalysis(null);
      return;
    }

    const handleMouseUp = (e: MouseEvent) => {
      // Ignore clicks inside the popover itself
      if (popoverRef.current && popoverRef.current.contains(e.target as Node)) {
        return;
      }

      const targetEl = e.target as HTMLElement | null;
      if (
        targetEl &&
        (targetEl.closest('input') ||
          targetEl.closest('textarea') ||
          targetEl.closest('[data-no-popover="true"]'))
      ) {
        return;
      }

      window.setTimeout(() => {
        const sel = window.getSelection();
        const text = sel?.toString().trim() ?? '';
        if (!text || text.length > 80 || !HAS_JAPANESE_REGEX.test(text)) {
          return;
        }
        if (!sel || sel.rangeCount === 0) return;
        const rect = sel.getRangeAt(0).getBoundingClientRect();
        if (rect.width === 0 && rect.height === 0) return;

        const cardWidth = 360;
        const left = Math.min(
          Math.max(12, rect.left + rect.width / 2 - cardWidth / 2),
          window.innerWidth - cardWidth - 12,
        );
        const preferBelow = rect.bottom + 10;
        const top =
          preferBelow + 320 > window.innerHeight
            ? Math.max(12, rect.top - 310)
            : preferBelow;

        setPos({ top, left });
        setSelectedText(text);
        setVisible(true);
        setLoading(true);
        setAnalysis(null);

        api
          .analyzeSelection(text)
          .then((res) => {
            setAnalysis(res);
          })
          .catch(() => {
            setAnalysis(null);
          })
          .finally(() => {
            setLoading(false);
          });
      }, 10);
    };

    const handleMouseDown = (e: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        setVisible(false);
      }
    };

    document.addEventListener('mouseup', handleMouseUp);
    document.addEventListener('mousedown', handleMouseDown);
    return () => {
      document.removeEventListener('mouseup', handleMouseUp);
      document.removeEventListener('mousedown', handleMouseDown);
    };
  }, [disabled]);

  if (disabled || !visible) return null;

  const handleSaveVocab = async (v: VocabEntry) => {
    const key = `v-${v.id}`;
    setSavingKey(key);
    try {
      await api.saveFlashcard({
        vocab_id: v.id,
        word_ja: v.word_ja,
        reading_kana: v.reading_kana,
        han_viet: v.han_viet,
        meaning_vi: v.meaning_vi || v.meaning_en,
      });
      setSavedKeys((prev) => ({ ...prev, [key]: true }));
    } catch {
      // ignore
    } finally {
      setSavingKey(null);
    }
  };

  const handleSaveRawSelection = async () => {
    const firstToken = analysis?.tokens?.[0];
    const key = `raw-${selectedText}`;
    setSavingKey(key);
    try {
      await api.saveFlashcard({
        vocab_id: null,
        word_ja: firstToken?.lemma || selectedText,
        reading_kana: firstToken?.reading_kana || '',
        han_viet: '',
        meaning_vi: '',
      });
      setSavedKeys((prev) => ({ ...prev, [key]: true }));
    } catch {
      // ignore
    } finally {
      setSavingKey(null);
    }
  };

  return (
    <div
      ref={popoverRef}
      style={{ top: pos.top, left: pos.left }}
      className="fixed z-40 w-[360px] max-w-[calc(100vw-24px)] rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-slate-700 dark:bg-slate-900"
    >
      {/* Header */}
      <div className="flex items-center justify-between rounded-t-2xl bg-[#1d6ae5] px-3.5 py-2.5 text-white dark:bg-slate-800">
        <div className="flex min-w-0 items-center gap-2">
          <Sparkles className="h-3.5 w-3.5 shrink-0 text-amber-300" />
          <RichJapaneseText inline text={selectedText} className="truncate text-sm font-bold" />
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => {
              setVisible(false);
              openDrawer({ query: selectedText, tab: 'vocab', kanjiLiteral: null });
            }}
            className="rounded px-2 py-0.5 text-[11px] font-semibold bg-white/20 hover:bg-white/30"
          >
            Mở từ điển
          </button>
          <button
            type="button"
            onClick={() => setVisible(false)}
            className="rounded p-0.5 text-white/80 hover:text-white"
            aria-label="Đóng"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="max-h-72 space-y-3 overflow-y-auto p-3 text-xs">
        {loading && (
          <div className="flex items-center justify-center py-6 text-sky-600 dark:text-sky-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Đang tách từ &amp; phân tích...
          </div>
        )}

        {!loading && analysis && (
          <>
            {/* Morphological Tokens */}
            {analysis.tokens.length > 0 && (
              <div>
                <p className="mb-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  Phân tích hình thái (Lemma)
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {analysis.tokens.map((t, idx) => (
                    <button
                      key={`${t.surface}-${idx}`}
                      type="button"
                      onClick={() => {
                        setVisible(false);
                        openDrawer({ query: t.lemma || t.surface, tab: 'vocab', kanjiLiteral: null });
                      }}
                      className="rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-left hover:border-sky-400 dark:border-slate-700 dark:bg-slate-800"
                    >
                      <span className="font-bold text-slate-900 dark:text-white">
                        <RichJapaneseText inline text={t.surface} />
                      </span>
                      {t.lemma && t.lemma !== t.surface && (
                        <span className="ml-1 text-[10px] text-[#1E64D8] dark:text-sky-400">
                          → <RichJapaneseText inline text={t.lemma} />
                        </span>
                      )}
                      {t.reading_kana && (
                        <span className="block font-jp text-[10px] text-slate-500">
                          {t.reading_kana} · {t.pos}
                        </span>
                      )}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Vocab Matches */}
            {analysis.vocab_matches.length > 0 ? (
              <div className="space-y-2">
                {analysis.vocab_matches.slice(0, 3).map((v) => {
                  const key = `v-${v.id}`;
                  const isSaved = v.is_user_saved || savedKeys[key];
                  return (
                    <div
                      key={v.id}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 p-2.5 dark:border-slate-700 dark:bg-slate-800/70"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="flex flex-wrap items-baseline gap-1.5">
                            <RichJapaneseText
                              inline
                              text={v.word_ja}
                              className="text-sm font-bold text-[#1E64D8] dark:text-sky-400"
                            />
                            <RichJapaneseText
                              inline
                              text={`[${v.reading_kana}]`}
                              className="text-slate-500"
                            />
                            {v.han_viet && (
                              <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold uppercase text-amber-800 dark:bg-amber-900/50 dark:text-amber-300">
                                {v.han_viet}
                              </span>
                            )}
                          </div>
                          <p className="mt-1 font-medium text-slate-800 dark:text-slate-100">
                            {v.meaning_vi || v.meaning_en}
                          </p>
                        </div>
                        <div className="flex shrink-0 items-center gap-1">
                          {v.audio_url && (
                            <button
                              type="button"
                              onClick={() => playQuickAudio(v.audio_url)}
                              className="rounded p-1 text-sky-600 hover:bg-sky-100 dark:text-sky-400 dark:hover:bg-slate-700"
                              title="Nghe"
                            >
                              <Volume2 className="h-3.5 w-3.5" />
                            </button>
                          )}
                          <button
                            type="button"
                            disabled={isSaved || savingKey === key}
                            onClick={() => handleSaveVocab(v)}
                            className={`flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-semibold ${
                              isSaved
                                ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300'
                                : 'bg-sky-600 text-white hover:bg-sky-700'
                            }`}
                          >
                            {isSaved ? (
                              <>
                                <BookmarkCheck className="h-3 w-3" /> Đã lưu
                              </>
                            ) : (
                              <>
                                <BookmarkPlus className="h-3 w-3" /> Lưu Flashcard
                              </>
                            )}
                          </button>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-2.5 dark:border-slate-700 dark:bg-slate-800">
                <span className="text-slate-600 dark:text-slate-300">
                  Chưa có từ khớp chính xác trong từ điển cục bộ.
                </span>
                <button
                  type="button"
                  disabled={savedKeys[`raw-${selectedText}`] || savingKey === `raw-${selectedText}`}
                  onClick={handleSaveRawSelection}
                  className="flex shrink-0 items-center gap-1 rounded-md bg-sky-600 px-2 py-1 text-[11px] font-semibold text-white hover:bg-sky-700"
                >
                  <BookmarkPlus className="h-3 w-3" />
                  {savedKeys[`raw-${selectedText}`] ? 'Đã lưu' : '+ Lưu Flashcard'}
                </button>
              </div>
            )}

            {/* Kanji Mini-cards */}
            {analysis.kanji_breakdown.length > 0 && (
              <div>
                <p className="mb-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  Hán tự (bấm để xem thứ tự nét)
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {analysis.kanji_breakdown.map((k) => (
                    <button
                      key={k.id}
                      type="button"
                      onClick={() => {
                        setVisible(false);
                        selectKanji(k.literal);
                      }}
                      className="flex items-center gap-1.5 rounded-lg border border-amber-200 bg-amber-50/80 px-2 py-1 hover:border-amber-400 dark:border-amber-800/60 dark:bg-amber-950/40"
                    >
                      <span className="font-jp text-base font-bold text-slate-900 dark:text-white">
                        {k.literal}
                      </span>
                      <span className="text-[10px] font-bold uppercase text-amber-800 dark:text-amber-300">
                        {k.han_viet || k.meaning_vi}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Grammar Matches */}
            {analysis.grammar_matches.length > 0 && (
              <div>
                <p className="mb-1 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  Ngữ pháp N3 liên quan
                </p>
                <div className="space-y-1.5">
                  {analysis.grammar_matches.slice(0, 2).map((g) => (
                    <div
                      key={g.id}
                      className="rounded-lg border border-indigo-200 bg-indigo-50/60 p-2 dark:border-indigo-900 dark:bg-indigo-950/30"
                    >
                      <RichJapaneseText
                        text={g.pattern_ja}
                        className="font-bold text-[#1E64D8] dark:text-indigo-300"
                      />
                      <p className="text-slate-700 dark:text-slate-300">{g.meaning_vi}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};
