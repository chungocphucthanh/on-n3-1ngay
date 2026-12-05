import React from 'react';
import { RotateCcw, Star } from 'lucide-react';
import { RichJapaneseText } from './RichJapaneseText';

interface StarPuzzleBuilderProps {
  options: string[];
  starTargetIndex: number; // 1..4
  starOrder: number[] | null;
  selectedOption: number | null;
  readOnly?: boolean;
  correctOption?: number | null;
  starCorrectOrder?: number[] | null;
  onChange?: (nextStarOrder: number[], nextSelectedOption: number | null) => void;
}

export const StarPuzzleBuilder: React.FC<StarPuzzleBuilderProps> = ({
  options,
  starTargetIndex,
  starOrder,
  selectedOption,
  readOnly = false,
  correctOption = null,
  starCorrectOrder = null,
  onChange,
}) => {
  const slots: (number | null)[] = [0, 1, 2, 3].map((i) =>
    starOrder && starOrder[i] ? starOrder[i] : null,
  );
  const starSlotIdx = Math.max(0, Math.min(3, (starTargetIndex || 3) - 1));
  const usedChips = new Set(slots.filter((v): v is number => v !== null));

  const emitChange = (nextSlots: (number | null)[]) => {
    if (readOnly || !onChange) return;
    const cleanOrder = nextSlots.map((v) => v ?? 0);
    const hasAny = nextSlots.some((v) => v !== null);
    const starVal = nextSlots[starSlotIdx];
    onChange(hasAny ? cleanOrder : [], starVal ?? selectedOption ?? null);
  };

  const handleChipClick = (chipNum: number) => {
    if (readOnly) return;
    const existingIdx = slots.indexOf(chipNum);
    if (existingIdx !== -1) {
      const next = [...slots];
      next[existingIdx] = null;
      emitChange(next);
      return;
    }
    const emptyIdx = slots.indexOf(null);
    if (emptyIdx === -1) return;
    const next = [...slots];
    next[emptyIdx] = chipNum;
    emitChange(next);
  };

  const handleSlotClick = (slotIdx: number) => {
    if (readOnly) return;
    if (slots[slotIdx] === null) return;
    const next = [...slots];
    next[slotIdx] = null;
    emitChange(next);
  };

  const handleReset = () => {
    if (readOnly || !onChange) return;
    onChange([], null);
  };

  return (
    <div className="space-y-3 rounded-xl border border-slate-200/80 bg-[#f8fafc] p-3.5 dark:border-slate-700 dark:bg-slate-800/50">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 dark:text-slate-200">
          <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-500" />
          <span>Xếp thứ tự câu ★ (Vị trí ★ = Ô #{starSlotIdx + 1})</span>
        </div>
        {!readOnly && (
          <button
            type="button"
            onClick={handleReset}
            className="inline-flex items-center gap-1 rounded-lg px-2 py-0.5 text-[11px] font-semibold text-slate-500 transition hover:bg-white hover:text-[#1d6ae5] dark:text-slate-400 dark:hover:bg-slate-800"
          >
            <RotateCcw className="h-3 w-3" /> Xếp lại
          </button>
        )}
      </div>

      {/* 4 Clean Horizontal Slots */}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {slots.map((chipNum, idx) => {
          const isStarSlot = idx === starSlotIdx;
          const label = chipNum ? options[chipNum - 1] : null;
          return (
            <button
              key={idx}
              type="button"
              disabled={readOnly || chipNum === null}
              onClick={() => handleSlotClick(idx)}
              className={`relative flex min-h-[50px] flex-col items-center justify-center rounded-xl border px-2 py-1.5 text-center transition ${
                isStarSlot
                  ? 'border-amber-400 bg-amber-50/80 ring-1 ring-amber-300/60 dark:border-amber-500 dark:bg-amber-950/40'
                  : chipNum
                    ? 'border-[#1d6ae5] bg-white dark:border-sky-500 dark:bg-slate-900'
                    : 'border-dashed border-slate-300 bg-white/70 dark:border-slate-700 dark:bg-slate-900/40'
              }`}
            >
              <span
                className={`mb-0.5 text-[10px] font-bold ${
                  isStarSlot
                    ? 'text-amber-700 dark:text-amber-300'
                    : 'text-slate-400 dark:text-slate-500'
                }`}
              >
                {isStarSlot ? '★ Vị trí chọn' : `Ô ${idx + 1}`}
              </span>
              {chipNum ? (
                <span className="font-jp text-xs font-bold text-slate-900 dark:text-white">
                  <span className="mr-1 text-[11px] text-[#1d6ae5] dark:text-sky-400">
                    ({chipNum})
                  </span>
                  <RichJapaneseText
                    inline
                    text={label ?? ''}
                    showFurigana={false}
                    enableWordClick={readOnly}
                  />
                </span>
              ) : (
                <span className="text-xs font-semibold text-slate-400">
                  {isStarSlot ? '★' : '___'}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Clickable Chips */}
      {!readOnly && (
        <div className="flex flex-wrap items-center gap-1.5">
          {options.map((opt, idx) => {
            const num = idx + 1;
            const used = usedChips.has(num);
            return (
              <button
                key={num}
                type="button"
                onClick={() => handleChipClick(num)}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 font-jp text-xs font-semibold transition ${
                  used
                    ? 'border-[#1d6ae5] bg-[#1d6ae5] text-white shadow-2xs'
                    : 'border-slate-200 bg-white text-slate-800 hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100'
                }`}
              >
                <span
                  className={`flex h-4 w-4 items-center justify-center rounded-full text-[10px] font-bold ${
                    used
                      ? 'bg-white/25 text-white'
                      : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  {num}
                </span>
                <RichJapaneseText
                  inline
                  text={opt}
                  showFurigana={false}
                  enableWordClick={false}
                />
              </button>
            );
          })}
        </div>
      )}

      {/* Review correct order */}
      {readOnly && starCorrectOrder && starCorrectOrder.length === 4 && (
        <div className="rounded-lg bg-emerald-50 px-3 py-2 text-xs text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300">
          <span className="font-bold">Thứ tự đúng: </span>
          <RichJapaneseText
            inline
            enableWordClick
            text={starCorrectOrder
              .map((num, idx) => {
                const text = options[num - 1] ?? String(num);
                return idx === starSlotIdx ? `★ [${num}. ${text}]` : `${num}. ${text}`;
              })
              .join('  →  ')}
          />
          {correctOption && (
            <span className="ml-2 font-bold">(Đáp án ★: {correctOption})</span>
          )}
        </div>
      )}
    </div>
  );
};
