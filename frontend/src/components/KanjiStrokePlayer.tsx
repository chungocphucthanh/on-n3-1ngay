import React, { useEffect, useMemo, useState } from 'react';
import {
  BookmarkCheck,
  BookmarkPlus,
  Check,
  Copy,
  Pause,
  Play,
  RotateCcw,
  SkipBack,
  SkipForward,
  Volume2,
} from 'lucide-react';
import type { KanjiEntry, VocabEntry } from '../types/api';
import { api } from '../lib/api';
import { playQuickAudio } from '../lib/format';

interface KanjiStrokePlayerProps {
  kanji: KanjiEntry;
  relatedVocab?: VocabEntry[];
  onSelectVocab?: (word: string) => void;
}

const STROKE_COLORS = [
  '#2563eb', // blue
  '#ef4444', // coral-red
  '#1e293b', // dark slate ink
  '#16a34a', // emerald green
  '#7c3aed', // violet
  '#d97706', // amber
];

function extractStartPoint(d: string): { x: number; y: number } | null {
  const m = d.match(/[Mm]\s*(-?\d+(?:\.\d+)?)[,\s]+(-?\d+(?:\.\d+)?)/);
  if (!m) return null;
  const x = Number(m[1]);
  const y = Number(m[2]);
  if (Number.isNaN(x) || Number.isNaN(y)) return null;
  return { x, y };
}

export const KanjiStrokePlayer: React.FC<KanjiStrokePlayerProps> = ({
  kanji,
  relatedVocab = [],
  onSelectVocab,
}) => {
  const paths = kanji.svg_paths ?? [];
  const totalStrokes = paths.length || kanji.stroke_count || 0;

  const [visibleCount, setVisibleCount] = useState<number>(paths.length || totalStrokes);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [speed, setSpeed] = useState<number>(1);
  const [copied, setCopied] = useState(false);
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);

  const startPoints = useMemo(() => paths.map((d) => extractStartPoint(d)), [paths]);

  useEffect(() => {
    setVisibleCount(paths.length || kanji.stroke_count || 0);
    setIsPlaying(false);
    setSaved(false);
  }, [kanji.literal, paths.length, kanji.stroke_count]);

  useEffect(() => {
    if (!isPlaying || paths.length === 0) return;
    const intervalMs = Math.round(650 / speed);
    const timer = window.setInterval(() => {
      setVisibleCount((prev) => {
        if (prev >= paths.length) {
          setIsPlaying(false);
          return paths.length;
        }
        return prev + 1;
      });
    }, intervalMs);
    return () => window.clearInterval(timer);
  }, [isPlaying, paths.length, speed]);

  const handlePlayToggle = () => {
    if (paths.length === 0) return;
    if (isPlaying) {
      setIsPlaying(false);
    } else {
      if (visibleCount >= paths.length) {
        setVisibleCount(1);
      }
      setIsPlaying(true);
    }
  };

  const handleReplay = () => {
    if (paths.length === 0) return;
    setVisibleCount(1);
    setIsPlaying(true);
  };

  const handleStepBack = () => {
    setIsPlaying(false);
    setVisibleCount((v) => Math.max(0, v - 1));
  };

  const handleStepForward = () => {
    setIsPlaying(false);
    setVisibleCount((v) => Math.min(paths.length, v + 1));
  };

  const handleCopy = () => {
    if (typeof navigator !== 'undefined' && navigator.clipboard) {
      void navigator.clipboard.writeText(kanji.literal);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    }
  };

  const handleSaveKanji = async () => {
    setSaving(true);
    try {
      await api.saveFlashcard({
        vocab_id: null,
        word_ja: kanji.literal,
        reading_kana: [...(kanji.kunyomi ?? []), ...(kanji.onyomi ?? [])].slice(0, 2).join('・'),
        han_viet: kanji.han_viet || '',
        meaning_vi: kanji.meaning_vi || kanji.meaning_en || '',
      });
      setSaved(true);
    } catch {
      // ignore
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* Top Identity Row matching Screenshot 9 */}
      <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-4 dark:border-slate-800">
        <div>
          <div className="font-jp text-[42px] font-bold leading-none text-[#1d6ae5] dark:text-sky-400">
            {kanji.literal}
          </div>
          {kanji.han_viet && (
            <span className="mt-2 inline-block rounded border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs font-bold uppercase tracking-wide text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-amber-300">
              {kanji.han_viet}
            </span>
          )}
        </div>

        {/* Right Action Icon Group */}
        <div className="flex items-center gap-1.5">
          {paths.length > 0 && (
            <button
              type="button"
              onClick={handleReplay}
              className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
              title="Xem lại thứ tự nét viết"
            >
              <Play className="h-3.5 w-3.5" />
            </button>
          )}
          <button
            type="button"
            onClick={handleCopy}
            className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
            title="Sao chép chữ Hán"
          >
            {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
          </button>
          <button
            type="button"
            disabled={saved || saving}
            onClick={() => void handleSaveKanji()}
            className={`flex h-8 w-8 items-center justify-center rounded-lg border transition ${
              saved
                ? 'border-emerald-200 bg-emerald-50 text-emerald-600 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300'
                : 'border-slate-200 bg-white text-slate-600 hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300'
            }`}
            title={saved ? 'Đã lưu vào sổ tay' : 'Lưu vào sổ tay FlashCard'}
          >
            {saved ? <BookmarkCheck className="h-3.5 w-3.5" /> : <BookmarkPlus className="h-3.5 w-3.5" />}
          </button>
        </div>
      </div>

      {/* Main 2-Column Content: Pronunciation & Stats Left + Stroke Box Right (Screenshot 9) */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-12">
        <div className="space-y-4 sm:col-span-7">
          {/* Phát âm */}
          <div>
            <h3 className="mb-2.5 text-sm font-bold text-slate-900 dark:text-white">
              Phát âm
            </h3>
            <div className="space-y-2.5">
              <div>
                <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300">
                  <span className="inline-block h-1.5 w-1.5 rotate-45 bg-[#1d6ae5]" />
                  <span>Kunyomi</span>
                </div>
                <p className="mt-0.5 pl-3 font-jp text-sm font-medium text-[#1d6ae5] dark:text-sky-400">
                  {kanji.kunyomi?.length ? kanji.kunyomi.join('、 ') : '—'}
                </p>
              </div>
              <div>
                <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-600 dark:text-slate-300">
                  <span className="inline-block h-1.5 w-1.5 rotate-45 bg-[#1d6ae5]" />
                  <span>Onyomi</span>
                </div>
                <p className="mt-0.5 pl-3 font-jp text-sm font-medium text-[#e11d48] dark:text-rose-400">
                  {kanji.onyomi?.length ? kanji.onyomi.join('、 ') : '—'}
                </p>
              </div>
            </div>
          </div>

          {/* Mini Stat Pills: Số nét / JLPT / Bộ thủ */}
          <div className="flex flex-wrap items-start gap-5 pt-1">
            <div>
              <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                Số nét
              </span>
              <p className="mt-1 pl-0.5 text-sm font-bold text-slate-900 dark:text-white">
                {kanji.stroke_count || totalStrokes}
              </p>
            </div>
            <div>
              <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                JLPT
              </span>
              <p className="mt-1 pl-0.5 text-sm font-bold text-slate-900 dark:text-white">
                {kanji.jlpt_level || 'N3'}
              </p>
            </div>
            {kanji.radical && (
              <div>
                <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                  Bộ thủ
                </span>
                <p className="mt-1 pl-0.5 font-jp text-sm font-bold text-slate-900 dark:text-white">
                  {kanji.radical}
                </p>
              </div>
            )}
          </div>

          {/* Bộ (Radical Breakdown) */}
          {kanji.radical && (
            <div className="pt-1">
              <div className="mb-1.5 flex items-center gap-2">
                <h4 className="text-sm font-bold text-slate-900 dark:text-white">Bộ</h4>
                <span className="text-xs font-semibold text-[#1d6ae5] dark:text-sky-400">
                  Kanji Breakdown
                </span>
              </div>
              <div className="inline-flex items-center gap-2 rounded-xl border border-slate-200/80 bg-[#f8fafc] px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-800/70">
                <span className="font-jp text-base font-bold text-slate-900 dark:text-white">
                  {kanji.radical}
                </span>
                {kanji.han_viet && (
                  <span className="font-semibold uppercase text-slate-500 dark:text-slate-400">
                    {kanji.han_viet}
                  </span>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Mazii KanjiVG Stroke Order Box */}
        <div className="flex flex-col items-center gap-2.5 sm:col-span-5">
          <div className="relative flex h-48 w-48 items-center justify-center rounded-2xl border border-slate-200/80 bg-[#f4f7fc] dark:border-slate-700 dark:bg-slate-800/80">
            {paths.length > 0 ? (
              <svg viewBox="0 0 109 109" className="h-44 w-44">
                <line
                  x1="54.5"
                  y1="0"
                  x2="54.5"
                  y2="109"
                  stroke="currentColor"
                  strokeDasharray="4 4"
                  strokeWidth="0.9"
                  className="text-slate-300/90 dark:text-slate-600"
                />
                <line
                  x1="0"
                  y1="54.5"
                  x2="109"
                  y2="54.5"
                  stroke="currentColor"
                  strokeDasharray="4 4"
                  strokeWidth="0.9"
                  className="text-slate-300/90 dark:text-slate-600"
                />

                {/* Faint guide strokes */}
                {paths.map((d, idx) => (
                  <path
                    key={`ghost-${idx}`}
                    d={d}
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="4.2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    className="text-slate-200 dark:text-slate-700/70"
                  />
                ))}

                {/* Drawn colorful strokes */}
                {paths.slice(0, visibleCount).map((d, idx) => {
                  const color = STROKE_COLORS[idx % STROKE_COLORS.length];
                  const isCurrent = idx === visibleCount - 1;
                  return (
                    <path
                      key={`stroke-${idx}`}
                      d={d}
                      fill="none"
                      stroke={color}
                      strokeWidth={isCurrent ? '5.2' : '4.4'}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  );
                })}

                {/* Stroke order numbers for drawn strokes (capped cleanly for readability) */}
                {paths.slice(0, visibleCount).map((_, idx) => {
                  const pt = startPoints[idx];
                  if (!pt) return null;
                  const color = STROKE_COLORS[idx % STROKE_COLORS.length];
                  const showNum = visibleCount <= 10 || idx === visibleCount - 1 || idx < 4;
                  if (!showNum) return null;
                  return (
                    <text
                      key={`num-${idx}`}
                      x={Math.max(4, Math.min(100, pt.x - 4))}
                      y={Math.max(8, Math.min(104, pt.y - 2))}
                      fontSize="7.5"
                      fontWeight="700"
                      fill={color}
                    >
                      {idx + 1}
                    </text>
                  );
                })}
              </svg>
            ) : (
              <span className="font-jp text-7xl font-bold text-slate-800 dark:text-slate-100">
                {kanji.literal}
              </span>
            )}

            {/* Top-right circular replay button (Screenshot 9) */}
            {paths.length > 0 && (
              <button
                type="button"
                onClick={handleReplay}
                className="absolute right-2.5 top-2.5 flex h-7 w-7 items-center justify-center rounded-lg border border-slate-200/80 bg-white text-slate-600 shadow-xs transition hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                title="Phát lại nét viết"
                aria-label="Phát lại nét viết"
              >
                <RotateCcw className="h-3.5 w-3.5" />
              </button>
            )}

            <span className="absolute bottom-2 right-2.5 rounded-md bg-white/90 px-1.5 py-0.5 text-[10px] font-bold text-slate-500 shadow-2xs dark:bg-slate-900/90 dark:text-slate-400">
              {visibleCount}/{totalStrokes}
            </span>
          </div>

          {/* Compact Player Controls */}
          {paths.length > 0 && (
            <div className="flex flex-wrap items-center justify-center gap-1">
              <button
                type="button"
                onClick={handleStepBack}
                title="Lùi 1 nét"
                className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
              >
                <SkipBack className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={handlePlayToggle}
                className="inline-flex items-center gap-1 rounded-lg bg-[#1d6ae5] px-2.5 py-1.5 text-xs font-bold text-white hover:bg-[#1557c0]"
              >
                {isPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                <span>{isPlaying ? 'Dừng' : 'Viết'}</span>
              </button>
              <button
                type="button"
                onClick={handleStepForward}
                title="Tiến 1 nét"
                className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
              >
                <SkipForward className="h-3.5 w-3.5" />
              </button>
              <select
                value={speed}
                onChange={(e) => setSpeed(Number(e.target.value))}
                aria-label="Tốc độ nét viết"
                className="rounded-lg border border-slate-200 bg-white px-1.5 py-1 text-[11px] font-semibold text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              >
                <option value={0.5}>0.5x</option>
                <option value={1}>1x</option>
                <option value={1.5}>1.5x</option>
                <option value={2}>2x</option>
              </select>
            </div>
          )}
        </div>
      </div>

      {/* Nghĩa Section matching Screenshot 9 */}
      <div className="border-t border-slate-100 pt-4 dark:border-slate-800">
        <h3 className="mb-2 text-sm font-bold text-slate-900 dark:text-white">Nghĩa</h3>
        <ul className="list-disc space-y-1 pl-5 text-sm text-slate-800 dark:text-slate-100">
          <li className="font-medium">{kanji.meaning_vi || kanji.meaning_en || 'Chưa có nghĩa tiếng Việt'}</li>
          {kanji.meaning_en && kanji.meaning_vi && (
            <li className="text-xs text-slate-500 dark:text-slate-400">{kanji.meaning_en}</li>
          )}
        </ul>

        {relatedVocab.length > 0 && (
          <p className="mt-2.5 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
            <span className="font-bold text-slate-700 dark:text-slate-200">VD: </span>
            {relatedVocab.slice(0, 5).map((v, i) => (
              <React.Fragment key={v.id}>
                {i > 0 && ', '}
                <button
                  type="button"
                  onClick={() => onSelectVocab?.(v.word_ja)}
                  className="font-jp font-semibold text-[#1d6ae5] hover:underline dark:text-sky-400"
                >
                  {v.word_ja}
                </button>
                <span className="text-slate-500 dark:text-slate-400">
                  {' '}
                  ({v.meaning_vi || v.meaning_en})
                </span>
              </React.Fragment>
            ))}
          </p>
        )}
      </div>

      {/* Detailed Related Vocab List */}
      {relatedVocab.length > 0 && (
        <div className="border-t border-slate-100 pt-4 dark:border-slate-800">
          <h4 className="mb-2.5 text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Từ ghép liên quan ({relatedVocab.length})
          </h4>
          <div className="divide-y divide-slate-100 rounded-xl border border-slate-200/80 bg-[#f8fafc]/70 px-3 dark:divide-slate-800 dark:border-slate-700 dark:bg-slate-800/40">
            {relatedVocab.map((v) => (
              <div
                key={v.id}
                className="flex items-center justify-between gap-3 py-2.5 text-sm"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-baseline gap-2">
                    <button
                      type="button"
                      onClick={() => onSelectVocab?.(v.word_ja)}
                      className="font-jp font-bold text-[#1d6ae5] hover:underline dark:text-sky-400"
                    >
                      {v.word_ja}
                    </button>
                    {v.reading_kana && (
                      <span className="font-jp text-xs text-slate-500 dark:text-slate-400">
                        {v.reading_kana}
                      </span>
                    )}
                    {v.han_viet && (
                      <span className="rounded bg-amber-100/80 px-1.5 py-0.5 text-[10px] font-bold uppercase text-amber-800 dark:bg-amber-900/50 dark:text-amber-300">
                        {v.han_viet}
                      </span>
                    )}
                  </div>
                  <p className="mt-0.5 truncate text-xs text-slate-600 dark:text-slate-300">
                    {v.meaning_vi || v.meaning_en}
                  </p>
                </div>
                {v.audio_url && (
                  <button
                    type="button"
                    onClick={() => playQuickAudio(v.audio_url)}
                    className="rounded-lg p-1.5 text-[#1d6ae5] hover:bg-blue-50 dark:text-sky-400 dark:hover:bg-slate-700"
                    title="Nghe phát âm"
                  >
                    <Volume2 className="h-4 w-4" />
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
