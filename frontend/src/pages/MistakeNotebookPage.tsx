import React, { useEffect, useState } from 'react';
import {
  Award,
  BookMarked,
  CheckCircle2,
  Eye,
  Loader2,
  RefreshCw,
  XCircle,
} from 'lucide-react';
import { api } from '../lib/api';
import { formatDateTimeVi, skillLabelVi } from '../lib/format';
import type { MistakeItem } from '../types/api';
import { ChoukaiAudioPlayer } from '../components/ChoukaiAudioPlayer';
import { RichJapaneseText } from '../components/RichJapaneseText';

interface MistakeNotebookPageProps {
  onCountChange?: (dueCount: number) => void;
}

export const MistakeNotebookPage: React.FC<MistakeNotebookPageProps> = ({
  onCountChange,
}) => {
  const [items, setItems] = useState<MistakeItem[]>([]);
  const [totalDue, setTotalDue] = useState(0);
  const [includeGraduated, setIncludeGraduated] = useState(false);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Per-question interactive retry state
  const [selectedByQid, setSelectedByQid] = useState<Record<number, number | null>>({});
  const [revealedByQid, setRevealedByQid] = useState<Record<number, boolean>>({});
  const [submittingQid, setSubmittingQid] = useState<number | null>(null);

  const loadMistakes = async (showGrad = includeGraduated) => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await api.getMistakesDue(50, showGrad);
      setItems(res.items);
      setTotalDue(res.total_due);
      onCountChange?.(res.total_due);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Không thể tải sổ tay lỗi sai');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadMistakes(includeGraduated);
  }, [includeGraduated]);

  const handleReview = async (item: MistakeItem, isCorrect: boolean) => {
    setSubmittingQid(item.question_id);
    try {
      const res = await api.reviewMistake(item.question_id, isCorrect);
      setItems((prev) =>
        prev.map((m) =>
          m.question_id === item.question_id
            ? {
                ...m,
                consecutive_correct: res.consecutive_correct,
                interval_days: res.interval_days,
                next_review_at: res.next_review_at,
                graduated: res.graduated,
              }
            : m,
        ),
      );
      if (!includeGraduated && isCorrect && res.graduated) {
        setTotalDue((c) => {
          const next = Math.max(0, c - 1);
          onCountChange?.(next);
          return next;
        });
      }
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Lỗi cập nhật ôn tập SRS');
    } finally {
      setSubmittingQid(null);
    }
  };

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-rose-50 text-rose-600 dark:bg-rose-950/50 dark:text-rose-400">
            <BookMarked className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-base font-extrabold text-slate-900 dark:text-white">
              Sổ tay lỗi sai SRS ({totalDue} câu đến hạn)
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Trả lời đúng 3 lần liên tiếp (0/3 → 3/3) để tốt nghiệp khỏi danh sách lỗi sai!
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-200/80 bg-[#f4f7fa] px-3 py-2 text-xs font-semibold dark:border-slate-700 dark:bg-slate-800">
            <input
              type="checkbox"
              checked={includeGraduated}
              onChange={(e) => setIncludeGraduated(e.target.checked)}
              className="accent-[#1d6ae5]"
            />
            Hiện cả câu đã tốt nghiệp
          </label>
          <button
            type="button"
            onClick={() => void loadMistakes()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#1d6ae5] px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-[#1557c0]"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Làm mới
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-semibold text-rose-700 dark:border-rose-900 dark:bg-rose-950/30 dark:text-rose-300">
          {errorMsg}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-12 text-sky-600">
          <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Đang tải sổ tay lỗi sai...
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center dark:border-slate-800 dark:bg-slate-900">
          <Award className="mx-auto mb-2 h-10 w-10 text-emerald-500" />
          <p className="text-sm font-bold text-slate-800 dark:text-slate-100">
            Không có câu lỗi sai nào đến hạn hôm nay!
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Các câu bạn làm sai trong bài thi thử hoặc drill sẽ tự động được thêm vào đây.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {items.map((item) => {
            const q = item.question;
            const selected = selectedByQid[item.question_id] ?? null;
            const revealed = revealedByQid[item.question_id] ?? false;
            const gradPct = Math.min(100, (item.consecutive_correct / 3) * 100);

            return (
              <div
                key={item.srs_id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                {/* Top metadata + Graduation bar */}
                <div className="mb-3 flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3 dark:border-slate-800">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-bold text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                      Mondai {q.mondai_number} · {skillLabelVi(q.skill_domain)}
                    </span>
                    <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-bold text-rose-700 dark:bg-rose-900/50 dark:text-rose-300">
                      Sai {item.mistake_count} lần
                    </span>
                    {item.graduated && (
                      <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300">
                        Đã tốt nghiệp
                      </span>
                    )}
                    <span className="text-[11px] text-slate-400">
                      Ôn lại: {formatDateTimeVi(item.next_review_at)} (chu kỳ {item.interval_days}d)
                    </span>
                  </div>

                  {/* 0/3 -> 3/3 Graduation progress */}
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-slate-600 dark:text-slate-300">
                      Tiến độ tốt nghiệp: {item.consecutive_correct}/3
                    </span>
                    <div className="h-2.5 w-24 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
                      <div
                        className="h-full rounded-full bg-emerald-500 transition-all"
                        style={{ width: `${gradPct}%` }}
                      />
                    </div>
                  </div>
                </div>

                {q.audio_url && (
                  <div className="mb-3">
                    <ChoukaiAudioPlayer
                      src={q.audio_url}
                      isLiveExam={false}
                      label={`Audio Câu #${q.question_number}`}
                    />
                  </div>
                )}

                {q.image_url && (
                  <img
                    src={q.image_url}
                    alt={`Hình câu #${q.id}`}
                    className="mb-3 max-h-64 rounded-xl border border-slate-200 object-contain dark:border-slate-700"
                  />
                )}

                <RichJapaneseText
                  text={q.stem_ja}
                  furiganaHtml={q.stem_furigana_html}
                  showFurigana={revealed}
                  enableWordClick={revealed}
                  className="mb-4 text-[18px] font-medium leading-[2.0] text-[#0F172A] dark:text-white"
                />

                {/* Options (Mazii full-width stacked radio rows) */}
                <div className="space-y-2">
                  {q.options.map((opt, idx) => {
                    const num = idx + 1;
                    const isSel = selected === num;
                    const isRight = q.correct_option === num;

                    let cls =
                      'border-slate-200/85 bg-white hover:border-[#1d6ae5]/60 dark:border-slate-700 dark:bg-slate-900/60';
                    if (revealed) {
                      if (isRight) {
                        cls =
                          'border-emerald-500 bg-emerald-50 font-bold text-emerald-900 dark:border-emerald-600 dark:bg-emerald-950/50 dark:text-emerald-200';
                      } else if (isSel && !isRight) {
                        cls =
                          'border-rose-400 bg-rose-50 text-rose-800 dark:border-rose-700 dark:bg-rose-950/40 dark:text-rose-200';
                      }
                    } else if (isSel) {
                      cls =
                        'border-[#1d6ae5] bg-[#eff6ff] font-bold text-slate-900 dark:border-sky-400 dark:bg-sky-950/40 dark:text-white';
                    }

                    return (
                      <button
                        key={num}
                        type="button"
                        onClick={() => {
                          setSelectedByQid((prev) => ({
                            ...prev,
                            [item.question_id]: num,
                          }));
                          setRevealedByQid((prev) => ({
                            ...prev,
                            [item.question_id]: true,
                          }));
                        }}
                        className={`flex w-full items-center gap-3 rounded-xl border px-4 py-2.5 text-left text-sm transition ${cls}`}
                      >
                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#f1f5f9] text-xs font-bold dark:bg-slate-800">
                          {num}
                        </span>
                        <RichJapaneseText
                          inline
                          text={opt}
                          showFurigana={revealed}
                          enableWordClick={revealed}
                        />
                      </button>
                    );
                  })}
                </div>

                {/* Explanation & SRS Record Actions */}
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 dark:border-slate-800">
                  {!revealed ? (
                    <button
                      type="button"
                      onClick={() =>
                        setRevealedByQid((prev) => ({
                          ...prev,
                          [item.question_id]: true,
                        }))
                      }
                      className="inline-flex items-center gap-1.5 rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-bold text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200"
                    >
                      <Eye className="h-3.5 w-3.5" /> Hiện đáp án &amp; giải thích
                    </button>
                  ) : (
                    <div className="flex-1 space-y-2 text-xs">
                      {q.option_breakdown && q.option_breakdown.length > 0 && (
                        <div className="overflow-x-auto rounded-lg border border-[#E2E8F0] bg-[#F4F6FA]/70 dark:border-slate-700 dark:bg-slate-800/50">
                          <table className="w-full text-left text-xs">
                            <thead>
                              <tr className="border-b border-[#E2E8F0] text-[11px] font-bold text-slate-500 dark:border-slate-700">
                                <th className="px-2.5 py-1.5">#</th>
                                <th className="px-2.5 py-1.5">Chữ Nhật</th>
                                <th className="px-2.5 py-1.5">Kana</th>
                                <th className="px-2.5 py-1.5">Hán Việt</th>
                                <th className="px-2.5 py-1.5">Nghĩa Việt</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                              {q.option_breakdown.map((b) => (
                                <tr
                                  key={b.option_number}
                                  className={
                                    b.is_correct
                                      ? 'bg-[#ECFDF5] font-semibold text-emerald-950 dark:bg-emerald-950/30 dark:text-emerald-200'
                                      : ''
                                  }
                                >
                                  <td className="px-2.5 py-1.5 font-bold">{b.option_number}</td>
                                  <td className="px-2.5 py-1.5">
                                    <RichJapaneseText
                                      inline
                                      text={b.text}
                                      showFurigana={false}
                                      enableWordClick
                                    />
                                  </td>
                                  <td className="px-2.5 py-1.5">
                                    {b.reading_kana ? (
                                      <RichJapaneseText inline text={b.reading_kana} enableWordClick />
                                    ) : (
                                      '—'
                                    )}
                                  </td>
                                  <td className="px-2.5 py-1.5 font-semibold uppercase text-amber-700 dark:text-amber-300">
                                    {b.han_viet || '—'}
                                  </td>
                                  <td className="px-2.5 py-1.5">{b.meaning_vi || '—'}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}
                      {q.evidence_quote_ja && (
                        <p className="text-amber-800 dark:text-amber-300">
                          <span className="font-bold">Dẫn chứng: </span>
                          <span className="rounded bg-amber-100 px-1.5 py-0.5 dark:bg-amber-900/40">
                            <RichJapaneseText inline text={q.evidence_quote_ja} enableWordClick />
                          </span>
                        </p>
                      )}
                      {q.explanation_vi && (
                        <div className="text-slate-700 dark:text-slate-300">
                          <span className="font-bold text-[#1E64D8] dark:text-sky-400">
                            Giải thích:{' '}
                          </span>
                          <RichJapaneseText inline mixedViJa enableWordClick text={q.explanation_vi} />
                        </div>
                      )}
                    </div>
                  )}

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={submittingQid === item.question_id}
                      onClick={() => void handleReview(item, false)}
                      className="inline-flex items-center gap-1 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-rose-700 disabled:opacity-50"
                    >
                      <XCircle className="h-3.5 w-3.5" /> Vẫn sai (Reset 0/3)
                    </button>
                    <button
                      type="button"
                      disabled={submittingQid === item.question_id}
                      onClick={() => void handleReview(item, true)}
                      className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Đã nhớ (+1)
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
