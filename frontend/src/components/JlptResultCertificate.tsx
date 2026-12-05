import React from 'react';
import { Award, CheckCircle2, XCircle } from 'lucide-react';
import type { FinalJlptResult } from '../types/api';

interface JlptResultCertificateProps {
  examTitle: string;
  result: FinalJlptResult;
  onRestart?: () => void;
}

export const JlptResultCertificate: React.FC<JlptResultCertificateProps> = ({
  examTitle,
  result,
  onRestart,
}) => {
  const columns = [
    {
      label: 'Kiến thức ngôn ngữ (文字・語彙・文法)',
      score: result.col1_language,
      passedCutoff: result.col1_language >= 19,
    },
    {
      label: 'Đọc hiểu (読解)',
      score: result.col2_reading,
      passedCutoff: result.col2_reading >= 19,
    },
    {
      label: 'Nghe hiểu (聴解)',
      score: result.col3_listening,
      passedCutoff: result.col3_listening >= 19,
    },
  ];

  return (
    <div
      className={`overflow-hidden rounded-2xl border-2 shadow-lg ${
        result.passed
          ? 'border-emerald-300 bg-gradient-to-br from-emerald-50 via-white to-sky-50 dark:border-emerald-700 dark:from-emerald-950/50 dark:via-slate-900 dark:to-slate-900'
          : 'border-rose-300 bg-gradient-to-br from-rose-50 via-white to-amber-50 dark:border-rose-800 dark:from-rose-950/40 dark:via-slate-900 dark:to-slate-900'
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200/70 px-6 py-5 dark:border-slate-700/70">
        <div className="flex items-center gap-3">
          <div
            className={`flex h-12 w-12 items-center justify-center rounded-2xl ${
              result.passed
                ? 'bg-emerald-600 text-white'
                : 'bg-rose-600 text-white'
            }`}
          >
            <Award className="h-6 w-6" />
          </div>
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Phiếu Báo Kết Quả JLPT N3
            </p>
            <h2 className="text-lg font-extrabold text-slate-900 dark:text-white">
              {examTitle}
            </h2>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="text-right">
            <p className="text-xs text-slate-500 dark:text-slate-400">Tổng điểm</p>
            <p className="text-3xl font-black text-slate-900 dark:text-white">
              {result.total}
              <span className="text-base font-semibold text-slate-400"> / 180</span>
            </p>
          </div>
          <span
            className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-sm font-black tracking-wide shadow-sm ${
              result.passed
                ? 'bg-emerald-600 text-white'
                : 'bg-rose-600 text-white'
            }`}
          >
            {result.passed ? (
              <>
                <CheckCircle2 className="h-5 w-5" /> ĐỖ (PASS)
              </>
            ) : (
              <>
                <XCircle className="h-5 w-5" /> TRƯỢT (FAIL)
              </>
            )}
          </span>
        </div>
      </div>

      {/* 3-column scaled scores */}
      <div className="grid grid-cols-1 gap-4 p-6 md:grid-cols-3">
        {columns.map((col) => {
          const pct = Math.min(100, Math.round((col.score / 60) * 100));
          const cutoffPct = Math.round((19 / 60) * 100);
          return (
            <div
              key={col.label}
              className="rounded-xl border border-slate-200 bg-white/90 p-4 dark:border-slate-700 dark:bg-slate-800/80"
            >
              <p className="text-xs font-semibold text-slate-600 dark:text-slate-300">
                {col.label}
              </p>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-2xl font-black text-slate-900 dark:text-white">
                  {col.score}
                  <span className="text-sm font-medium text-slate-400"> / 60</span>
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                    col.passedCutoff
                      ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300'
                      : 'bg-rose-100 text-rose-700 dark:bg-rose-900/50 dark:text-rose-300'
                  }`}
                >
                  {col.passedCutoff ? 'Đạt liệt (>=19)' : 'Điểm liệt (<19)'}
                </span>
              </div>
              <div className="relative mt-3 h-2.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
                <div
                  className={`h-full rounded-full ${
                    col.passedCutoff ? 'bg-[#1d6ae5] dark:bg-sky-400' : 'bg-rose-500'
                  }`}
                  style={{ width: `${pct}%` }}
                />
                {/* Cutoff 19/60 line */}
                <div
                  className="absolute bottom-0 top-0 w-0.5 bg-amber-500"
                  style={{ left: `${cutoffPct}%` }}
                  title="Điểm liệt: 19/60"
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* Pass rule & fail reasons */}
      <div className="border-t border-slate-200/70 bg-white/60 px-6 py-4 dark:border-slate-700/70 dark:bg-slate-900/50">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1 text-xs">
            <p className="font-semibold text-slate-600 dark:text-slate-300">
              Điều kiện đỗ JLPT N3: Mỗi kỹ năng ≥ 19/60 và Tổng điểm ≥ 95/180.
            </p>
            {!result.passed && result.fail_reasons?.length > 0 && (
              <ul className="list-inside list-disc font-medium text-rose-600 dark:text-rose-400">
                {result.fail_reasons.map((reason, idx) => (
                  <li key={idx}>{reason}</li>
                ))}
              </ul>
            )}
          </div>
          {onRestart && (
            <button
              type="button"
              onClick={onRestart}
              className="rounded-xl bg-[#1d6ae5] px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-[#1557c0]"
            >
              Về danh sách đề thi
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
