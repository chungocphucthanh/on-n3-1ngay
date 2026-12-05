import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Plus,
  RefreshCw,
  ShieldAlert,
  Trash2,
} from 'lucide-react';
import { api } from '../lib/api';
import type { QuarantineItem } from '../types/api';
import { ChoukaiAudioPlayer } from '../components/ChoukaiAudioPlayer';
import { RichJapaneseText } from '../components/RichJapaneseText';

interface QuarantineQueuePageProps {
  onCountChange?: (total: number) => void;
}

interface EditDraft {
  stem_ja: string;
  options: string[];
  correct_option: number;
  explanation_vi: string;
  skill_domain: string;
  mondai_number: number;
}

export const QuarantineQueuePage: React.FC<QuarantineQueuePageProps> = ({
  onCountChange,
}) => {
  const [items, setItems] = useState<QuarantineItem[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const limit = 20;

  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState<number | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Record<number, EditDraft>>({});

  const loadQuarantine = async (nextOffset = offset) => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await api.getQuarantine(limit, nextOffset);
      setItems(res.items);
      setTotal(res.total);
      onCountChange?.(res.total);

      const nextDrafts: Record<number, EditDraft> = {};
      for (const q of res.items) {
        const opts = q.options.length >= 3 ? [...q.options] : ['', '', '', ''];
        nextDrafts[q.id] = {
          stem_ja: q.stem_ja,
          options: opts,
          correct_option: q.correct_option ?? 1,
          explanation_vi: q.explanation_vi || '',
          skill_domain: q.skill_domain,
          mondai_number: q.mondai_number,
        };
      }
      setDrafts(nextDrafts);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Không thể tải danh sách Quarantine');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadQuarantine(offset);
  }, [offset]);

  const updateDraft = (id: number, patch: Partial<EditDraft>) => {
    setDrafts((prev) => ({
      ...prev,
      [id]: { ...prev[id], ...patch },
    }));
  };

  const handleApprove = async (id: number) => {
    const d = drafts[id];
    if (!d) return;
    if (d.options.length < 3 || d.options.length > 4) {
      setErrorMsg('Số lượng đáp án phải là 3 hoặc 4.');
      return;
    }
    setSavingId(id);
    setErrorMsg(null);
    try {
      await api.updateQuarantine(id, {
        stem_ja: d.stem_ja,
        options: d.options,
        correct_option: d.correct_option,
        explanation_vi: d.explanation_vi,
        skill_domain: d.skill_domain,
        mondai_number: d.mondai_number,
      });
      setItems((prev) => prev.filter((item) => item.id !== id));
      setTotal((t) => {
        const next = Math.max(0, t - 1);
        onCountChange?.(next);
        return next;
      });
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Lỗi duyệt câu hỏi');
    } finally {
      setSavingId(null);
    }
  };

  const handleDelete = async (id: number) => {
    setDeletingId(id);
    setErrorMsg(null);
    try {
      await api.deleteQuarantine(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
      setTotal((t) => {
        const next = Math.max(0, t - 1);
        onCountChange?.(next);
        return next;
      });
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Lỗi xóa câu hỏi');
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-amber-50 text-amber-600 dark:bg-amber-950/50 dark:text-amber-400">
            <ShieldAlert className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-base font-extrabold text-slate-900 dark:text-white">
              Hàng đợi Duyệt đề (Quarantine: {total})
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Chỉnh sửa nội dung, đáp án đúng (1–4) và giải thích tiếng Việt để kích hoạt câu hỏi vào ngân hàng đề thi.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => void loadQuarantine(offset)}
          className="inline-flex items-center gap-1.5 rounded-xl bg-[#1d6ae5] px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-[#1557c0]"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Tải lại
        </button>
      </div>

      {errorMsg && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-semibold text-rose-700 dark:border-rose-900 dark:bg-rose-950/30 dark:text-rose-300">
          {errorMsg}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-12 text-sky-600">
          <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Đang tải hàng đợi Quarantine...
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center dark:border-slate-800 dark:bg-slate-900">
          <CheckCircle2 className="mx-auto mb-2 h-10 w-10 text-emerald-500" />
          <p className="text-sm font-bold text-slate-800 dark:text-slate-100">
            Hàng đợi duyệt đề trống! Tất cả câu hỏi đều đã sạch sẽ.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {items.map((item) => {
            const draft = drafts[item.id];
            if (!draft) return null;

            return (
              <div
                key={item.id}
                className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3 dark:border-slate-800">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="rounded-lg bg-amber-100 px-2.5 py-0.5 font-bold text-amber-800 dark:bg-amber-900/50 dark:text-amber-300">
                      ID #{item.id}
                    </span>
                    <span className="font-bold text-slate-800 dark:text-slate-100">
                      {item.exam_title}
                    </span>
                    <span className="text-slate-400">·</span>
                    <span className="text-slate-500">
                      {item.section_code} · Câu {item.question_number}
                    </span>
                  </div>
                  <span className="max-w-xs truncate font-mono text-[10px] text-slate-400">
                    {item.source_path}
                  </span>
                </div>

                {/* Media preview */}
                {item.audio_url && (
                  <ChoukaiAudioPlayer
                    src={item.audio_url}
                    isLiveExam={false}
                    label={`Audio Quarantine #${item.id}`}
                  />
                )}
                {item.image_url && (
                  <img
                    src={item.image_url}
                    alt={`Hình câu #${item.id}`}
                    className="max-h-64 rounded-xl border border-slate-200 object-contain dark:border-slate-700"
                  />
                )}

                {/* Inline Editor */}
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  <div>
                    <label className="mb-1 block text-[11px] font-bold text-slate-500">
                      Kỹ năng (skill_domain)
                    </label>
                    <select
                      value={draft.skill_domain}
                      onChange={(e) =>
                        updateDraft(item.id, { skill_domain: e.target.value })
                      }
                      className="w-full rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-800"
                    >
                      {['kanji', 'vocab', 'grammar', 'reading', 'listening', 'speaking'].map(
                        (s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ),
                      )}
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-[11px] font-bold text-slate-500">
                      Mondai
                    </label>
                    <input
                      type="number"
                      min={1}
                      max={10}
                      value={draft.mondai_number}
                      onChange={(e) =>
                        updateDraft(item.id, {
                          mondai_number: Number(e.target.value) || 1,
                        })
                      }
                      className="w-full rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-800"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-[11px] font-bold text-slate-500">
                      Đáp án đúng (1..{draft.options.length})
                    </label>
                    <select
                      value={draft.correct_option}
                      onChange={(e) =>
                        updateDraft(item.id, {
                          correct_option: Number(e.target.value),
                        })
                      }
                      className="w-full rounded-lg border border-emerald-300 bg-emerald-50 px-2.5 py-1.5 text-xs font-bold text-emerald-800 dark:border-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-300"
                    >
                      {draft.options.map((_, idx) => (
                        <option key={idx + 1} value={idx + 1}>
                          Đáp án {idx + 1}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-bold text-slate-500">
                    Đề bài (stem_ja)
                  </label>
                  <textarea
                    rows={2}
                    value={draft.stem_ja}
                    onChange={(e) => updateDraft(item.id, { stem_ja: e.target.value })}
                    className="font-jp w-full rounded-xl border border-slate-200 bg-slate-50 p-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                  />
                  {draft.stem_ja && (
                    <div className="mt-1.5 rounded-lg border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-2 text-sm text-[#0F172A] dark:border-slate-700 dark:bg-slate-800/60 dark:text-slate-100">
                      <RichJapaneseText text={draft.stem_ja} enableWordClick />
                    </div>
                  )}
                </div>

                <div>
                  <div className="mb-1.5 flex items-center justify-between">
                    <label className="text-[11px] font-bold text-slate-500">
                      Các lựa chọn (3 hoặc 4 đáp án)
                    </label>
                    <div className="flex gap-2">
                      {draft.options.length < 4 && (
                        <button
                          type="button"
                          onClick={() =>
                            updateDraft(item.id, { options: [...draft.options, ''] })
                          }
                          className="inline-flex items-center gap-0.5 text-[11px] font-bold text-sky-600"
                        >
                          <Plus className="h-3 w-3" /> Thêm đáp án 4
                        </button>
                      )}
                      {draft.options.length > 3 && (
                        <button
                          type="button"
                          onClick={() => {
                            const nextOpts = draft.options.slice(0, 3);
                            updateDraft(item.id, {
                              options: nextOpts,
                              correct_option: Math.min(draft.correct_option, 3),
                            });
                          }}
                          className="text-[11px] font-bold text-slate-500 hover:text-rose-600"
                        >
                          Rút gọn còn 3 đáp án
                        </button>
                      )}
                    </div>
                  </div>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {draft.options.map((opt, idx) => (
                      <div key={idx} className="flex items-center gap-2">
                        <span
                          className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                            draft.correct_option === idx + 1
                              ? 'bg-emerald-600 text-white'
                              : 'bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-200'
                          }`}
                        >
                          {idx + 1}
                        </span>
                        <input
                          type="text"
                          value={opt}
                          onChange={(e) => {
                            const nextOpts = [...draft.options];
                            nextOpts[idx] = e.target.value;
                            updateDraft(item.id, { options: nextOpts });
                          }}
                          className="font-jp w-full rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
                        />
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-bold text-slate-500">
                    Giải thích tiếng Việt (explanation_vi)
                  </label>
                  <textarea
                    rows={2}
                    value={draft.explanation_vi}
                    onChange={(e) =>
                      updateDraft(item.id, { explanation_vi: e.target.value })
                    }
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 p-2.5 text-xs dark:border-slate-700 dark:bg-slate-800"
                  />
                  {draft.explanation_vi && (
                    <div className="mt-1.5 rounded-lg border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-2 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-800/60 dark:text-slate-200">
                      <RichJapaneseText mixedViJa enableWordClick text={draft.explanation_vi} />
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center justify-end gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                  <button
                    type="button"
                    disabled={deletingId === item.id || savingId === item.id}
                    onClick={() => void handleDelete(item.id)}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs font-bold text-rose-700 hover:bg-rose-100 disabled:opacity-50 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    {deletingId === item.id ? 'Đang xóa...' : 'Xóa'}
                  </button>
                  <button
                    type="button"
                    disabled={savingId === item.id || deletingId === item.id}
                    onClick={() => void handleApprove(item.id)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-extrabold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
                  >
                    {savingId === item.id ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    )}
                    Duyệt &amp; Kích hoạt
                  </button>
                </div>
              </div>
            );
          })}

          {/* Pagination */}
          {total > limit && (
            <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs dark:border-slate-800 dark:bg-slate-900">
              <span className="text-slate-500">
                Hiển thị {offset + 1} – {Math.min(offset + limit, total)} / {total}
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={offset === 0}
                  onClick={() => setOffset((o) => Math.max(0, o - limit))}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 font-bold disabled:opacity-40 dark:border-slate-700"
                >
                  <ChevronLeft className="h-3.5 w-3.5" /> Trước
                </button>
                <button
                  type="button"
                  disabled={offset + limit >= total}
                  onClick={() => setOffset((o) => o + limit)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 font-bold disabled:opacity-40 dark:border-slate-700"
                >
                  Sau <ChevronRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
