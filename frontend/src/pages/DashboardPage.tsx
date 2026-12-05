import React, { useEffect, useState } from 'react';
import {
  Activity,
  ArrowLeft,
  Award,
  BookOpen,
  CheckCircle2,
  ClipboardCheck,
  Dumbbell,
  Flame,
  Headphones,
  Layers,
  Loader2,
  RefreshCw,
  ShieldAlert,
  XCircle,
} from 'lucide-react';
import { api } from '../lib/api';
import { formatDateTimeVi, skillLabelVi } from '../lib/format';
import type { DashboardSummaryResponse, SkillStat } from '../types/api';
import type { AppRoute } from '../components/TopNav';

interface DashboardPageProps {
  onNavigate: (route: AppRoute) => void;
  onSyncCounts?: (mistakesDue: number, quarantineCount: number) => void;
}

const RADAR_SKILLS = ['kanji', 'vocab', 'grammar', 'reading', 'listening'] as const;

const SkillRadarSvg: React.FC<{ stats: SkillStat[] }> = ({ stats }) => {
  const size = 260;
  const cx = size / 2;
  const cy = size / 2;
  const maxR = 88;
  const levels = [25, 50, 75, 100];

  const statMap = new Map<string, SkillStat>();
  for (const s of stats) {
    statMap.set(s.skill_domain.toLowerCase(), s);
  }

  const values = RADAR_SKILLS.map((key) => {
    const found = statMap.get(key);
    return found ? Math.min(100, Math.max(0, found.accuracy_pct)) : 0;
  });

  const getPoint = (index: number, pct: number) => {
    const angle = (Math.PI * 2 * index) / RADAR_SKILLS.length - Math.PI / 2;
    const r = (pct / 100) * maxR;
    return {
      x: cx + r * Math.cos(angle),
      y: cy + r * Math.sin(angle),
    };
  };

  const polygonPoints = values
    .map((val, idx) => {
      const p = getPoint(idx, Math.max(8, val));
      return `${p.x.toFixed(1)},${p.y.toFixed(1)}`;
    })
    .join(' ');

  return (
    <svg viewBox={`0 0 ${size} ${size}`} className="mx-auto h-64 w-64">
      {/* Concentric pentagons */}
      {levels.map((lvl) => {
        const pts = RADAR_SKILLS.map((_, idx) => {
          const p = getPoint(idx, lvl);
          return `${p.x.toFixed(1)},${p.y.toFixed(1)}`;
        }).join(' ');
        return (
          <polygon
            key={lvl}
            points={pts}
            fill="none"
            stroke="currentColor"
            strokeWidth="1"
            className="text-slate-200 dark:text-slate-700"
          />
        );
      })}

      {/* Axes */}
      {RADAR_SKILLS.map((skill, idx) => {
        const outer = getPoint(idx, 100);
        const labelPt = getPoint(idx, 122);
        return (
          <g key={skill}>
            <line
              x1={cx}
              y1={cy}
              x2={outer.x}
              y2={outer.y}
              stroke="currentColor"
              strokeWidth="1"
              className="text-slate-200 dark:text-slate-700"
            />
            <text
              x={labelPt.x}
              y={labelPt.y}
              textAnchor="middle"
              dominantBaseline="middle"
              className="fill-slate-600 text-[11px] font-bold dark:fill-slate-300"
            >
              {skillLabelVi(skill)}
            </text>
          </g>
        );
      })}

      {/* Data polygon */}
      <polygon
        points={polygonPoints}
        fill="rgba(29, 106, 229, 0.2)"
        stroke="#1d6ae5"
        strokeWidth="2.5"
      />
      {values.map((val, idx) => {
        const p = getPoint(idx, Math.max(8, val));
        return (
          <circle
            key={RADAR_SKILLS[idx]}
            cx={p.x}
            cy={p.y}
            r="4"
            className="fill-[#1d6ae5] stroke-white dark:fill-sky-400 dark:stroke-slate-900"
            strokeWidth="1.5"
          />
        );
      })}
    </svg>
  );
};

export const DashboardPage: React.FC<DashboardPageProps> = ({
  onNavigate,
  onSyncCounts,
}) => {
  const [data, setData] = useState<DashboardSummaryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSummary = () => {
    setLoading(true);
    setError(null);
    api
      .getDashboardSummary()
      .then((res) => {
        setData(res);
        onSyncCounts?.(
          res.srs_due_today.mistakes_due,
          res.totals.quarantine_questions,
        );
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : 'Không thể tải dữ liệu Dashboard');
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadSummary();
  }, []);

  if (loading) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center text-sky-600 dark:text-sky-400">
        <Loader2 className="mr-2 h-6 w-6 animate-spin" />
        <span className="text-sm font-semibold">Đang tải dữ liệu học tập JLPT N3...</span>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="mx-auto max-w-xl rounded-2xl border border-rose-200 bg-rose-50 p-6 text-center dark:border-rose-900 dark:bg-rose-950/30">
        <p className="text-sm font-bold text-rose-700 dark:text-rose-300">
          {error || 'Lỗi kết nối máy chủ'}
        </p>
        <button
          type="button"
          onClick={loadSummary}
          className="mt-3 inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-4 py-2 text-xs font-bold text-white hover:bg-rose-700"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Thử lại
        </button>
      </div>
    );
  }

  const { totals, skill_stats, predicted_jlpt, srs_due_today, recent_attempts } = data;

  const kpiCards = [
    {
      label: 'Đề thi Full Mock 3 phần',
      value: totals.full_mocks,
      sub: `${totals.section_packs} gói lẻ · ${totals.skill_drills} drill`,
      icon: <ClipboardCheck className="h-5 w-5 text-sky-600 dark:text-sky-400" />,
      bg: 'bg-sky-50 dark:bg-sky-950/40',
    },
    {
      label: 'Ngân hàng câu hỏi chuẩn',
      value: totals.active_questions.toLocaleString(),
      sub: `${totals.quarantine_questions} câu chờ duyệt`,
      icon: <Layers className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />,
      bg: 'bg-indigo-50 dark:bg-indigo-950/40',
    },
    {
      label: 'Từ vựng / Kanji / Ngữ pháp',
      value: (totals.vocab_cards + totals.kanji_entries + totals.grammar_points).toLocaleString(),
      sub: `${totals.vocab_cards} từ · ${totals.kanji_entries} kanji · ${totals.grammar_points} NP`,
      icon: <BookOpen className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />,
      bg: 'bg-emerald-50 dark:bg-emerald-950/40',
    },
    {
      label: 'Audio Nghe & Phát âm',
      value: totals.listening_clips.toLocaleString(),
      sub: 'Hỗ trợ tốc độ 0.75x - 1.5x & A-B',
      icon: <Headphones className="h-5 w-5 text-amber-600 dark:text-amber-400" />,
      bg: 'bg-amber-50 dark:bg-amber-950/40',
    },
  ];

  const forecastCols = [
    { label: 'Kiến thức ngôn ngữ', score: predicted_jlpt.col1_language },
    { label: 'Đọc hiểu (読解)', score: predicted_jlpt.col2_reading },
    { label: 'Nghe hiểu (聴解)', score: predicted_jlpt.col3_listening },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200/80 bg-white px-5 py-4 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
        <div>
          <h2 className="text-base font-extrabold text-slate-900 dark:text-white">
            Phân tích tổng quan JLPT N3
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Theo dõi năng lực 5 kỹ năng, dự báo điểm thi &amp; lịch sử làm bài.
          </p>
        </div>
        <button
          type="button"
          onClick={() => onNavigate('mock')}
          className="inline-flex items-center gap-1.5 rounded-xl bg-[#1d6ae5] px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-[#1557c0]"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Về danh sách Thi thử
        </button>
      </div>

      {/* KPI Bank Summary Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpiCards.map((c) => (
          <div
            key={c.label}
            className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                  {c.label}
                </p>
                <p className="mt-1 text-2xl font-black text-slate-900 dark:text-white">
                  {c.value}
                </p>
              </div>
              <div className={`rounded-xl p-2.5 ${c.bg}`}>{c.icon}</div>
            </div>
            <p className="mt-2 text-[11px] font-medium text-slate-500 dark:text-slate-400">
              {c.sub}
            </p>
          </div>
        ))}
      </div>

      {/* Quick Launch + SRS Due */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <button
          type="button"
          onClick={() => onNavigate('mock')}
          className="group flex items-center justify-between rounded-2xl bg-gradient-to-r from-[#1672d9] to-[#0d47a1] p-5 text-left text-white shadow-sm transition hover:shadow-md"
        >
          <div>
            <span className="rounded-full bg-white/20 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider">
              Chuẩn 140 phút
            </span>
            <h3 className="mt-2 text-lg font-extrabold">Thi thử JLPT N3 Full Mock</h3>
            <p className="mt-0.5 text-xs text-sky-100">
              3 phần riêng biệt, chấm điểm quy đổi /180 &amp; chế độ phòng thi.
            </p>
          </div>
          <ClipboardCheck className="h-10 w-10 shrink-0 text-white/80 transition group-hover:scale-110" />
        </button>

        <button
          type="button"
          onClick={() => onNavigate('drills')}
          className="group flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm transition hover:border-sky-400 hover:shadow dark:border-slate-800 dark:bg-slate-900"
        >
          <div>
            <span className="rounded-full bg-sky-100 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-sky-700 dark:bg-sky-900/50 dark:text-sky-300">
              5 kỹ năng + Speaking AI
            </span>
            <h3 className="mt-2 text-lg font-extrabold text-slate-900 dark:text-white">
              Luyện kỹ năng chuyên sâu
            </h3>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              Flashcard SRS, Ghép sao ★, Đọc hiểu Split-Pane, Nghe &amp; Phát âm Mora.
            </p>
          </div>
          <Dumbbell className="h-10 w-10 shrink-0 text-sky-500 transition group-hover:scale-110" />
        </button>

        <div className="flex flex-col justify-between rounded-2xl border border-amber-200 bg-gradient-to-br from-amber-50 to-white p-5 shadow-sm dark:border-amber-900/60 dark:from-amber-950/30 dark:to-slate-900">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Flame className="h-5 w-5 text-amber-500" />
              <h3 className="text-sm font-extrabold text-slate-900 dark:text-white">
                Nhắc ôn tập SRS hôm nay
              </h3>
            </div>
            {totals.quarantine_questions > 0 && (
              <button
                type="button"
                onClick={() => onNavigate('quarantine')}
                className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-bold text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300"
              >
                <ShieldAlert className="h-3 w-3 text-amber-500" />
                {totals.quarantine_questions} chờ duyệt
              </button>
            )}
          </div>
          <div className="mt-3 flex items-center gap-4">
            <button
              type="button"
              onClick={() => onNavigate('mistakes')}
              className="flex-1 rounded-xl border border-amber-300 bg-white px-3 py-2 text-left transition hover:border-amber-500 dark:border-amber-800 dark:bg-slate-900"
            >
              <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
                Lỗi sai đến hạn
              </p>
              <p className="text-xl font-black text-rose-600 dark:text-rose-400">
                {srs_due_today.mistakes_due}
              </p>
            </button>
            <button
              type="button"
              onClick={() => onNavigate('learning')}
              className="flex-1 rounded-xl border border-blue-200 bg-white px-3 py-2 text-left transition hover:border-[#1d6ae5] dark:border-sky-900 dark:bg-slate-900"
            >
              <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
                Flashcard đến hạn
              </p>
              <p className="text-xl font-black text-[#1d6ae5] dark:text-sky-400">
                {srs_due_today.flashcards_due}
              </p>
            </button>
          </div>
        </div>
      </div>

      {/* Proficiency Radar + JLPT Forecast */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* 5-skill Radar & Bars */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-5">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 dark:text-white">
              <Activity className="h-4 w-4 text-sky-600 dark:text-sky-400" />
              Năng lực 5 kỹ năng N3
            </h3>
            <span className="text-[11px] text-slate-400">% chính xác</span>
          </div>

          <SkillRadarSvg stats={skill_stats} />

          <div className="mt-2 space-y-2">
            {skill_stats.map((s) => (
              <div key={s.skill_domain} className="space-y-1 text-xs">
                <div className="flex justify-between font-semibold">
                  <span className="text-slate-700 dark:text-slate-200">
                    {skillLabelVi(s.skill_domain)}
                  </span>
                  <span className="text-slate-500 dark:text-slate-400">
                    {s.correct}/{s.attempted} ({s.accuracy_pct.toFixed(0)}%)
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                  <div
                    className="h-full rounded-full bg-sky-600 dark:bg-sky-400"
                    style={{ width: `${Math.min(100, s.accuracy_pct)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 3-Column JLPT Score Forecast */}
        <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-7">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="flex items-center gap-2 text-sm font-extrabold text-slate-900 dark:text-white">
                  <Award className="h-4 w-4 text-amber-500" />
                  Dự báo điểm thi JLPT N3
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Dựa trên {predicted_jlpt.basis_attempts} lượt làm bài gần nhất (Vạch vàng: điểm liệt 19/60, tổng đỗ 95/180)
                </p>
              </div>
              <span
                className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-extrabold ${
                  predicted_jlpt.predicted_pass
                    ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300'
                    : 'bg-rose-100 text-rose-700 dark:bg-rose-900/50 dark:text-rose-300'
                }`}
              >
                {predicted_jlpt.predicted_pass ? (
                  <>
                    <CheckCircle2 className="h-3.5 w-3.5" /> Dự kiến ĐỖ
                  </>
                ) : (
                  <>
                    <XCircle className="h-3.5 w-3.5" /> Chưa đạt ngưỡng đỗ
                  </>
                )}
              </span>
            </div>

            <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-3">
              {forecastCols.map((col) => {
                const pct = Math.min(100, (col.score / 60) * 100);
                const cutoffPct = (19 / 60) * 100;
                const passCol = col.score >= 19;
                return (
                  <div
                    key={col.label}
                    className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-700 dark:bg-slate-800/60"
                  >
                    <p className="text-xs font-semibold text-slate-600 dark:text-slate-300">
                      {col.label}
                    </p>
                    <p className="mt-2 text-3xl font-black text-slate-900 dark:text-white">
                      {col.score}
                      <span className="text-sm font-medium text-slate-400"> / 60</span>
                    </p>
                    <div className="relative mt-3 h-3 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
                      <div
                        className={`h-full rounded-full ${
                          passCol ? 'bg-sky-600 dark:bg-sky-400' : 'bg-rose-500'
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                      <div
                        className="absolute bottom-0 top-0 w-0.5 bg-amber-500"
                        style={{ left: `${cutoffPct}%` }}
                        title="Điểm liệt 19/60"
                      />
                    </div>
                    <p className="mt-1.5 text-[11px] font-medium text-slate-500 dark:text-slate-400">
                      {passCol ? 'Vượt ngưỡng liệt (19)' : 'Dưới ngưỡng liệt (19)'}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Total /180 progress bar */}
          <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-700 dark:bg-slate-800/50">
            <div className="flex items-baseline justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                Tổng điểm dự kiến
              </span>
              <span className="text-2xl font-black text-slate-900 dark:text-white">
                {predicted_jlpt.total}
                <span className="text-sm font-medium text-slate-400"> / 180 (Chuẩn đỗ: 95)</span>
              </span>
            </div>
            <div className="relative mt-2.5 h-3.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
              <div
                className={`h-full rounded-full ${
                  predicted_jlpt.total >= 95
                    ? 'bg-emerald-500'
                    : 'bg-amber-500'
                }`}
                style={{ width: `${Math.min(100, (predicted_jlpt.total / 180) * 100)}%` }}
              />
              <div
                className="absolute bottom-0 top-0 w-0.5 bg-rose-600"
                style={{ left: `${(95 / 180) * 100}%` }}
                title="Mốc đỗ 95/180"
              />
            </div>
          </div>
        </div>
      </div>

      {/* Recent Attempts Table */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <h3 className="mb-3 text-sm font-extrabold text-slate-900 dark:text-white">
          Lịch sử làm bài gần đây
        </h3>
        {recent_attempts.length === 0 ? (
          <p className="py-6 text-center text-xs text-slate-500">
            Chưa có lượt thi nào. Hãy bắt đầu một đề thi thử JLPT N3 hoặc luyện kỹ năng!
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-700 dark:text-slate-400">
                  <th className="py-2 pr-3 font-bold">Đề thi</th>
                  <th className="py-2 pr-3 font-bold">Loại</th>
                  <th className="py-2 pr-3 font-bold">Trạng thái</th>
                  <th className="py-2 pr-3 font-bold">Col 1 / Col 2 / Col 3</th>
                  <th className="py-2 pr-3 font-bold">Tổng</th>
                  <th className="py-2 font-bold">Thời gian</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {recent_attempts.map((a) => (
                  <tr key={a.attempt_id}>
                    <td className="py-2.5 pr-3 font-bold text-slate-800 dark:text-slate-100">
                      {a.exam_title}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-500 dark:text-slate-400">
                      {a.mode}
                    </td>
                    <td className="py-2.5 pr-3">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          a.status === 'completed'
                            ? a.passed
                              ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300'
                              : 'bg-rose-100 text-rose-700 dark:bg-rose-900/50 dark:text-rose-300'
                            : 'bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-300'
                        }`}
                      >
                        {a.status === 'completed'
                          ? a.passed === true
                            ? 'ĐỖ'
                            : a.passed === false
                              ? 'TRƯỢT'
                              : 'Hoàn thành'
                          : 'Đang làm'}
                      </span>
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-slate-700 dark:text-slate-300">
                      {a.col1_score ?? '—'} / {a.col2_score ?? '—'} / {a.col3_score ?? '—'}
                    </td>
                    <td className="py-2.5 pr-3 font-bold text-slate-900 dark:text-white">
                      {a.total_score !== null ? `${a.total_score}/180` : '—'}
                    </td>
                    <td className="py-2.5 text-slate-500 dark:text-slate-400">
                      {formatDateTimeVi(a.started_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
