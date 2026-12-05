import React, { useMemo, useState } from 'react';
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Eye,
  Filter,
  Flag,
  Highlighter,
  Languages,
  XCircle,
} from 'lucide-react';
import { sectionLabelVi, skillLabelVi } from '../lib/format';
import type {
  FinalJlptResult,
  GradedPassage,
  GradedQuestion,
  MondaiBreakdown,
  SectionCode,
  SectionResult,
} from '../types/api';
import { ChoukaiAudioPlayer } from './ChoukaiAudioPlayer';
import { JlptResultCertificate } from './JlptResultCertificate';
import { RichJapaneseText } from './RichJapaneseText';
import { StarPuzzleBuilder } from './StarPuzzleBuilder';

export type ReviewFilter = 'all' | 'wrong' | 'flagged';

interface SectionReviewPanelProps {
  examTitle: string;
  sectionResult: SectionResult;
  mondaiBreakdown: MondaiBreakdown[];
  gradedPassages: GradedPassage[];
  gradedQuestions: GradedQuestion[];
  nextSectionCode: SectionCode | null;
  finalJlptResult: FinalJlptResult | null;
  onStartNextSection?: (nextCode: SectionCode) => void;
  onExitToPicker?: () => void;
}

interface ReviewGroup {
  key: string;
  passage: GradedPassage | null;
  questions: GradedQuestion[];
}

export const SectionReviewPanel: React.FC<SectionReviewPanelProps> = ({
  examTitle,
  sectionResult,
  mondaiBreakdown,
  gradedPassages,
  gradedQuestions,
  nextSectionCode,
  finalJlptResult,
  onStartNextSection,
  onExitToPicker,
}) => {
  const [filterMode, setFilterMode] = useState<ReviewFilter>('all');
  const [showFurigana, setShowFurigana] = useState(true);
  const [activeEvidenceByPassage, setActiveEvidenceByPassage] = useState<
    Record<number, string>
  >({});

  const passageMap = useMemo(() => {
    const m = new Map<number, GradedPassage>();
    for (const p of gradedPassages) {
      m.set(p.id, p);
    }
    return m;
  }, [gradedPassages]);

  const wrongCount = useMemo(
    () => gradedQuestions.filter((q) => !q.is_correct).length,
    [gradedQuestions],
  );
  const flaggedCount = useMemo(
    () => gradedQuestions.filter((q) => q.is_flagged).length,
    [gradedQuestions],
  );

  const filteredQuestions = useMemo(() => {
    if (filterMode === 'wrong') return gradedQuestions.filter((q) => !q.is_correct);
    if (filterMode === 'flagged') return gradedQuestions.filter((q) => q.is_flagged);
    return gradedQuestions;
  }, [gradedQuestions, filterMode]);

  // Group consecutive questions sharing the same passage_id into Split-Pane blocks
  const reviewGroups = useMemo<ReviewGroup[]>(() => {
    const groups: ReviewGroup[] = [];
    for (const q of filteredQuestions) {
      const p = q.passage_id ? passageMap.get(q.passage_id) ?? null : null;
      const last = groups[groups.length - 1];
      if (p && last && last.passage?.id === p.id) {
        last.questions.push(q);
      } else if (!p && last && last.passage === null) {
        last.questions.push(q);
      } else {
        groups.push({
          key: p ? `p-${p.id}-${q.id}` : `np-${q.id}`,
          passage: p,
          questions: [q],
        });
      }
    }
    return groups;
  }, [filteredQuestions, passageMap]);

  const handleLocateEvidence = (passageId: number | null, quote: string) => {
    if (!passageId || !quote) return;
    setActiveEvidenceByPassage((prev) => ({ ...prev, [passageId]: quote }));
    const el = document.getElementById(`review-passage-${passageId}`);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    window.setTimeout(() => {
      document
        .getElementById('evidence-highlight')
        ?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 120);
  };

  const renderPassageCard = (p: GradedPassage, hideImage = false) => {
    const activeQuote = activeEvidenceByPassage[p.id];
    return (
      <div
        id={`review-passage-${p.id}`}
        className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-xs dark:border-slate-700 dark:bg-slate-900"
      >
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2.5 dark:border-slate-800">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-[#1E64D8] dark:text-sky-400" />
            <h3 className="text-sm font-bold text-[#0F172A] dark:text-white">
              {p.title || `Bài đọc / Hội thoại Mondai ${p.mondai_number}`}
            </h3>
          </div>
          {activeQuote && (
            <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-800 dark:bg-amber-900/50 dark:text-amber-300">
              <Highlighter className="h-3 w-3" /> Đang tô sáng dẫn chứng
            </span>
          )}
        </div>

        {p.media_image_url && !hideImage && (
          <img
            src={p.media_image_url}
            alt={p.title}
            className="mb-3 max-h-80 rounded-xl border border-[#E2E8F0] object-contain dark:border-slate-700"
          />
        )}

        {p.content_ja && (
          <RichJapaneseText
            text={p.content_ja}
            furiganaHtml={p.content_furigana_html}
            showFurigana={showFurigana}
            highlightQuote={activeQuote}
            enableWordClick
            className="text-[19px] leading-[2.05] text-[#0F172A] dark:text-slate-100"
          />
        )}

        {p.translation_vi && (
          <details className="mt-3 rounded-xl bg-[#F4F6FA] p-3 text-xs dark:bg-slate-800/70">
            <summary className="cursor-pointer font-bold text-[#1E64D8] dark:text-sky-400">
              Xem bản dịch tiếng Việt
            </summary>
            <p className="mt-2 whitespace-pre-wrap leading-relaxed text-slate-700 dark:text-slate-300">
              {p.translation_vi}
            </p>
          </details>
        )}

        {(p.transcript_ja || p.transcript_vi) && (
          <details className="mt-2 rounded-xl bg-indigo-50/60 p-3 text-xs dark:bg-indigo-950/30">
            <summary className="cursor-pointer font-bold text-indigo-700 dark:text-indigo-300">
              Xem Script nghe hiểu (JP / VI)
            </summary>
            {p.transcript_ja && (
              <RichJapaneseText
                text={p.transcript_ja}
                showFurigana={showFurigana}
                enableWordClick
                className="mt-2 text-sm leading-relaxed text-[#0F172A] dark:text-slate-200"
              />
            )}
            {p.transcript_vi && (
              <p className="mt-2 whitespace-pre-wrap border-t border-indigo-200/60 pt-2 leading-relaxed text-slate-600 dark:border-indigo-800 dark:text-slate-300">
                {p.transcript_vi}
              </p>
            )}
          </details>
        )}
      </div>
    );
  };

  const renderQuestionCard = (q: GradedQuestion) => {
    const linkedPassage = q.passage_id ? passageMap.get(q.passage_id) : undefined;
    const breakdown = q.option_breakdown ?? [];

    return (
      <div
        key={q.id}
        className={`rounded-2xl border bg-white p-5 shadow-xs dark:bg-slate-900 ${
          q.is_correct
            ? 'border-emerald-200 dark:border-emerald-900/60'
            : 'border-rose-200 dark:border-rose-900/60'
        }`}
      >
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-bold ${
                q.is_correct
                  ? 'bg-[#ECFDF5] text-[#059669] dark:bg-emerald-900/50 dark:text-emerald-300'
                  : 'bg-[#FEF2F2] text-[#DC2626] dark:bg-rose-900/50 dark:text-rose-300'
              }`}
            >
              {q.is_correct ? (
                <>
                  <CheckCircle2 className="h-3.5 w-3.5" /> Câu {q.question_number} · Đúng
                </>
              ) : (
                <>
                  <XCircle className="h-3.5 w-3.5" /> Câu {q.question_number} · Sai
                </>
              )}
            </span>
            <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              Mondai {q.mondai_number} · {skillLabelVi(q.skill_domain)}
            </span>
            {q.is_flagged && (
              <span className="inline-flex items-center gap-1 rounded-md bg-amber-100 px-2 py-0.5 text-[11px] font-bold text-amber-800 dark:bg-amber-900/40 dark:text-amber-300">
                <Flag className="h-3 w-3" /> Đã gắn cờ
              </span>
            )}
            {q.hide_option_text_in_exam && (
              <span className="rounded-md bg-indigo-100 px-2 py-0.5 text-[11px] font-semibold text-indigo-700 dark:bg-indigo-900/50 dark:text-indigo-300">
                Đã mở khóa đáp án chữ
              </span>
            )}
          </div>

          {q.evidence_quote_ja && q.passage_id && linkedPassage && (
            <button
              type="button"
              onClick={() => handleLocateEvidence(q.passage_id, q.evidence_quote_ja)}
              className="inline-flex items-center gap-1 rounded-lg bg-amber-100 px-2.5 py-1 text-xs font-bold text-amber-800 hover:bg-amber-200 dark:bg-amber-900/50 dark:text-amber-300"
            >
              <Eye className="h-3.5 w-3.5" /> Xem dẫn chứng
            </button>
          )}
        </div>

        {/* Audio (unlocked!) */}
        {q.audio_url && (
          <div className="mb-3">
            <ChoukaiAudioPlayer
              src={q.audio_url}
              isLiveExam={false}
              label={`Audio Câu ${q.question_number} (Đã mở khóa tua & A-B loop)`}
            />
          </div>
        )}

        {q.image_url && (
          <img
            src={q.image_url}
            alt={`Hình câu ${q.question_number}`}
            className="mb-3 max-h-72 rounded-xl border border-[#E2E8F0] object-contain dark:border-slate-700"
          />
        )}

        {/* Stem */}
        <RichJapaneseText
          text={q.stem_ja}
          furiganaHtml={q.stem_furigana_html}
          showFurigana={showFurigana}
          enableWordClick
          className="mb-3 text-[19px] font-medium leading-[2.0] text-[#0F172A] dark:text-white"
        />

        {/* Star Puzzle Correct Order */}
        {q.star_target_index !== null && (
          <div className="mb-3">
            <StarPuzzleBuilder
              options={q.options}
              starTargetIndex={q.star_target_index}
              starOrder={q.star_correct_order}
              selectedOption={q.selected_option}
              readOnly
              correctOption={q.correct_option}
              starCorrectOrder={q.star_correct_order}
            />
          </div>
        )}

        {/* Options (Full-width Mazii review rows) */}
        <div className="space-y-2">
          {q.options.map((opt, idx) => {
            const num = idx + 1;
            const isSelected = q.selected_option === num;
            const isCorrectOpt = q.correct_option === num;
            let cls =
              'border-slate-200/80 bg-[#f8fafc] text-slate-700 dark:border-slate-700 dark:bg-slate-800/60 dark:text-slate-300';
            if (isCorrectOpt) {
              cls =
                'border-emerald-400 bg-emerald-50 text-emerald-950 ring-1 ring-emerald-400/50 dark:border-emerald-600 dark:bg-emerald-950/50 dark:text-emerald-200';
            } else if (isSelected && !isCorrectOpt) {
              cls =
                'border-rose-400 bg-rose-50 text-rose-900 dark:border-rose-700 dark:bg-rose-950/40 dark:text-rose-200';
            }

            return (
              <div
                key={num}
                className={`flex items-center justify-between gap-2 rounded-xl border px-3.5 py-2.5 text-sm ${cls}`}
              >
                <div className="flex items-center gap-2.5">
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-white text-xs font-bold shadow-2xs dark:bg-slate-900/70">
                    {num}
                  </span>
                  <RichJapaneseText
                    inline
                    text={opt}
                    showFurigana={showFurigana}
                    enableWordClick
                    className="text-[15px] font-medium"
                  />
                </div>
                <div className="flex shrink-0 items-center gap-1.5 text-[11px] font-bold">
                  {isSelected && (
                    <span className="rounded bg-slate-900/10 px-1.5 py-0.5 dark:bg-white/10">
                      Bạn chọn
                    </span>
                  )}
                  {isCorrectOpt && (
                    <span className="text-emerald-700 dark:text-emerald-400">Đáp án đúng</span>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Mazii 3- or 4-Option Breakdown Table */}
        {breakdown.length > 0 && (
          <div className="mt-3 overflow-x-auto rounded-xl border border-[#E2E8F0] bg-[#F4F6FA]/60 dark:border-slate-700 dark:bg-slate-800/40">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#E2E8F0] bg-white/80 text-[11px] font-bold text-slate-500 dark:border-slate-700 dark:bg-slate-900/60 dark:text-slate-400">
                  <th className="px-3 py-2">#</th>
                  <th className="px-3 py-2">Chữ Nhật</th>
                  <th className="px-3 py-2">Kana</th>
                  <th className="px-3 py-2">Hán Việt</th>
                  <th className="px-3 py-2">Nghĩa Việt</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0] dark:divide-slate-700/70">
                {breakdown.map((item) => (
                  <tr
                    key={item.option_number}
                    className={
                      item.is_correct
                        ? 'bg-[#ECFDF5]/80 font-semibold text-emerald-950 dark:bg-emerald-950/30 dark:text-emerald-200'
                        : 'text-slate-700 dark:text-slate-300'
                    }
                  >
                    <td className="px-3 py-2 font-bold">
                      <span
                        className={`inline-flex h-5 w-5 items-center justify-center rounded-full text-[11px] ${
                          item.is_correct
                            ? 'bg-[#10B981] text-white'
                            : 'bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-200'
                        }`}
                      >
                        {item.option_number}
                      </span>
                    </td>
                    <td className="px-3 py-2">
                      <RichJapaneseText
                        inline
                        text={item.text}
                        showFurigana={false}
                        enableWordClick
                        className="font-bold"
                      />
                    </td>
                    <td className="px-3 py-2">
                      {item.reading_kana ? (
                        <RichJapaneseText inline text={item.reading_kana} enableWordClick />
                      ) : (
                        '—'
                      )}
                    </td>
                    <td className="px-3 py-2 font-semibold uppercase text-amber-700 dark:text-amber-300">
                      {item.han_viet || '—'}
                    </td>
                    <td className="px-3 py-2">{item.meaning_vi || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Evidence Quote + Explanation */}
        {(q.evidence_quote_ja || q.explanation_vi) && (
          <div className="mt-3 space-y-2 rounded-xl border border-amber-200/80 bg-amber-50/50 p-3.5 text-xs dark:border-amber-900/50 dark:bg-amber-950/20">
            {q.evidence_quote_ja && (
              <div>
                <span className="font-bold text-amber-800 dark:text-amber-300">
                  Dẫn chứng:{' '}
                </span>
                <span className="rounded bg-amber-200/70 px-1.5 py-0.5 font-medium text-slate-900 dark:bg-amber-400/25 dark:text-amber-100">
                  <RichJapaneseText inline text={q.evidence_quote_ja} enableWordClick />
                </span>
              </div>
            )}
            {q.explanation_vi && (
              <div className="leading-relaxed text-slate-700 dark:text-slate-200">
                <span className="font-bold text-[#1E64D8] dark:text-sky-400">Giải thích: </span>
                <RichJapaneseText inline mixedViJa enableWordClick text={q.explanation_vi} />
              </div>
            )}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-6">
      {finalJlptResult && (
        <JlptResultCertificate
          examTitle={examTitle}
          result={finalJlptResult}
          onRestart={onExitToPicker}
        />
      )}

      {/* Section Summary Header */}
      <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-xs dark:border-slate-700 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="rounded-full bg-[#1E64D8]/10 px-2.5 py-0.5 text-xs font-bold text-[#1E64D8] dark:bg-sky-900/50 dark:text-sky-300">
              Kết quả phần thi
            </span>
            <h2 className="mt-1 text-xl font-extrabold text-[#0F172A] dark:text-white">
              {sectionLabelVi(sectionResult.section_code)}
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Bấm trực tiếp vào từ tiếng Nhật hoặc bôi đen bất kỳ đoạn nào để tra từ Mazii &amp; lưu Flashcard!
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="rounded-xl bg-[#1E64D8]/10 px-4 py-2 text-center dark:bg-sky-950/50">
              <p className="text-[11px] font-semibold text-[#1E64D8] dark:text-sky-300">
                Điểm quy đổi
              </p>
              <p className="text-2xl font-black text-[#1E64D8] dark:text-sky-400">
                {sectionResult.scaled_score_60}
                <span className="text-sm font-medium"> / 60</span>
              </p>
            </div>
            <div className="rounded-xl bg-[#F4F6FA] px-4 py-2 text-center dark:bg-slate-800">
              <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
                Độ chính xác
              </p>
              <p className="text-2xl font-black text-[#0F172A] dark:text-white">
                {sectionResult.correct_count}/{sectionResult.total_count}
                <span className="ml-1.5 text-sm font-bold text-[#10B981] dark:text-emerald-400">
                  ({sectionResult.accuracy_pct.toFixed(0)}%)
                </span>
              </p>
            </div>
            <div className="rounded-xl bg-[#F4F6FA] px-4 py-2 text-center dark:bg-slate-800">
              <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
                TB / câu
              </p>
              <p className="text-xl font-bold text-slate-800 dark:text-slate-200">
                {sectionResult.avg_time_sec.toFixed(1)}s
              </p>
            </div>
          </div>
        </div>

        {/* Next Section CTA */}
        {nextSectionCode && onStartNextSection && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-[#ECFDF5] p-3.5 dark:border-emerald-800/60 dark:bg-emerald-950/30">
            <div>
              <p className="text-xs font-bold text-emerald-800 dark:text-emerald-300">
                Phần thi tiếp theo đã sẵn sàng
              </p>
              <p className="text-sm font-extrabold text-[#0F172A] dark:text-white">
                {sectionLabelVi(nextSectionCode)}
              </p>
            </div>
            <button
              type="button"
              onClick={() => onStartNextSection(nextSectionCode)}
              className="inline-flex items-center gap-2 rounded-xl bg-[#1d6ae5] px-4 py-2.5 text-sm font-bold text-white shadow-xs hover:bg-[#1557c0]"
            >
              Bắt Đầu Phần Thi Tiếp Theo <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* Mondai Breakdown Table */}
        {mondaiBreakdown.length > 0 && (
          <div className="mt-5 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#E2E8F0] text-slate-500 dark:border-slate-700 dark:text-slate-400">
                  <th className="py-2 pr-3 font-bold">Mondai</th>
                  <th className="py-2 pr-3 font-bold">Kỹ năng</th>
                  <th className="py-2 pr-3 font-bold">Số câu đúng</th>
                  <th className="py-2 pr-3 font-bold">Tỷ lệ</th>
                  <th className="py-2 font-bold">Trọng số</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {mondaiBreakdown.map((m) => (
                  <tr key={`${m.mondai_number}-${m.skill_domain}`}>
                    <td className="py-2 pr-3 font-bold text-slate-800 dark:text-slate-200">
                      Mondai {m.mondai_number}
                    </td>
                    <td className="py-2 pr-3 text-slate-600 dark:text-slate-300">
                      {skillLabelVi(m.skill_domain)}
                    </td>
                    <td className="py-2 pr-3 font-semibold">
                      {m.correct} / {m.total}
                    </td>
                    <td className="py-2 pr-3">
                      <span
                        className={`rounded-full px-2 py-0.5 font-bold ${
                          m.accuracy_pct >= 65
                            ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300'
                            : m.accuracy_pct >= 40
                              ? 'bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300'
                              : 'bg-rose-100 text-rose-700 dark:bg-rose-900/40 dark:text-rose-300'
                        }`}
                      >
                        {m.accuracy_pct.toFixed(0)}%
                      </span>
                    </td>
                    <td className="py-2 text-slate-500 dark:text-slate-400">
                      {m.earned_weight.toFixed(1)} / {m.max_weight.toFixed(1)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Review Controls Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E2E8F0] bg-white px-4 py-3 shadow-xs dark:border-slate-700 dark:bg-slate-900">
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setFilterMode('all')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
              filterMode === 'all'
                ? 'bg-[#1E64D8] text-white'
                : 'bg-[#F4F6FA] text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200'
            }`}
          >
            Tất cả ({gradedQuestions.length})
          </button>

          <button
            type="button"
            onClick={() => setFilterMode('wrong')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
              filterMode === 'wrong'
                ? 'bg-[#EF4444] text-white'
                : 'bg-[#F4F6FA] text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200'
            }`}
          >
            <Filter className="h-3.5 w-3.5" />
            Chỉ xem câu sai ({wrongCount})
          </button>

          <button
            type="button"
            onClick={() => setFilterMode('flagged')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
              filterMode === 'flagged'
                ? 'bg-amber-500 text-slate-900'
                : 'bg-[#F4F6FA] text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200'
            }`}
          >
            <Flag className="h-3.5 w-3.5" />
            Câu gắn cờ ({flaggedCount})
          </button>

          <button
            type="button"
            onClick={() => setShowFurigana((v) => !v)}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
              showFurigana
                ? 'bg-[#1E64D8]/10 text-[#1E64D8] ring-1 ring-[#1E64D8]/30 dark:bg-sky-900/50 dark:text-sky-300'
                : 'bg-[#F4F6FA] text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-200'
            }`}
          >
            <Languages className="h-3.5 w-3.5" />
            {showFurigana ? 'Furigana: Bật' : 'Furigana: Tắt'}
          </button>
        </div>

        {onExitToPicker && !nextSectionCode && (
          <button
            type="button"
            onClick={onExitToPicker}
            className="rounded-lg border border-[#E2E8F0] px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            Quay lại chọn đề
          </button>
        )}
      </div>

      {/* Grouped Graded Passages + Questions (Split-Pane when passage_id != null) */}
      <div className="space-y-5">
        {reviewGroups.length === 0 ? (
          <div className="rounded-2xl border border-[#E2E8F0] bg-white p-8 text-center text-sm text-slate-500 dark:border-slate-700 dark:bg-slate-900">
            {filterMode === 'wrong'
              ? 'Tuyệt vời! Không có câu sai nào trong phần này.'
              : filterMode === 'flagged'
                ? 'Không có câu nào được gắn cờ trong phần này.'
                : 'Không có câu hỏi nào để hiển thị.'}
          </div>
        ) : (
          reviewGroups.map((grp) => {
            const hasDuplicateListeningImage =
              Boolean(grp.passage?.media_image_url) &&
              grp.questions.some(
                (q) => q.image_url && q.image_url === grp.passage?.media_image_url,
              );
            const isRedundantEmptyPassage =
              Boolean(grp.passage) &&
              hasDuplicateListeningImage &&
              !grp.passage?.content_ja?.trim() &&
              !grp.passage?.translation_vi?.trim() &&
              !grp.passage?.transcript_ja?.trim() &&
              !grp.passage?.transcript_vi?.trim();

            if (grp.passage && !isRedundantEmptyPassage) {
              return (
                <div key={grp.key} className="grid grid-cols-1 gap-5 lg:grid-cols-12">
                  <div className="lg:col-span-6">
                    <div className="lg:sticky lg:top-24 lg:max-h-[calc(100vh-130px)] lg:overflow-y-auto lg:pr-1">
                      {renderPassageCard(grp.passage, hasDuplicateListeningImage)}
                    </div>
                  </div>
                  <div className="space-y-4 lg:col-span-6">
                    {grp.questions.map((q) => renderQuestionCard(q))}
                  </div>
                </div>
              );
            }
            return (
              <div key={grp.key} className="space-y-4">
                {grp.questions.map((q) => renderQuestionCard(q))}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
