import React, { useEffect, useMemo, useState } from 'react';
import {
  BookOpen,
  CheckCircle2,
  Clock,
  Headphones,
  Highlighter,
  Layers,
  Loader2,
  Mic,
  Play,
  RotateCw,
  Search,
  Sparkles,
  Star,
  Volume2,
  XCircle,
  Zap,
} from 'lucide-react';
import { api } from '../lib/api';
import {
  formatDuration,
  formatUserCategoryTag,
  playQuickAudio,
  skillLabelVi,
} from '../lib/format';
import type {
  DrillSkillDomain,
  ExamPassage,
  ExamQuestion,
  Flashcard,
  FlashcardCategory,
  GradedQuestion,
  GrammarEntry,
  SavedAnswer,
  SectionCode,
  SubmitSectionResponse,
} from '../types/api';
import { ChoukaiAudioPlayer } from '../components/ChoukaiAudioPlayer';
import { RichJapaneseText } from '../components/RichJapaneseText';
import { SectionReviewPanel } from '../components/SectionReviewPanel';
import { SpeakingLab } from '../components/SpeakingLab';
import { StarPuzzleBuilder } from '../components/StarPuzzleBuilder';

import type { FlashcardLaunchConfig } from '../components/FlashcardStudyView';

type DrillHubTab = 'vocab_srs' | 'grammar_star' | 'reading_split' | 'listening' | 'speaking';

interface SkillDrillHubPageProps {
  onLaunchFlashcards?: (config: FlashcardLaunchConfig) => void;
}

const CATEGORIES: ('ALL' | FlashcardCategory | 'SAVED')[] = [
  'ALL',
  'Hán Việt',
  'Thuần Nhật',
  'Katakana',
  'Phó từ',
  'Từ láy',
  'SAVED',
];

interface ActiveDrillSession {
  attemptId: number;
  sectionCode: SectionCode;
  skillDomain: DrillSkillDomain;
  passages: ExamPassage[];
  questions: ExamQuestion[];
}

export const SkillDrillHubPage: React.FC<SkillDrillHubPageProps> = ({
  onLaunchFlashcards,
}) => {
  const [activeTab, setActiveTab] = useState<DrillHubTab>('vocab_srs');
  const [immediateFeedback, setImmediateFeedback] = useState<boolean>(true);

  // Flashcard SRS state
  const [fcCategory, setFcCategory] = useState<'ALL' | FlashcardCategory | 'SAVED'>('ALL');
  const [fcDueOnly, setFcDueOnly] = useState(false);
  const [fcSearch, setFcSearch] = useState('');
  const [flashcards, setFlashcards] = useState<Flashcard[]>([]);
  const [fcTotal, setFcTotal] = useState(0);
  const [fcIdx, setFcIdx] = useState(0);
  const [fcFlipped, setFcFlipped] = useState(false);
  const [fcLoading, setFcLoading] = useState(false);

  // Grammar browser state
  const [grammarQuery, setGrammarQuery] = useState('');
  const [grammarList, setGrammarList] = useState<GrammarEntry[]>([]);
  const [grammarLoading, setGrammarLoading] = useState(false);

  // Listening Mondai filter
  const [listeningMondais, setListeningMondais] = useState<number[]>([1, 2, 3, 4, 5]);

  // Rapid drill / Reading / Star / Listening session
  const [drillSession, setDrillSession] = useState<ActiveDrillSession | null>(null);
  const [drillAnswers, setDrillAnswers] = useState<Record<number, SavedAnswer>>({});
  const [checkedByQid, setCheckedByQid] = useState<Record<number, GradedQuestion>>({});
  const [checkingQid, setCheckingQid] = useState<number | null>(null);
  const [drillReview, setDrillReview] = useState<SubmitSectionResponse | null>(null);
  const [generatingDrill, setGeneratingDrill] = useState(false);
  const [submittingDrill, setSubmittingDrill] = useState(false);
  const [drillError, setDrillError] = useState<string | null>(null);

  // Reading Split-Pane UI state
  const [readingFontSize, setReadingFontSize] = useState<number>(18);
  const [readingStopwatch, setReadingStopwatch] = useState<number>(0);
  const [activeEvidenceByPassage, setActiveEvidenceByPassage] = useState<
    Record<number, string>
  >({});

  // Load flashcards
  const loadFlashcards = async () => {
    setFcLoading(true);
    try {
      const res = await api.getFlashcards({
        category:
          fcCategory !== 'ALL' && fcCategory !== 'SAVED' ? fcCategory : undefined,
        saved_only: fcCategory === 'SAVED' ? true : undefined,
        due_only: fcDueOnly ? true : undefined,
        q: fcSearch.trim() || undefined,
        limit: 50,
      });
      setFlashcards(res.cards);
      setFcTotal(res.total);
      setFcIdx(0);
      setFcFlipped(false);
    } catch {
      // ignore
    } finally {
      setFcLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'vocab_srs') {
      void loadFlashcards();
    }
  }, [activeTab, fcCategory, fcDueOnly]);

  // Load grammar list
  const loadGrammar = async (q: string) => {
    setGrammarLoading(true);
    try {
      const res = await api.dictSearch(q.trim() || 'て', 'grammar', 30);
      setGrammarList(res.grammar);
    } catch {
      setGrammarList([]);
    } finally {
      setGrammarLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'grammar_star') {
      void loadGrammar(grammarQuery);
    }
  }, [activeTab]);

  // Reading stopwatch while reading session is active and not yet submitted
  useEffect(() => {
    if (
      activeTab !== 'reading_split' ||
      !drillSession ||
      drillSession.skillDomain !== 'reading' ||
      drillReview
    ) {
      return;
    }
    const id = window.setInterval(() => {
      setReadingStopwatch((s) => s + 1);
    }, 1000);
    return () => window.clearInterval(id);
  }, [activeTab, drillSession, drillReview]);

  const startCustomDrill = async (
    skillDomain: DrillSkillDomain,
    mondaiNumbers?: number[],
    limit = 10,
  ) => {
    setGeneratingDrill(true);
    setDrillError(null);
    setDrillReview(null);
    setCheckedByQid({});
    setActiveEvidenceByPassage({});
    setReadingStopwatch(0);

    try {
      const res = await api.generateDrill({
        skill_domain: skillDomain,
        mondai_numbers: mondaiNumbers ?? null,
        limit,
        immediate_feedback: immediateFeedback,
      });
      const ansMap: Record<number, SavedAnswer> = {};
      for (const q of res.questions) {
        ansMap[q.id] = {
          question_id: q.id,
          selected_option: null,
          star_order: null,
          is_flagged: false,
          time_spent_sec: 0,
        };
      }
      setDrillAnswers(ansMap);
      setDrillSession({
        attemptId: res.attempt_id,
        sectionCode: res.section_code,
        skillDomain,
        passages: res.passages,
        questions: res.questions,
      });
    } catch (err: unknown) {
      setDrillError(err instanceof Error ? err.message : 'Không thể tạo bài luyện tập');
    } finally {
      setGeneratingDrill(false);
    }
  };

  const checkSingleAnswer = async (
    questionId: number,
    selectedOption: number | null,
    starOrder: number[] | null,
  ) => {
    if (!drillSession || !immediateFeedback) return;
    setCheckingQid(questionId);
    try {
      const res = await api.checkDrillAnswer({
        attempt_id: drillSession.attemptId,
        question_id: questionId,
        selected_option: selectedOption,
        star_order: starOrder,
      });
      setCheckedByQid((prev) => ({
        ...prev,
        [questionId]: res.graded_question,
      }));
    } catch (err: unknown) {
      setDrillError(err instanceof Error ? err.message : 'Lỗi kiểm tra đáp án');
    } finally {
      setCheckingQid(null);
    }
  };

  const updateDrillAnswer = (
    qid: number,
    patch: Partial<SavedAnswer>,
    triggerImmediateCheck = false,
  ) => {
    const prevAns = drillAnswers[qid] ?? {
      question_id: qid,
      selected_option: null,
      star_order: null,
      is_flagged: false,
      time_spent_sec: 0,
    };
    const nextAns: SavedAnswer = { ...prevAns, ...patch };
    setDrillAnswers((prev) => ({
      ...prev,
      [qid]: nextAns,
    }));

    if (triggerImmediateCheck && immediateFeedback && nextAns.selected_option !== null) {
      void checkSingleAnswer(qid, nextAns.selected_option, nextAns.star_order);
    }
  };

  const submitCurrentDrill = async () => {
    if (!drillSession || submittingDrill) return;
    setSubmittingDrill(true);
    setDrillError(null);
    try {
      const res = await api.submitSection(drillSession.attemptId, {
        section_code: drillSession.sectionCode,
        answers: Object.values(drillAnswers),
      });
      setDrillReview(res);
    } catch (err: unknown) {
      setDrillError(err instanceof Error ? err.message : 'Lỗi khi nộp bài luyện tập');
    } finally {
      setSubmittingDrill(false);
    }
  };

  const handleRateFlashcard = async (cardId: number, quality: number) => {
    try {
      await api.reviewFlashcard(cardId, quality);
      setFcFlipped(false);
      if (fcIdx < flashcards.length - 1) {
        setFcIdx((i) => i + 1);
      } else {
        void loadFlashcards();
      }
    } catch {
      // ignore
    }
  };

  const currentCard = flashcards[fcIdx] ?? null;

  const tabs: { id: DrillHubTab; label: string; icon: React.ReactNode }[] = [
    {
      id: 'vocab_srs',
      label: 'Kanji & Từ vựng + SRS',
      icon: <Layers className="h-4 w-4" />,
    },
    {
      id: 'grammar_star',
      label: 'Ngữ pháp & Ghép Sao ★',
      icon: <Star className="h-4 w-4" />,
    },
    {
      id: 'reading_split',
      label: 'Đọc hiểu Split-Pane',
      icon: <BookOpen className="h-4 w-4" />,
    },
    {
      id: 'listening',
      label: 'Nghe hiểu Chuyên Sâu',
      icon: <Headphones className="h-4 w-4" />,
    },
    {
      id: 'speaking',
      label: 'Speaking Lab (Mora)',
      icon: <Mic className="h-4 w-4" />,
    },
  ];

  // Helper for Reading Split-Pane passage mapping
  const readingGradedPassageMap = useMemo(() => {
    const m = new Map<number, SubmitSectionResponse['graded_passages'][number]>();
    if (drillReview) {
      for (const p of drillReview.graded_passages) m.set(p.id, p);
    }
    return m;
  }, [drillReview]);

  const handleSwitchTab = (tab: DrillHubTab) => {
    setActiveTab(tab);
    setDrillSession(null);
    setDrillReview(null);
    setCheckedByQid({});
    setDrillError(null);
  };

  const renderImmediateFeedbackBlock = (q: ExamQuestion) => {
    const graded = checkedByQid[q.id];
    if (!graded) return null;
    const breakdown = graded.option_breakdown ?? [];

    return (
      <div className="mt-3 space-y-2.5 rounded-xl border border-[#E2E8F0] bg-[#F4F6FA]/70 p-3.5 text-xs dark:border-slate-700 dark:bg-slate-800/50">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-extrabold ${
              graded.is_correct
                ? 'bg-[#ECFDF5] text-[#059669] dark:bg-emerald-900/50 dark:text-emerald-300'
                : 'bg-[#FEF2F2] text-[#DC2626] dark:bg-rose-900/50 dark:text-rose-300'
            }`}
          >
            {graded.is_correct ? (
              <>
                <CheckCircle2 className="h-3.5 w-3.5" /> Chính xác! (Đáp án {graded.correct_option})
              </>
            ) : (
              <>
                <XCircle className="h-3.5 w-3.5" /> Sai rồi — Đáp án đúng là {graded.correct_option}
              </>
            )}
          </span>
        </div>

        {breakdown.length > 0 && (
          <div className="overflow-x-auto rounded-lg border border-[#E2E8F0] bg-white dark:border-slate-700 dark:bg-slate-900">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#E2E8F0] text-[11px] font-bold text-slate-500 dark:border-slate-700 dark:text-slate-400">
                  <th className="px-2.5 py-1.5">#</th>
                  <th className="px-2.5 py-1.5">Chữ Nhật</th>
                  <th className="px-2.5 py-1.5">Kana</th>
                  <th className="px-2.5 py-1.5">Hán Việt</th>
                  <th className="px-2.5 py-1.5">Nghĩa Việt</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {breakdown.map((b) => (
                  <tr
                    key={b.option_number}
                    className={
                      b.is_correct
                        ? 'bg-[#ECFDF5]/80 font-semibold text-emerald-950 dark:bg-emerald-950/30 dark:text-emerald-200'
                        : 'text-slate-700 dark:text-slate-300'
                    }
                  >
                    <td className="px-2.5 py-1.5 font-bold">{b.option_number}</td>
                    <td className="px-2.5 py-1.5">
                      <RichJapaneseText inline text={b.text} showFurigana={false} enableWordClick />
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

        {graded.explanation_vi && (
          <div className="leading-relaxed text-slate-700 dark:text-slate-200">
            <span className="font-bold text-[#1E64D8] dark:text-sky-400">Giải thích: </span>
            <RichJapaneseText inline mixedViJa enableWordClick text={graded.explanation_vi} />
          </div>
        )}
      </div>
    );
  };

  const renderDrillOptions = (q: ExamQuestion) => {
    const ans = drillAnswers[q.id]?.selected_option ?? null;
    const graded = checkedByQid[q.id];
    const isChecked = Boolean(graded);

    return (
      <div className="space-y-2">
        {q.options.map((opt, idx) => {
          const num = idx + 1;
          const isSelected = ans === num;
          const isCorrectOpt = graded?.correct_option === num;

          let cls =
            'border-slate-200/85 bg-white hover:border-[#1d6ae5]/55 hover:bg-blue-50/25 dark:border-slate-700 dark:bg-slate-900/60';
          if (isChecked) {
            if (isCorrectOpt) {
              cls =
                'border-emerald-500 bg-emerald-50 font-semibold text-emerald-950 dark:border-emerald-500 dark:bg-emerald-950/50 dark:text-emerald-200';
            } else if (isSelected && !isCorrectOpt) {
              cls =
                'border-rose-400 bg-rose-50 text-rose-900 dark:border-rose-600 dark:bg-rose-950/40 dark:text-rose-200';
            }
          } else if (isSelected) {
            cls =
              'border-[#1d6ae5] bg-[#eff6ff]/70 font-semibold text-slate-900 ring-1 ring-[#1d6ae5]/25 dark:border-sky-400 dark:bg-sky-950/50 dark:text-white';
          }

          return (
            <button
              key={num}
              type="button"
              disabled={checkingQid === q.id}
              onClick={() => updateDrillAnswer(q.id, { selected_option: num }, true)}
              className={`flex w-full items-center gap-3 rounded-xl border px-4 py-2.5 text-left text-sm transition ${cls}`}
            >
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                  isChecked && isCorrectOpt
                    ? 'bg-emerald-600 text-white'
                    : isChecked && isSelected && !isCorrectOpt
                      ? 'bg-rose-500 text-white'
                      : isSelected
                        ? 'bg-[#1d6ae5] text-white'
                        : 'bg-[#f1f5f9] text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {num}
              </span>
              {q.hide_option_text_in_exam && !isChecked ? (
                <span>Đáp án {num}</span>
              ) : (
                <RichJapaneseText
                  inline
                  text={opt}
                  showFurigana={isChecked}
                  enableWordClick={isChecked}
                />
              )}
            </button>
          );
        })}
      </div>
    );
  };

  return (
    <div className="space-y-5">
      {/* Sub-navigation tabs + Immediate Feedback Toggle */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-slate-200/80 bg-white p-2 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-1.5 overflow-x-auto">
          {tabs.map((t) => {
            const active = activeTab === t.id;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => handleSwitchTab(t.id)}
                className={`flex shrink-0 items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-bold transition ${
                  active
                    ? 'bg-[#1d6ae5] text-white shadow-xs'
                    : 'text-slate-600 hover:bg-[#f4f7fa] dark:text-slate-300 dark:hover:bg-slate-800'
                }`}
              >
                {t.icon}
                <span>{t.label}</span>
              </button>
            );
          })}
        </div>

        {activeTab !== 'speaking' && (
          <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-200/80 bg-[#f4f7fa] px-3 py-1.5 text-xs font-bold text-slate-800 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
            <input
              type="checkbox"
              checked={immediateFeedback}
              onChange={(e) => setImmediateFeedback(e.target.checked)}
              className="h-3.5 w-3.5 accent-[#1d6ae5]"
            />
            <span>Kiểm tra đáp án ngay</span>
          </label>
        )}
      </div>

      {drillError && (
        <div className="rounded-xl border border-rose-200 bg-[#FEF2F2] p-3 text-xs font-semibold text-rose-700 dark:border-rose-900 dark:bg-rose-950/30 dark:text-rose-300">
          {drillError}
        </div>
      )}

      {/* ==================== TAB 1: KANJI & VOCAB + FLASHCARD SRS ==================== */}
      {activeTab === 'vocab_srs' && (
        <div className="space-y-6">
          {/* Per-Mondai Drill Generator */}
          <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="flex items-center gap-2 text-base font-extrabold text-[#0F172A] dark:text-white">
                  <Zap className="h-4 w-4 text-amber-500" />
                  Luyện theo từng Mondai Kanji &amp; Từ vựng (M1–M5)
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Chọn từng Mondai riêng biệt hoặc tổng hợp. {immediateFeedback ? 'Đang bật: Chấm & hiện giải thích Mazii ngay khi bấm chọn.' : 'Chế độ nộp cả bài rồi chấm.'}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={generatingDrill}
                  onClick={() => void startCustomDrill('kanji', [1], 10)}
                  className="rounded-xl border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-1.5 text-xs font-bold text-[#0F172A] hover:border-[#1E64D8] hover:text-[#1E64D8] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  M1: Đọc Kanji
                </button>
                <button
                  type="button"
                  disabled={generatingDrill}
                  onClick={() => void startCustomDrill('kanji', [2], 10)}
                  className="rounded-xl border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-1.5 text-xs font-bold text-[#0F172A] hover:border-[#1E64D8] hover:text-[#1E64D8] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  M2: Viết Kanji
                </button>
                <button
                  type="button"
                  disabled={generatingDrill}
                  onClick={() => void startCustomDrill('vocab', [3], 10)}
                  className="rounded-xl border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-1.5 text-xs font-bold text-[#0F172A] hover:border-[#1E64D8] hover:text-[#1E64D8] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  M3: Ngữ cảnh
                </button>
                <button
                  type="button"
                  disabled={generatingDrill}
                  onClick={() => void startCustomDrill('vocab', [4], 10)}
                  className="rounded-xl border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-1.5 text-xs font-bold text-[#0F172A] hover:border-[#1E64D8] hover:text-[#1E64D8] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  M4: Đồng nghĩa
                </button>
                <button
                  type="button"
                  disabled={generatingDrill}
                  onClick={() => void startCustomDrill('vocab', [5], 10)}
                  className="rounded-xl border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-1.5 text-xs font-bold text-[#0F172A] hover:border-[#1E64D8] hover:text-[#1E64D8] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  M5: Cách dùng
                </button>
                <button
                  type="button"
                  disabled={generatingDrill}
                  onClick={() => void startCustomDrill('kanji', [1, 2], 12)}
                  className="rounded-xl bg-[#1E64D8] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-[#1752B5] disabled:opacity-50"
                >
                  Kanji (M1–2)
                </button>
                <button
                  type="button"
                  disabled={generatingDrill}
                  onClick={() => void startCustomDrill('vocab', [3, 4, 5], 15)}
                  className="rounded-xl bg-indigo-600 px-3.5 py-1.5 text-xs font-bold text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  Từ vựng (M3–5)
                </button>
              </div>
            </div>
          </div>

          {/* Active Rapid Drill Runner / Review */}
          {drillSession && !drillReview && (
            <div className="space-y-4 rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3 dark:border-slate-800">
                <h3 className="text-sm font-extrabold text-[#0F172A] dark:text-white">
                  Bài luyện {skillLabelVi(drillSession.skillDomain)} ({drillSession.questions.length} câu)
                </h3>
                <button
                  type="button"
                  disabled={submittingDrill}
                  onClick={() => void submitCurrentDrill()}
                  className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white hover:bg-emerald-700"
                >
                  {submittingDrill ? 'Đang chấm...' : 'Nộp bài & Tổng kết'}
                </button>
              </div>

              <div className="space-y-4">
                {drillSession.questions.map((q) => {
                  const isChecked = Boolean(checkedByQid[q.id]);
                  return (
                    <div
                      key={q.id}
                      className="rounded-xl border border-[#E2E8F0] p-4 dark:border-slate-800"
                    >
                      <div className="mb-3 text-[18px] font-medium leading-[2.0] text-[#0F172A] dark:text-white">
                        <span className="mr-2 font-sans text-xs font-bold text-[#1E64D8]">
                          Câu {q.question_number} (M{q.mondai_number}).
                        </span>
                        <RichJapaneseText
                          inline
                          text={q.stem_ja}
                          showFurigana={false}
                          enableWordClick={isChecked}
                        />
                      </div>
                      {renderDrillOptions(q)}
                      {renderImmediateFeedbackBlock(q)}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {drillReview && (
            <SectionReviewPanel
              examTitle="Bài luyện tập Kanji & Từ vựng"
              sectionResult={drillReview.section_result}
              mondaiBreakdown={drillReview.mondai_breakdown}
              gradedPassages={drillReview.graded_passages}
              gradedQuestions={drillReview.graded_questions}
              nextSectionCode={null}
              finalJlptResult={null}
              onExitToPicker={() => {
                setDrillSession(null);
                setDrillReview(null);
                setCheckedByQid({});
              }}
            />
          )}

          {/* Flashcard SRS Deck */}
          <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-extrabold text-slate-900 dark:text-white">
                  Flashcard SRS Từ vựng N3 ({fcTotal} thẻ)
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Bấm vào thẻ để lật mặt sau và đánh giá SM-2, hoặc mở chế độ học FlashCard toàn màn hình chuẩn Mazii.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {onLaunchFlashcards && (
                  <button
                    type="button"
                    onClick={() =>
                      onLaunchFlashcards({
                        title: fcCategory === 'ALL' ? 'Từ vựng N3' : fcCategory === 'SAVED' ? 'Đã lưu' : fcCategory,
                        category:
                          fcCategory !== 'ALL' && fcCategory !== 'SAVED' ? fcCategory : undefined,
                        savedOnly: fcCategory === 'SAVED',
                        dueOnly: fcDueOnly,
                        initialCards: flashcards.length > 0 ? flashcards : undefined,
                      })
                    }
                    className="inline-flex items-center gap-1.5 rounded-xl bg-[#1d6ae5] px-3.5 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-[#1557c0]"
                  >
                    <Layers className="h-3.5 w-3.5" /> Mở FlashCard toàn màn hình
                  </button>
                )}
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    void loadFlashcards();
                  }}
                  className="relative flex items-center"
                >
                  <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-slate-400" />
                  <input
                    type="text"
                    value={fcSearch}
                    onChange={(e) => setFcSearch(e.target.value)}
                    placeholder="Lọc từ..."
                    className="rounded-lg border border-[#E2E8F0] bg-[#F4F6FA] py-1.5 pl-8 pr-3 text-xs dark:border-slate-700 dark:bg-slate-800"
                  />
                </form>

                <label className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#E2E8F0] px-2.5 py-1.5 text-xs font-semibold dark:border-slate-700">
                  <input
                    type="checkbox"
                    checked={fcDueOnly}
                    onChange={(e) => setFcDueOnly(e.target.checked)}
                    className="accent-[#1E64D8]"
                  />
                  Chỉ thẻ đến hạn
                </label>
              </div>
            </div>

            {/* Category filter chips */}
            <div className="mt-3 flex flex-wrap gap-1.5">
              {CATEGORIES.map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setFcCategory(cat)}
                  className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                    fcCategory === cat
                      ? 'bg-[#1E64D8] text-white'
                      : 'bg-[#F4F6FA] text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  {cat === 'ALL' ? 'Tất cả' : cat === 'SAVED' ? 'Đã lưu' : cat}
                </button>
              ))}
            </div>

            {/* Card Viewer */}
            <div className="mt-5">
              {fcLoading ? (
                <div className="flex justify-center py-12 text-[#1E64D8]">
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Đang tải Flashcard...
                </div>
              ) : !currentCard ? (
                <p className="py-10 text-center text-sm text-slate-500">
                  Không có thẻ nào khớp bộ lọc hiện tại.
                </p>
              ) : (
                <div className="mx-auto max-w-xl space-y-4">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span>
                      Thẻ {fcIdx + 1} / {flashcards.length}
                    </span>
                    <span>
                      Lặp: {currentCard.srs_repetitions} · Chu kỳ:{' '}
                      {currentCard.srs_interval_days} ngày
                    </span>
                  </div>

                  {/* Flip Card */}
                  <div
                    onClick={() => setFcFlipped((f) => !f)}
                    className="min-h-[240px] cursor-pointer rounded-2xl border-2 border-[#E2E8F0] bg-gradient-to-br from-white to-[#F4F6FA] p-6 shadow-sm transition hover:border-[#1E64D8] dark:border-slate-700 dark:from-slate-800 dark:to-slate-900"
                  >
                    {!fcFlipped ? (
                      <div className="flex h-full min-h-[190px] flex-col items-center justify-center text-center">
                        <span className="mb-2 rounded-full bg-[#1d6ae5]/10 px-2.5 py-0.5 text-[11px] font-bold text-[#1d6ae5] dark:bg-sky-900/50 dark:text-sky-300">
                          {formatUserCategoryTag(currentCard.category_tags) ||
                            currentCard.jlpt_level ||
                            'N3'}
                        </span>
                        <RichJapaneseText
                          text={currentCard.word_ja}
                          className="text-4xl font-extrabold text-[#0F172A] dark:text-white"
                        />
                        {currentCard.audio_url && (
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              playQuickAudio(currentCard.audio_url);
                            }}
                            className="mt-4 inline-flex items-center gap-1.5 rounded-full bg-[#1E64D8] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-[#1752B5]"
                          >
                            <Volume2 className="h-4 w-4" /> Nghe phát âm
                          </button>
                        )}
                        <p className="mt-4 inline-flex items-center gap-1 text-[11px] text-slate-400">
                          <RotateCw className="h-3 w-3" /> Bấm vào thẻ để xem nghĩa
                        </p>
                      </div>
                    ) : (
                      <div className="space-y-3 text-center">
                        <div className="flex items-center justify-center gap-2">
                          <RichJapaneseText
                            inline
                            enableWordClick
                            text={currentCard.word_ja}
                            className="text-2xl font-bold text-[#1E64D8] dark:text-sky-400"
                          />
                          <RichJapaneseText
                            inline
                            text={`[${currentCard.reading_kana}]`}
                            className="text-base text-slate-500"
                          />
                          {currentCard.han_viet && (
                            <span className="rounded bg-amber-100 px-2 py-0.5 text-xs font-bold uppercase text-amber-800 dark:bg-amber-900/50 dark:text-amber-300">
                              {currentCard.han_viet}
                            </span>
                          )}
                        </div>
                        <p className="text-lg font-extrabold text-[#0F172A] dark:text-white">
                          {currentCard.meaning_vi || currentCard.meaning_en}
                        </p>
                        {currentCard.example_ja && (
                          <div className="rounded-xl bg-white/90 p-3 text-left text-xs dark:bg-slate-950/50">
                            <div className="flex items-center justify-between gap-2">
                              <RichJapaneseText
                                enableWordClick
                                text={currentCard.example_ja}
                                className="font-medium text-slate-800 dark:text-slate-200"
                              />
                              {currentCard.example_audio_url && (
                                <button
                                  type="button"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    playQuickAudio(currentCard.example_audio_url);
                                  }}
                                  className="shrink-0 text-[#1E64D8]"
                                >
                                  <Volume2 className="h-4 w-4" />
                                </button>
                              )}
                            </div>
                            {currentCard.example_vi && (
                              <p className="mt-1 text-slate-500 dark:text-slate-400">
                                {currentCard.example_vi}
                              </p>
                            )}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {/* SM-2 Rating Buttons */}
                  <div className="grid grid-cols-4 gap-2">
                    {[
                      { q: 1, label: 'Quên', cls: 'bg-rose-600 hover:bg-rose-700 text-white' },
                      { q: 3, label: 'Khó', cls: 'bg-amber-500 hover:bg-amber-600 text-white' },
                      { q: 4, label: 'Tốt', cls: 'bg-[#1E64D8] hover:bg-[#1752B5] text-white' },
                      { q: 5, label: 'Dễ', cls: 'bg-emerald-600 hover:bg-emerald-700 text-white' },
                    ].map((btn) => (
                      <button
                        key={btn.q}
                        type="button"
                        onClick={() => void handleRateFlashcard(currentCard.id, btn.q)}
                        className={`rounded-xl py-2.5 text-xs font-extrabold shadow-xs transition ${btn.cls}`}
                      >
                        {btn.label}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ==================== TAB 2: GRAMMAR & STAR PUZZLE ==================== */}
      {activeTab === 'grammar_star' && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <div>
              <h2 className="flex items-center gap-2 text-base font-extrabold text-[#0F172A] dark:text-white">
                <Star className="h-4 w-4 fill-amber-400 text-amber-500" />
                Luyện Ngữ pháp theo Mondai (M1–M3) &amp; Ghép Sao ★
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Chọn Mondai 1 (Ngữ pháp câu), Mondai 2 (Sắp xếp ★), hoặc Mondai 3 (Ngữ pháp đoạn văn).
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={generatingDrill}
                onClick={() => void startCustomDrill('grammar', [1], 10)}
                className="rounded-xl border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-1.5 text-xs font-bold text-[#0F172A] hover:border-[#1E64D8] hover:text-[#1E64D8] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              >
                M1: Ngữ pháp câu
              </button>
              <button
                type="button"
                disabled={generatingDrill}
                onClick={() => void startCustomDrill('star_puzzle', [2], 10)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-amber-400 px-3.5 py-1.5 text-xs font-extrabold text-slate-900 hover:bg-amber-500"
              >
                <Star className="h-3.5 w-3.5" /> M2: Ghép Sao ★
              </button>
              <button
                type="button"
                disabled={generatingDrill}
                onClick={() => void startCustomDrill('grammar', [3], 10)}
                className="rounded-xl border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-1.5 text-xs font-bold text-[#0F172A] hover:border-[#1E64D8] hover:text-[#1E64D8] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              >
                M3: Ngữ pháp đoạn văn
              </button>
              <button
                type="button"
                disabled={generatingDrill}
                onClick={() => void startCustomDrill('grammar', [1, 2, 3], 12)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#1E64D8] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-[#1752B5]"
              >
                <Sparkles className="h-3.5 w-3.5" /> Tổng hợp M1–3
              </button>
            </div>
          </div>

          {drillSession && !drillReview && (
            <div className="space-y-4 rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3 dark:border-slate-800">
                <h3 className="text-sm font-extrabold text-[#0F172A] dark:text-white">
                  {skillLabelVi(drillSession.skillDomain)} ({drillSession.questions.length} câu)
                </h3>
                <button
                  type="button"
                  disabled={submittingDrill}
                  onClick={() => void submitCurrentDrill()}
                  className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white hover:bg-emerald-700"
                >
                  {submittingDrill ? 'Đang chấm...' : 'Nộp bài & Tổng kết'}
                </button>
              </div>

              {drillSession.passages.length > 0 && (
                <div className="space-y-3">
                  {drillSession.passages.map((p) => (
                    <div
                      key={p.id}
                      className="rounded-xl border border-[#E2E8F0] bg-[#F4F6FA] p-4 dark:border-slate-700 dark:bg-slate-800/60"
                    >
                      <p className="mb-2 text-xs font-bold uppercase text-[#1E64D8] dark:text-sky-400">
                        {p.title || `Đoạn văn Mondai ${p.mondai_number}`}
                      </p>
                      <RichJapaneseText
                        text={p.content_ja}
                        showFurigana={false}
                        enableWordClick={false}
                        className="text-[18px] leading-[2.0] text-[#0F172A] dark:text-slate-100"
                      />
                    </div>
                  ))}
                </div>
              )}

              {drillSession.questions.map((q) => {
                const ans = drillAnswers[q.id];
                const isChecked = Boolean(checkedByQid[q.id]);
                return (
                  <div
                    key={q.id}
                    className="space-y-3 rounded-xl border border-[#E2E8F0] p-4 dark:border-slate-800"
                  >
                    <div className="text-[18px] font-medium leading-[2.0] text-[#0F172A] dark:text-white">
                      <span className="mr-2 font-sans text-xs font-bold text-[#1E64D8]">
                        Câu {q.question_number}.
                      </span>
                      <RichJapaneseText
                        inline
                        text={q.stem_ja}
                        showFurigana={false}
                        enableWordClick={isChecked}
                      />
                    </div>

                    {q.star_target_index !== null ? (
                      <div className="space-y-2">
                        <StarPuzzleBuilder
                          options={q.options}
                          starTargetIndex={q.star_target_index}
                          starOrder={ans?.star_order ?? null}
                          selectedOption={ans?.selected_option ?? null}
                          onChange={(nextOrder, nextSelected) =>
                            updateDrillAnswer(
                              q.id,
                              {
                                star_order: nextOrder.length ? nextOrder : null,
                                selected_option: nextSelected,
                              },
                              false,
                            )
                          }
                        />
                        {immediateFeedback && (
                          <div className="flex justify-end">
                            <button
                              type="button"
                              disabled={ans?.selected_option == null || checkingQid === q.id}
                              onClick={() =>
                                void checkSingleAnswer(
                                  q.id,
                                  ans?.selected_option ?? null,
                                  ans?.star_order ?? null,
                                )
                              }
                              className="rounded-lg bg-[#1E64D8] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#1752B5] disabled:opacity-40"
                            >
                              Kiểm tra câu ★ này
                            </button>
                          </div>
                        )}
                      </div>
                    ) : (
                      renderDrillOptions(q)
                    )}

                    {renderImmediateFeedbackBlock(q)}
                  </div>
                );
              })}
            </div>
          )}

          {drillReview && (
            <SectionReviewPanel
              examTitle="Bài luyện Ngữ pháp & Ghép sao ★"
              sectionResult={drillReview.section_result}
              mondaiBreakdown={drillReview.mondai_breakdown}
              gradedPassages={drillReview.graded_passages}
              gradedQuestions={drillReview.graded_questions}
              nextSectionCode={null}
              finalJlptResult={null}
              onExitToPicker={() => {
                setDrillSession(null);
                setDrillReview(null);
                setCheckedByQid({});
              }}
            />
          )}

          {/* N3 Grammar Browser */}
          <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <h3 className="text-sm font-extrabold text-[#0F172A] dark:text-white">
                Kho Ngữ pháp JLPT N3
              </h3>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  void loadGrammar(grammarQuery);
                }}
                className="flex items-center gap-2"
              >
                <input
                  type="text"
                  value={grammarQuery}
                  onChange={(e) => setGrammarQuery(e.target.value)}
                  placeholder="Tìm mẫu ngữ pháp (vd: わけ, ように)..."
                  className="rounded-lg border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-800"
                />
                <button
                  type="submit"
                  className="rounded-lg bg-[#1E64D8] px-3 py-1.5 text-xs font-bold text-white"
                >
                  Tìm
                </button>
              </form>
            </div>

            {grammarLoading ? (
              <div className="flex justify-center py-8 text-[#1E64D8]">
                <Loader2 className="h-5 w-5 animate-spin" />
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                {grammarList.map((g) => (
                  <div
                    key={g.id}
                    className="rounded-xl border border-[#E2E8F0] p-3.5 dark:border-slate-800"
                  >
                    <RichJapaneseText
                      enableWordClick
                      text={g.pattern_ja}
                      className="text-base font-bold text-[#1E64D8] dark:text-indigo-400"
                    />
                    <p className="mt-1 text-xs font-bold text-[#0F172A] dark:text-slate-100">
                      {g.meaning_vi}
                    </p>
                    {g.formation_rule && (
                      <div className="mt-1.5 rounded bg-[#F4F6FA] px-2 py-1 text-[11px] text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                        <RichJapaneseText inline text={g.formation_rule} enableWordClick />
                      </div>
                    )}
                    {g.examples?.[0] && (
                      <RichJapaneseText
                        enableWordClick
                        text={`・${g.examples[0].ja}`}
                        className="mt-2 text-xs text-slate-600 dark:text-slate-300"
                      />
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* ==================== TAB 3: READING SPLIT-PANE ==================== */}
      {activeTab === 'reading_split' && (
        <div className="space-y-4">
          {/* Top toolbar */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#E2E8F0] bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <div>
              <h2 className="text-base font-extrabold text-[#0F172A] dark:text-white">
                Đọc hiểu JLPT N3 Split-Pane (M4–M7)
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Bài đọc ghim cố định bên trái, câu hỏi cuộn bên phải. Chọn từng Mondai hoặc luyện tổng hợp!
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <div className="flex items-center gap-1 rounded-lg border border-[#E2E8F0] px-2 py-1 text-xs dark:border-slate-700">
                <button
                  type="button"
                  onClick={() => setReadingFontSize((s) => Math.max(14, s - 1))}
                  className="px-1.5 font-bold hover:text-[#1E64D8]"
                >
                  A-
                </button>
                <span className="px-1 text-[11px] text-slate-400">{readingFontSize}px</span>
                <button
                  type="button"
                  onClick={() => setReadingFontSize((s) => Math.min(24, s + 1))}
                  className="px-1.5 font-bold hover:text-[#1E64D8]"
                >
                  A+
                </button>
              </div>

              {drillSession && (
                <span className="inline-flex items-center gap-1 rounded-lg bg-[#1E64D8]/10 px-3 py-1.5 font-mono text-xs font-bold text-[#1E64D8] dark:bg-sky-950/50 dark:text-sky-300">
                  <Clock className="h-3.5 w-3.5" /> {formatDuration(readingStopwatch)}
                </span>
              )}

              {[
                { m: [4], label: 'M4: Đoạn ngắn' },
                { m: [5], label: 'M5: Trung văn' },
                { m: [6], label: 'M6: Trường văn' },
                { m: [7], label: 'M7: Tìm thông tin' },
              ].map((item) => (
                <button
                  key={item.label}
                  type="button"
                  disabled={generatingDrill}
                  onClick={() => void startCustomDrill('reading', item.m, 6)}
                  className="rounded-xl border border-[#E2E8F0] bg-[#F4F6FA] px-3 py-1.5 text-xs font-bold text-[#0F172A] hover:border-[#1E64D8] hover:text-[#1E64D8] dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  {item.label}
                </button>
              ))}

              <button
                type="button"
                disabled={generatingDrill}
                onClick={() => void startCustomDrill('reading', [4, 5, 6, 7], 8)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#1E64D8] px-4 py-1.5 text-xs font-bold text-white hover:bg-[#1752B5]"
              >
                {generatingDrill ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Play className="h-3.5 w-3.5" />
                )}
                Tổng hợp M4–M7
              </button>
            </div>
          </div>

          {drillSession && (
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
              {/* Left Sticky Passages */}
              <div className="lg:col-span-6">
                <div className="sticky top-24 max-h-[calc(100vh-130px)] space-y-4 overflow-y-auto pr-1">
                  {drillSession.passages.length === 0 ? (
                    <div className="rounded-2xl border border-[#E2E8F0] bg-white p-6 text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900">
                      Câu hỏi đọc hiểu ngắn (không có đoạn văn tách riêng).
                    </div>
                  ) : (
                    drillSession.passages.map((p) => {
                      const gradedP = readingGradedPassageMap.get(p.id);
                      const quote = activeEvidenceByPassage[p.id];

                      return (
                        <div
                          key={p.id}
                          id={`split-passage-${p.id}`}
                          className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
                        >
                          <div className="mb-2 flex items-center justify-between gap-2">
                            <h3 className="text-xs font-bold uppercase tracking-wider text-[#1E64D8] dark:text-sky-400">
                              {p.title || `Bài đọc Mondai ${p.mondai_number}`}
                            </h3>
                            {quote && (
                              <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                                <Highlighter className="h-3 w-3" /> Dẫn chứng
                              </span>
                            )}
                          </div>
                          {p.media_image_url && (
                            <img
                              src={p.media_image_url}
                              alt={p.title}
                              className="mb-3 max-h-80 rounded-xl border border-[#E2E8F0] object-contain dark:border-slate-700"
                            />
                          )}
                          <div style={{ fontSize: `${readingFontSize}px` }}>
                            <RichJapaneseText
                              text={gradedP?.content_ja ?? p.content_ja}
                              furiganaHtml={gradedP?.content_furigana_html}
                              showFurigana={Boolean(drillReview)}
                              highlightQuote={quote}
                              enableWordClick={Boolean(drillReview)}
                              className="leading-[2.05] text-[#0F172A] dark:text-slate-100"
                            />
                          </div>
                          {gradedP?.translation_vi && (
                            <details className="mt-3 rounded-xl bg-[#F4F6FA] p-3 text-xs dark:bg-slate-800">
                              <summary className="cursor-pointer font-bold text-[#1E64D8] dark:text-sky-400">
                                Bản dịch tiếng Việt
                              </summary>
                              <p className="mt-2 whitespace-pre-wrap leading-relaxed text-slate-700 dark:text-slate-300">
                                {gradedP.translation_vi}
                              </p>
                            </details>
                          )}
                        </div>
                      );
                    })
                  )}
                </div>
              </div>

              {/* Right Questions */}
              <div className="space-y-4 lg:col-span-6">
                {!drillReview ? (
                  <>
                    {drillSession.questions.map((q) => {
                      const isChecked = Boolean(checkedByQid[q.id]);
                      return (
                        <div
                          key={q.id}
                          className="rounded-2xl border border-[#E2E8F0] bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900"
                        >
                          <div className="mb-3 text-[17px] font-medium leading-[1.9] text-[#0F172A] dark:text-white">
                            <span className="mr-2 font-sans text-xs font-bold text-[#1E64D8]">
                              Câu {q.question_number}.
                            </span>
                            <RichJapaneseText
                              inline
                              text={q.stem_ja}
                              showFurigana={false}
                              enableWordClick={isChecked}
                            />
                          </div>
                          {renderDrillOptions(q)}
                          {renderImmediateFeedbackBlock(q)}
                        </div>
                      );
                    })}
                    <button
                      type="button"
                      disabled={submittingDrill}
                      onClick={() => void submitCurrentDrill()}
                      className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-600 py-3 text-xs font-extrabold text-white shadow-xs hover:bg-emerald-700"
                    >
                      <CheckCircle2 className="h-4 w-4" />
                      {submittingDrill ? 'Đang chấm bài...' : 'Nộp bài Đọc hiểu'}
                    </button>
                  </>
                ) : (
                  <div className="space-y-4">
                    <div className="rounded-2xl border border-emerald-200 bg-[#ECFDF5] p-4 dark:border-emerald-800 dark:bg-emerald-950/30">
                      <p className="text-sm font-extrabold text-emerald-900 dark:text-emerald-200">
                        Kết quả: {drillReview.section_result.correct_count}/
                        {drillReview.section_result.total_count} đúng (
                        {drillReview.section_result.accuracy_pct.toFixed(0)}%) · Thời gian:{' '}
                        {formatDuration(readingStopwatch)}
                      </p>
                      <p className="mt-0.5 text-xs text-emerald-700 dark:text-emerald-400">
                        Bấm vào từng câu bên dưới để cuộn &amp; tô vàng dẫn chứng ở khung trái!
                      </p>
                    </div>

                    {drillReview.graded_questions.map((q) => (
                      <div
                        key={q.id}
                        onClick={() => {
                          if (q.passage_id && q.evidence_quote_ja) {
                            setActiveEvidenceByPassage((prev) => ({
                              ...prev,
                              [q.passage_id!]: q.evidence_quote_ja,
                            }));
                            const pEl = document.getElementById(
                              `split-passage-${q.passage_id}`,
                            );
                            pEl?.scrollIntoView({ behavior: 'smooth', block: 'start' });
                            window.setTimeout(() => {
                              document
                                .getElementById('evidence-highlight')
                                ?.scrollIntoView({ behavior: 'smooth', block: 'center' });
                            }, 80);
                          }
                        }}
                        className={`cursor-pointer rounded-2xl border bg-white p-4 shadow-xs transition hover:shadow dark:bg-slate-900 ${
                          q.is_correct
                            ? 'border-emerald-300 dark:border-emerald-800'
                            : 'border-rose-300 dark:border-rose-800'
                        }`}
                      >
                        <div className="mb-2 flex items-center justify-between text-xs font-bold">
                          <span
                            className={
                              q.is_correct ? 'text-[#10B981]' : 'text-[#EF4444]'
                            }
                          >
                            Câu {q.question_number} · {q.is_correct ? 'Đúng' : 'Sai'}
                          </span>
                          {q.evidence_quote_ja && (
                            <span className="text-amber-700 dark:text-amber-400">
                              Bấm để tô vàng dẫn chứng →
                            </span>
                          )}
                        </div>
                        <RichJapaneseText
                          text={q.stem_ja}
                          furiganaHtml={q.stem_furigana_html}
                          enableWordClick
                          className="mb-2 text-sm font-bold text-[#0F172A] dark:text-white"
                        />
                        <div className="space-y-1 text-xs">
                          {q.options.map((opt, idx) => {
                            const num = idx + 1;
                            const isCorrect = q.correct_option === num;
                            const isSel = q.selected_option === num;
                            return (
                              <div
                                key={num}
                                className={`rounded-lg px-2.5 py-1.5 ${
                                  isCorrect
                                    ? 'bg-[#ECFDF5] font-bold text-emerald-900 dark:bg-emerald-900/50 dark:text-emerald-200'
                                    : isSel
                                      ? 'bg-[#FEF2F2] text-rose-800 dark:bg-rose-900/50 dark:text-rose-200'
                                      : 'text-slate-600 dark:text-slate-300'
                                }`}
                              >
                                {num}.{' '}
                                <RichJapaneseText inline text={opt} enableWordClick />
                              </div>
                            );
                          })}
                        </div>
                        {q.explanation_vi && (
                          <div className="mt-2 rounded-lg bg-amber-50 p-2.5 text-xs text-slate-700 dark:bg-amber-950/30 dark:text-slate-300">
                            <span className="font-bold">Giải thích: </span>
                            <RichJapaneseText inline mixedViJa enableWordClick text={q.explanation_vi} />
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ==================== TAB 4: LISTENING INTENSIVE ==================== */}
      {activeTab === 'listening' && (
        <div className="space-y-5">
          <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-base font-extrabold text-[#0F172A] dark:text-white">
                  Nghe hiểu Chuyên Sâu (Mondai 1–5)
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Mở khóa tốc độ 0.75x–1.5x &amp; lặp A–B. Tự động hiện Script JP/VI và đáp án Mondai 4–5 sau khi nộp.
                </p>
              </div>
              <button
                type="button"
                disabled={generatingDrill || listeningMondais.length === 0}
                onClick={() =>
                  void startCustomDrill('listening', listeningMondais, 10)
                }
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#1E64D8] px-4 py-2 text-xs font-bold text-white hover:bg-[#1752B5] disabled:opacity-50"
              >
                {generatingDrill ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Headphones className="h-3.5 w-3.5" />
                )}
                Bắt đầu luyện Nghe
              </button>
            </div>

            <div className="mt-3 flex flex-wrap items-center gap-2">
              <span className="text-xs font-bold text-slate-500">Chọn Mondai:</span>
              {[1, 2, 3, 4, 5].map((m) => {
                const checked = listeningMondais.includes(m);
                return (
                  <button
                    key={m}
                    type="button"
                    onClick={() =>
                      setListeningMondais((prev) =>
                        checked ? prev.filter((x) => x !== m) : [...prev, m].sort(),
                      )
                    }
                    className={`rounded-lg px-3 py-1 text-xs font-bold transition ${
                      checked
                        ? 'bg-[#1E64D8] text-white'
                        : 'bg-[#F4F6FA] text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                    }`}
                  >
                    Mondai {m}
                  </button>
                );
              })}
            </div>
          </div>

          {drillSession && !drillReview && (
            <div className="space-y-4">
              <div className="flex items-center justify-between rounded-xl border border-[#E2E8F0] bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900">
                <span className="text-sm font-extrabold">
                  Đang luyện nghe ({drillSession.questions.length} câu)
                </span>
                <button
                  type="button"
                  disabled={submittingDrill}
                  onClick={() => void submitCurrentDrill()}
                  className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white hover:bg-emerald-700"
                >
                  {submittingDrill ? 'Đang chấm...' : 'Nộp bài & Hiện Script'}
                </button>
              </div>

              {drillSession.questions.map((q) => {
                const isChecked = Boolean(checkedByQid[q.id]);
                return (
                  <div
                    key={q.id}
                    className="space-y-3 rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
                  >
                    <div className="flex items-center gap-2">
                      <span className="rounded-lg bg-[#1E64D8] px-2.5 py-0.5 text-xs font-bold text-white">
                        Câu {q.question_number}
                      </span>
                      <span className="text-xs font-semibold text-slate-500">
                        Mondai {q.mondai_number}
                      </span>
                    </div>

                    {q.audio_url && (
                      <ChoukaiAudioPlayer
                        src={q.audio_url}
                        isLiveExam={false}
                        label={`Audio Câu ${q.question_number}`}
                      />
                    )}

                    {q.image_url && (
                      <img
                        src={q.image_url}
                        alt={`Hình câu ${q.question_number}`}
                        className="max-h-72 rounded-xl border border-[#E2E8F0] object-contain dark:border-slate-700"
                      />
                    )}

                    <RichJapaneseText
                      text={q.stem_ja}
                      showFurigana={false}
                      enableWordClick={isChecked}
                      className="text-base font-medium text-[#0F172A] dark:text-slate-100"
                    />

                    {renderDrillOptions(q)}
                    {renderImmediateFeedbackBlock(q)}
                  </div>
                );
              })}
            </div>
          )}

          {drillReview && (
            <SectionReviewPanel
              examTitle="Luyện Nghe Hiểu Chuyên Sâu"
              sectionResult={drillReview.section_result}
              mondaiBreakdown={drillReview.mondai_breakdown}
              gradedPassages={drillReview.graded_passages}
              gradedQuestions={drillReview.graded_questions}
              nextSectionCode={null}
              finalJlptResult={null}
              onExitToPicker={() => {
                setDrillSession(null);
                setDrillReview(null);
                setCheckedByQid({});
              }}
            />
          )}
        </div>
      )}

      {/* ==================== TAB 5: SPEAKING LAB ==================== */}
      {activeTab === 'speaking' && <SpeakingLab />}
    </div>
  );
};
