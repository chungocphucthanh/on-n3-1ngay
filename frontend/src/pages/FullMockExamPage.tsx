import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  BarChart3,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  Columns2,
  FileText,
  Flag,
  Layers,
  Loader2,
  Play,
  RotateCcw,
  Save,
  Search,
  ShieldCheck,
  X,
} from 'lucide-react';
import { api } from '../lib/api';
import {
  clearExamProgressLocal,
  getLatestSavedExamProgress,
  saveExamProgressLocal,
  type PersistedExamState,
} from '../lib/examStorage';
import {
  formatDuration,
  formatMinutesLabel,
  getMondaiBanner,
  sectionShortVi,
  sectionTitleJa,
} from '../lib/format';
import { useExamLockStore } from '../stores/examLockStore';
import type {
  DashboardSummaryResponse,
  ExamPassage,
  ExamQuestion,
  ExamSummary,
  MockCategory,
  SavedAnswer,
  SectionCode,
  SectionSummary,
  SubmitSectionResponse,
} from '../types/api';
import { ChoukaiAudioPlayer } from '../components/ChoukaiAudioPlayer';
import { ExamTimer } from '../components/ExamTimer';
import { JlptResultCertificate } from '../components/JlptResultCertificate';
import { RichJapaneseText } from '../components/RichJapaneseText';
import { SectionReviewPanel } from '../components/SectionReviewPanel';
import { StarPuzzleBuilder } from '../components/StarPuzzleBuilder';

type ExamPhase = 'picker' | 'live' | 'review';
type TopSubTab = 'jlpt' | 'skills' | 'all';
type StatusFilter = 'all' | 'not_started' | 'in_progress' | 'completed';

interface FullMockExamPageProps {
  onNavigateDashboard?: () => void;
  onNavigateMistakes?: () => void;
}

interface ActiveSession {
  attemptId: number;
  examTitle: string;
  mode: string;
  strictMode: boolean;
  sections: SectionSummary[];
  activeSectionCode: SectionCode;
  initialRemainingSec: number;
  passages: ExamPassage[];
  questions: ExamQuestion[];
}

interface MondaiSubGroup {
  key: string;
  passage: ExamPassage | null;
  passageBadge: string | null;
  questions: { question: ExamQuestion; flatIndex: number; label: string }[];
}

interface MondaiBlock {
  key: string;
  mondaiNumber: number;
  skillDomain: string;
  subGroups: MondaiSubGroup[];
}

const SKILL_CATEGORY_PILLS: { id: 'all' | MockCategory; label: string }[] = [
  { id: 'all', label: 'Tất cả' },
  { id: 'kanji_mock', label: 'Chữ Hán' },
  { id: 'vocab_mock', label: 'Từ vựng' },
  { id: 'moji_goi_mock', label: 'Moji·Goi' },
  { id: 'grammar_mock', label: 'Ngữ pháp' },
  { id: 'reading_mock', label: 'Đọc hiểu' },
  { id: 'listening_mock', label: 'Nghe hiểu' },
  { id: 'bunpou_dokkai_mock', label: 'NP·Đọc 70p' },
];

function isExamPassed(exam: ExamSummary): boolean | null {
  if (exam.attempt_status !== 'completed') return null;
  if (exam.best_passed !== undefined && exam.best_passed !== null) {
    return exam.best_passed;
  }
  if (exam.best_total_score_180 !== null && exam.best_total_score_180 !== undefined) {
    return exam.best_total_score_180 >= 95;
  }
  if (exam.best_scaled_score_60 !== null && exam.best_scaled_score_60 !== undefined) {
    return exam.best_scaled_score_60 >= 32;
  }
  return true;
}

export const FullMockExamPage: React.FC<FullMockExamPageProps> = ({
  onNavigateDashboard,
  onNavigateMistakes,
}) => {
  const { setLiveExam } = useExamLockStore();

  const [phase, setPhase] = useState<ExamPhase>('picker');
  const [topTab, setTopTab] = useState<TopSubTab>('jlpt');
  const [skillCategory, setSkillCategory] = useState<'all' | MockCategory>('all');
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
  const [examSearch, setExamSearch] = useState('');
  const [strictMode, setStrictMode] = useState(false);

  const [allExams, setAllExams] = useState<ExamSummary[]>([]);
  const [dashboardSummary, setDashboardSummary] = useState<DashboardSummaryResponse | null>(null);
  const [loadingExams, setLoadingExams] = useState(true);
  const [startingExamId, setStartingExamId] = useState<number | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [resumeCandidate, setResumeCandidate] = useState<PersistedExamState | null>(null);

  // Active live session
  const [session, setSession] = useState<ActiveSession | null>(null);
  const [splitPassages, setSplitPassages] = useState(false);
  const [mobileMapOpen, setMobileMapOpen] = useState(false);
  const [answersByQid, setAnswersByQid] = useState<Record<number, SavedAnswer>>({});
  const [activeQIndex, setActiveQIndex] = useState(0);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);

  // Refs for timer ticks without re-rendering question list
  const remainingSecRef = useRef<number>(0);
  const answersRef = useRef<Record<number, SavedAnswer>>({});
  const sessionRef = useRef<ActiveSession | null>(null);
  const lastQuestionEnterTsRef = useRef<number>(Date.now());
  const activeQIndexRef = useRef<number>(0);

  answersRef.current = answersByQid;
  sessionRef.current = session;
  activeQIndexRef.current = activeQIndex;

  // Completed section review(s)
  const [completedReviews, setCompletedReviews] = useState<SubmitSectionResponse[]>([]);
  const [reviewSectionIdx, setReviewSectionIdx] = useState(0);

  // Sync global live exam lock (hides left sidebar & top header in App.tsx)
  useEffect(() => {
    setLiveExam(phase === 'live');
    return () => setLiveExam(false);
  }, [phase, setLiveExam]);

  const loadPickerData = useCallback(async () => {
    setLoadingExams(true);
    setErrorMsg(null);
    try {
      const [allRes, dashRes, latestLocal] = await Promise.all([
        api.getExams(),
        api.getDashboardSummary().catch(() => null),
        getLatestSavedExamProgress(),
      ]);
      setAllExams(allRes.exams);
      if (dashRes) setDashboardSummary(dashRes);
      setResumeCandidate(latestLocal);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Không thể tải danh sách đề thi');
    } finally {
      setLoadingExams(false);
    }
  }, []);

  useEffect(() => {
    void loadPickerData();
  }, [loadPickerData]);

  const initAnswersMap = (
    questions: ExamQuestion[],
    saved: SavedAnswer[],
    overrideMap?: Record<number, SavedAnswer>,
  ): Record<number, SavedAnswer> => {
    const map: Record<number, SavedAnswer> = {};
    const savedById = new Map<number, SavedAnswer>();
    for (const s of saved) savedById.set(s.question_id, s);

    for (const q of questions) {
      const fromOverride = overrideMap?.[q.id];
      const fromServer = savedById.get(q.id);
      map[q.id] = fromOverride ??
        fromServer ?? {
          question_id: q.id,
          selected_option: null,
          star_order: null,
          is_flagged: false,
          time_spent_sec: 0,
        };
    }
    return map;
  };

  const handleStartExam = async (examId: number, sectionCode?: SectionCode) => {
    setStartingExamId(examId);
    setErrorMsg(null);
    try {
      const res = await api.startExam({
        exam_id: examId,
        section_code: sectionCode,
        strict_mode: strictMode,
      });
      const ansMap = initAnswersMap(res.questions, res.saved_answers);
      const nextSession: ActiveSession = {
        attemptId: res.attempt_id,
        examTitle: res.exam.title,
        mode: res.mode,
        strictMode: res.strict_mode,
        sections: res.sections,
        activeSectionCode: res.active_section_code,
        initialRemainingSec: res.time_limit_sec,
        passages: res.passages,
        questions: res.questions,
      };
      remainingSecRef.current = res.time_limit_sec;
      lastQuestionEnterTsRef.current = Date.now();
      setSession(nextSession);
      setAnswersByQid(ansMap);
      setActiveQIndex(0);
      setCompletedReviews([]);
      setPhase('live');

      void saveExamProgressLocal({
        attemptId: res.attempt_id,
        examTitle: res.exam.title,
        mode: res.mode,
        strictMode: res.strict_mode,
        sectionCode: res.active_section_code,
        remainingSec: res.time_limit_sec,
        answersByQid: ansMap,
        updatedAt: new Date().toISOString(),
      });
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Không thể bắt đầu bài thi');
    } finally {
      setStartingExamId(null);
    }
  };

  const handleResumeAttemptById = async (
    attemptId: number,
    fallbackSection?: SectionCode,
    localOverride?: PersistedExamState | null,
    examIdForSpinner = -1,
  ) => {
    setStartingExamId(examIdForSpinner);
    setErrorMsg(null);
    try {
      const res = await api.getAttempt(attemptId, fallbackSection);
      if (res.status === 'completed') {
        await clearExamProgressLocal(attemptId);
        if (resumeCandidate?.attemptId === attemptId) setResumeCandidate(null);
        setErrorMsg('Lượt thi đã hoàn thành trước đó.');
        return;
      }

      const secCode = (res.active_section_code ||
        res.current_section_code ||
        fallbackSection ||
        res.sections[0]?.section_code ||
        'moji_goi') as SectionCode;
      const questions = res.questions as ExamQuestion[];
      const passages = res.passages as ExamPassage[];
      const ansMap = initAnswersMap(questions, res.saved_answers, localOverride?.answersByQid);

      const remSec =
        localOverride && localOverride.remainingSec > 0
          ? localOverride.remainingSec
          : res.time_limit_sec;

      const nextSession: ActiveSession = {
        attemptId: res.attempt_id,
        examTitle: res.exam.title,
        mode: res.mode,
        strictMode: res.strict_mode,
        sections: res.sections,
        activeSectionCode: secCode,
        initialRemainingSec: remSec,
        passages,
        questions,
      };
      remainingSecRef.current = remSec;
      lastQuestionEnterTsRef.current = Date.now();
      setSession(nextSession);
      setAnswersByQid(ansMap);
      setActiveQIndex(0);
      setCompletedReviews([]);
      setPhase('live');
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Không thể khôi phục bài thi');
    } finally {
      setStartingExamId(null);
    }
  };

  const handleDiscardResume = async () => {
    if (!resumeCandidate) return;
    await clearExamProgressLocal(resumeCandidate.attemptId);
    setResumeCandidate(null);
  };

  const accumulateCurrentQuestionTime = useCallback(() => {
    const sess = sessionRef.current;
    if (!sess) return;
    const q = sess.questions[activeQIndexRef.current];
    if (!q) return;
    const now = Date.now();
    const deltaSec = Math.max(0, (now - lastQuestionEnterTsRef.current) / 1000);
    lastQuestionEnterTsRef.current = now;
    if (deltaSec < 0.2) return;

    setAnswersByQid((prev) => {
      const existing = prev[q.id];
      if (!existing) return prev;
      return {
        ...prev,
        [q.id]: {
          ...existing,
          time_spent_sec: Number((existing.time_spent_sec + deltaSec).toFixed(1)),
        },
      };
    });
  }, []);

  const navigateToQuestion = useCallback(
    (idx: number) => {
      if (!session) return;
      const clamped = Math.max(0, Math.min(session.questions.length - 1, idx));
      accumulateCurrentQuestionTime();
      setActiveQIndex(clamped);
      setMobileMapOpen(false);
      const targetQ = session.questions[clamped];
      if (targetQ) {
        document
          .getElementById(`exam-q-${targetQ.id}`)
          ?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    },
    [session, accumulateCurrentQuestionTime],
  );

  const persistSnapshot = useCallback((overrideAnswers?: Record<number, SavedAnswer>) => {
    const sess = sessionRef.current;
    if (!sess) return;
    const map = overrideAnswers ?? answersRef.current;
    void saveExamProgressLocal({
      attemptId: sess.attemptId,
      examTitle: sess.examTitle,
      mode: sess.mode,
      strictMode: sess.strictMode,
      sectionCode: sess.activeSectionCode,
      remainingSec: remainingSecRef.current,
      answersByQid: map,
      updatedAt: new Date().toISOString(),
    });
  }, []);

  const syncToServer = useCallback(async () => {
    const sess = sessionRef.current;
    if (!sess) return;
    try {
      await api.saveProgress(sess.attemptId, {
        section_code: sess.activeSectionCode,
        answers: Object.values(answersRef.current),
      });
      setSyncMessage('Đã lưu');
      window.setTimeout(() => setSyncMessage(null), 1800);
    } catch {
      // keep local IndexedDB safe
    }
  }, []);

  // Periodic server sync every 25s during live exam
  useEffect(() => {
    if (phase !== 'live') return;
    const id = window.setInterval(() => {
      void syncToServer();
    }, 25000);
    return () => window.clearInterval(id);
  }, [phase, syncToServer]);

  const handleTimerTick = useCallback(
    (sec: number) => {
      remainingSecRef.current = sec;
      if (sec % 5 === 0) {
        persistSnapshot();
      }
    },
    [persistSnapshot],
  );

  const updateQuestionAnswer = (
    qId: number,
    patch: Partial<SavedAnswer>,
    qFlatIndex?: number,
  ) => {
    if (qFlatIndex !== undefined && qFlatIndex !== activeQIndexRef.current) {
      accumulateCurrentQuestionTime();
      setActiveQIndex(qFlatIndex);
    }
    setAnswersByQid((prev) => {
      const current = prev[qId] ?? {
        question_id: qId,
        selected_option: null,
        star_order: null,
        is_flagged: false,
        time_spent_sec: 0,
      };
      const nextMap = {
        ...prev,
        [qId]: { ...current, ...patch },
      };
      persistSnapshot(nextMap);
      return nextMap;
    });
  };

  const handleLoadNextSection = async (nextCode: SectionCode) => {
    if (!session) return;
    setStartingExamId(-2);
    setErrorMsg(null);
    try {
      const res = await api.getAttempt(session.attemptId, nextCode);
      const questions = res.questions as ExamQuestion[];
      const passages = res.passages as ExamPassage[];
      const ansMap = initAnswersMap(questions, res.saved_answers);

      const nextSess: ActiveSession = {
        attemptId: res.attempt_id,
        examTitle: res.exam.title,
        mode: res.mode,
        strictMode: res.strict_mode,
        sections: res.sections,
        activeSectionCode: nextCode,
        initialRemainingSec: res.time_limit_sec,
        passages,
        questions,
      };
      remainingSecRef.current = res.time_limit_sec;
      lastQuestionEnterTsRef.current = Date.now();
      setSession(nextSess);
      setAnswersByQid(ansMap);
      setActiveQIndex(0);
      setPhase('live');
      window.scrollTo({ top: 0, behavior: 'smooth' });

      void saveExamProgressLocal({
        attemptId: res.attempt_id,
        examTitle: res.exam.title,
        mode: res.mode,
        strictMode: res.strict_mode,
        sectionCode: nextCode,
        remainingSec: res.time_limit_sec,
        answersByQid: ansMap,
        updatedAt: new Date().toISOString(),
      });
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Không thể tải phần thi tiếp theo');
    } finally {
      setStartingExamId(null);
    }
  };

  const handleSubmitSection = useCallback(async () => {
    const sess = sessionRef.current;
    if (!sess || submitting) return;
    accumulateCurrentQuestionTime();
    setSubmitting(true);
    setErrorMsg(null);

    try {
      const payloadAnswers = Object.values(answersRef.current);
      const res = await api.submitSection(sess.attemptId, {
        section_code: sess.activeSectionCode,
        answers: payloadAnswers,
      });

      await clearExamProgressLocal(sess.attemptId);
      setResumeCandidate(null);

      setCompletedReviews((prev) => {
        const nextList = [...prev, res];
        setReviewSectionIdx(nextList.length - 1);
        return nextList;
      });

      if (sess.strictMode && res.next_section_code && !res.final_jlpt_result) {
        await handleLoadNextSection(res.next_section_code);
      } else {
        setPhase('review');
        window.scrollTo({ top: 0, behavior: 'smooth' });
      }
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Lỗi khi nộp phần thi');
    } finally {
      setSubmitting(false);
    }
  }, [submitting, accumulateCurrentQuestionTime]);

  const handleExitLiveExam = () => {
    const ok = window.confirm(
      'Tiến độ làm bài đã được tự động lưu. Bạn có muốn thoát về danh sách đề thi?',
    );
    if (!ok) return;
    persistSnapshot();
    void syncToServer();
    setPhase('picker');
    void loadPickerData();
  };

  // Keyboard shortcuts during live exam
  useEffect(() => {
    if (phase !== 'live' || !session) return;
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

      const currentQ = session.questions[activeQIndex];
      if (!currentQ) return;

      if (e.key === 'ArrowRight') {
        e.preventDefault();
        navigateToQuestion(activeQIndex + 1);
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        navigateToQuestion(activeQIndex - 1);
      } else if (e.key === 'f' || e.key === 'F') {
        e.preventDefault();
        const cur = answersRef.current[currentQ.id];
        updateQuestionAnswer(currentQ.id, { is_flagged: !(cur?.is_flagged ?? false) });
      } else if (['1', '2', '3', '4'].includes(e.key)) {
        const num = Number(e.key);
        if (num <= currentQ.options.length) {
          e.preventDefault();
          updateQuestionAnswer(currentQ.id, { selected_option: num });
        }
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [phase, session, activeQIndex, navigateToQuestion]);

  // Derived Picker Lists & Stats
  const fullMockExams = useMemo(
    () =>
      allExams.filter(
        (e) => e.mock_category === 'full_mock' || e.exam_type === 'full_mock',
      ),
    [allExams],
  );
  const skillPackExams = useMemo(
    () =>
      allExams.filter(
        (e) => e.mock_category !== 'full_mock' && e.exam_type !== 'full_mock',
      ),
    [allExams],
  );

  const skillCategoryCounts = useMemo(() => {
    const map: Record<string, number> = { all: skillPackExams.length };
    for (const e of skillPackExams) {
      const c = e.mock_category || '';
      if (c) map[c] = (map[c] ?? 0) + 1;
    }
    return map;
  }, [skillPackExams]);

  const visibleExams = useMemo(() => {
    let base =
      topTab === 'jlpt'
        ? fullMockExams
        : topTab === 'skills'
          ? skillCategory === 'all'
            ? skillPackExams
            : skillPackExams.filter((e) => e.mock_category === skillCategory)
          : allExams;

    if (statusFilter !== 'all') {
      base = base.filter((e) => (e.attempt_status ?? 'not_started') === statusFilter);
    }

    const q = examSearch.trim().toLowerCase();
    if (q) {
      base = base.filter(
        (e) =>
          e.title.toLowerCase().includes(q) ||
          (e.description && e.description.toLowerCase().includes(q)),
      );
    }
    return base;
  }, [topTab, fullMockExams, skillPackExams, allExams, skillCategory, statusFilter, examSearch]);

  const completedExamsCount = useMemo(
    () => allExams.filter((e) => e.attempt_status === 'completed').length,
    [allExams],
  );

  // Passage & Mondai grouping + subquestion numbering (14.1, 14.2... matching Screenshot 4)
  const passageMap = useMemo(() => {
    const m = new Map<number, ExamPassage>();
    for (const p of session?.passages ?? []) m.set(p.id, p);
    return m;
  }, [session?.passages]);

  const { mondaiBlocks, questionLabels } = useMemo(() => {
    if (!session) {
      return { mondaiBlocks: [] as MondaiBlock[], questionLabels: new Map<number, string>() };
    }
    const blocks: MondaiBlock[] = [];
    const labels = new Map<number, string>();

    // First group raw questions by Mondai + Passage
    session.questions.forEach((q, flatIndex) => {
      const passage = q.passage_id ? passageMap.get(q.passage_id) ?? null : null;
      let block = blocks[blocks.length - 1];
      if (
        !block ||
        block.mondaiNumber !== q.mondai_number ||
        block.skillDomain !== q.skill_domain
      ) {
        block = {
          key: `m-${q.mondai_number}-${q.skill_domain}-${flatIndex}`,
          mondaiNumber: q.mondai_number,
          skillDomain: q.skill_domain,
          subGroups: [],
        };
        blocks.push(block);
      }

      const lastSub = block.subGroups[block.subGroups.length - 1];
      if (passage && lastSub && lastSub.passage?.id === passage.id) {
        lastSub.questions.push({ question: q, flatIndex, label: String(q.question_number) });
      } else if (!passage && lastSub && lastSub.passage === null) {
        lastSub.questions.push({ question: q, flatIndex, label: String(q.question_number) });
      } else {
        block.subGroups.push({
          key: passage ? `sg-p-${passage.id}-${flatIndex}` : `sg-np-${flatIndex}`,
          passage,
          passageBadge: null,
          questions: [{ question: q, flatIndex, label: String(q.question_number) }],
        });
      }
    });

    // Assign crisp subquestion labels (e.g., 14.1, 14.2...) for multi-question passages (Screenshot 4)
    for (const block of blocks) {
      for (const sg of block.subGroups) {
        if (sg.passage && session.activeSectionCode !== 'choukai' && sg.questions.length > 1) {
          const baseNum = sg.questions[0].question.question_number;
          sg.passageBadge = String(baseNum);
          sg.questions.forEach((entry, subIdx) => {
            const subLabel = `${baseNum}.${subIdx + 1}`;
            entry.label = subLabel;
            labels.set(entry.question.id, subLabel);
          });
        } else {
          if (sg.passage && sg.questions.length === 1) {
            sg.passageBadge = String(sg.questions[0].question.question_number);
          }
          for (const entry of sg.questions) {
            const lbl = String(entry.question.question_number);
            entry.label = lbl;
            labels.set(entry.question.id, lbl);
          }
        }
      }
    }

    return { mondaiBlocks: blocks, questionLabels: labels };
  }, [session, passageMap]);

  // ===================== PHASE 1: MOCK EXAM LIST (Thi thử — Screenshot 7) =====================
  if (phase === 'picker') {
    const predicted = dashboardSummary?.predicted_jlpt;
    const recentAttempts = dashboardSummary?.recent_attempts ?? [];

    return (
      <div className="space-y-4">
        {/* Top Sub-Tabs Pill matching Screenshot 7: JLPT | Đề theo kỹ năng | Tất cả */}
        <div className="inline-flex items-center gap-1 rounded-2xl border border-slate-200/80 bg-white p-1.5 shadow-[0_1px_2px_rgba(15,23,42,0.03)] dark:border-slate-800 dark:bg-slate-900">
          {[
            { id: 'jlpt' as TopSubTab, label: 'JLPT', count: fullMockExams.length },
            { id: 'skills' as TopSubTab, label: 'Đề theo kỹ năng', count: skillPackExams.length },
            { id: 'all' as TopSubTab, label: 'Tất cả đề', count: allExams.length },
          ].map((tab) => {
            const active = topTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setTopTab(tab.id)}
                className={`flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-bold transition ${
                  active
                    ? 'bg-[#1d6ae5] text-white shadow-xs'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800'
                }`}
              >
                <span>{tab.label}</span>
                <span
                  className={`rounded-full px-1.5 py-0.5 text-[10px] font-extrabold ${
                    active
                      ? 'bg-white/20 text-white'
                      : 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400'
                  }`}
                >
                  {tab.count}
                </span>
              </button>
            );
          })}
        </div>

        {/* Main 2-Column Layout matching Screenshot 7 */}
        <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
          {/* Left Exam Catalog (9 cols) */}
          <div className="space-y-4 xl:col-span-9">
            {/* Section Title + Level / Category Pills */}
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <h2 className="text-[15px] font-bold text-slate-900 dark:text-white">
                  Danh sách đề thi
                </h2>
                <span className="hidden h-px w-24 bg-slate-300/70 sm:inline-block dark:bg-slate-700" />
              </div>

              {topTab === 'skills' ? (
                <div className="flex flex-wrap items-center gap-1.5">
                  {SKILL_CATEGORY_PILLS.map((pill) => {
                    const active = skillCategory === pill.id;
                    const count = skillCategoryCounts[pill.id] ?? 0;
                    if (pill.id !== 'all' && count === 0) return null;
                    return (
                      <button
                        key={pill.id}
                        type="button"
                        onClick={() => setSkillCategory(pill.id)}
                        className={`rounded-xl px-3 py-1.5 text-xs font-bold transition ${
                          active
                            ? 'bg-white text-[#1d6ae5] shadow-xs ring-1 ring-slate-200 dark:bg-slate-800 dark:text-sky-400 dark:ring-slate-700'
                            : 'bg-slate-200/60 text-slate-600 hover:bg-white dark:bg-slate-800/60 dark:text-slate-400'
                        }`}
                      >
                        {pill.label} ({count})
                      </button>
                    );
                  })}
                </div>
              ) : (
                <div className="flex items-center gap-1.5">
                  {(['N3'] as const).map((lvl) => (
                    <span
                      key={lvl}
                      className="rounded-xl bg-white px-4 py-1.5 text-xs font-extrabold text-[#1d6ae5] shadow-xs ring-1 ring-slate-200/80 dark:bg-slate-800 dark:text-sky-400 dark:ring-slate-700"
                    >
                      JLPT {lvl}
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* White Catalog Card */}
            <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
              {/* Status Filter Pills + Legend Dots (exact match to Screenshot 7) */}
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-1.5">
                  {(
                    [
                      { id: 'all', label: 'Tất cả' },
                      { id: 'not_started', label: 'Chưa làm' },
                      { id: 'in_progress', label: 'Đang làm' },
                      { id: 'completed', label: 'Đã xong' },
                    ] as { id: StatusFilter; label: string }[]
                  ).map((st) => {
                    const active = statusFilter === st.id;
                    return (
                      <button
                        key={st.id}
                        type="button"
                        onClick={() => setStatusFilter(st.id)}
                        className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold transition ${
                          active
                            ? 'bg-[#eff6ff] font-bold text-[#1d6ae5] dark:bg-sky-900/50 dark:text-sky-300'
                            : 'bg-[#f4f7fa] text-slate-600 hover:bg-slate-200/70 dark:bg-slate-800 dark:text-slate-300'
                        }`}
                      >
                        {st.label}
                      </button>
                    );
                  })}
                </div>

                {/* Right Legend Dots + Compact Search */}
                <div className="flex flex-wrap items-center gap-4">
                  <div className="flex items-center gap-3.5 text-xs font-medium text-slate-600 dark:text-slate-300">
                    <span className="inline-flex items-center gap-1.5">
                      <span className="h-2.5 w-2.5 rounded-[3px] bg-[#1d6ae5]" />
                      Đang làm
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <span className="h-2.5 w-2.5 rounded-[3px] bg-[#16a34a]" />
                      Đạt
                    </span>
                    <span className="inline-flex items-center gap-1.5">
                      <span className="h-2.5 w-2.5 rounded-[3px] bg-[#dc2626]" />
                      Chưa đạt
                    </span>
                  </div>

                  {allExams.length > 6 && (
                    <div className="relative">
                      <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                      <input
                        type="text"
                        value={examSearch}
                        onChange={(e) => setExamSearch(e.target.value)}
                        placeholder="Tìm đề (vd: 2022)..."
                        className="w-40 rounded-xl border border-slate-200 bg-[#f4f7fa] py-1.5 pl-8 pr-3 text-xs text-slate-800 placeholder-slate-400 focus:border-[#1d6ae5] focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
                      />
                    </div>
                  )}
                </div>
              </div>

              {/* Unfinished Local Exam Resume Strip */}
              {resumeCandidate && (
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 dark:border-amber-800 dark:bg-amber-950/40">
                  <div className="flex items-center gap-2.5">
                    <RotateCcw className="h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
                    <div className="text-xs">
                      <span className="font-bold text-amber-900 dark:text-amber-200">
                        Đang làm dở: {resumeCandidate.examTitle || `Attempt #${resumeCandidate.attemptId}`}
                      </span>
                      <span className="ml-2 text-amber-700 dark:text-amber-300">
                        {sectionShortVi(resumeCandidate.sectionCode)} · Còn{' '}
                        {formatDuration(resumeCandidate.remainingSec)}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => void handleDiscardResume()}
                      className="rounded-lg border border-amber-300/80 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-600 hover:bg-slate-50 dark:border-amber-700 dark:bg-slate-900 dark:text-slate-300"
                    >
                      Bỏ qua
                    </button>
                    <button
                      type="button"
                      disabled={startingExamId !== null}
                      onClick={() =>
                        void handleResumeAttemptById(
                          resumeCandidate.attemptId,
                          resumeCandidate.sectionCode,
                          resumeCandidate,
                          -1,
                        )
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-amber-600 px-3 py-1 text-[11px] font-bold text-white hover:bg-amber-700"
                    >
                      <Play className="h-3 w-3" /> Tiếp tục
                    </button>
                  </div>
                </div>
              )}

              {errorMsg && (
                <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-semibold text-rose-700 dark:border-rose-900 dark:bg-rose-950/30 dark:text-rose-300">
                  {errorMsg}
                </div>
              )}

              {/* 3-Column Mazii Exam Cards with subtle JLPT Watermark (Screenshot 7) */}
              {loadingExams ? (
                <div className="flex items-center justify-center py-16 text-[#1d6ae5]">
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                  <span className="text-sm font-semibold">Đang tải danh sách đề thi...</span>
                </div>
              ) : visibleExams.length === 0 ? (
                <div className="py-14 text-center text-sm text-slate-500">
                  Không có đề thi nào phù hợp với bộ lọc hiện tại.
                </div>
              ) : (
                <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {visibleExams.map((exam) => {
                    const status = exam.attempt_status ?? 'not_started';
                    const passed = isExamPassed(exam);
                    const hasScore180 =
                      exam.best_total_score_180 !== null &&
                      exam.best_total_score_180 !== undefined;
                    const hasScore60 =
                      exam.best_scaled_score_60 !== null &&
                      exam.best_scaled_score_60 !== undefined;
                    const isBusy = startingExamId === exam.id;

                    let cardCls =
                      'border-slate-200/80 bg-[#f4f7fa]/80 hover:border-[#1d6ae5] hover:bg-white hover:shadow-sm dark:border-slate-800 dark:bg-slate-800/55 dark:hover:border-sky-500 dark:hover:bg-slate-800';
                    let statusDotCls = '';
                    if (status === 'in_progress') {
                      cardCls =
                        'border-[#1d6ae5] bg-[#f4f8ff] shadow-xs dark:border-sky-500 dark:bg-sky-950/30';
                      statusDotCls = 'bg-[#1d6ae5]';
                    } else if (status === 'completed' && passed === true) {
                      cardCls =
                        'border-emerald-300 bg-[#f4fdf7] hover:border-emerald-500 dark:border-emerald-800 dark:bg-emerald-950/25';
                      statusDotCls = 'bg-[#16a34a]';
                    } else if (status === 'completed' && passed === false) {
                      cardCls =
                        'border-rose-300 bg-[#fff7f7] hover:border-rose-500 dark:border-rose-800 dark:bg-rose-950/25';
                      statusDotCls = 'bg-[#dc2626]';
                    }

                    const handlePrimaryCta = () => {
                      if (status === 'in_progress' && exam.in_progress_attempt_id) {
                        void handleResumeAttemptById(
                          exam.in_progress_attempt_id,
                          undefined,
                          resumeCandidate?.attemptId === exam.in_progress_attempt_id
                            ? resumeCandidate
                            : null,
                          exam.id,
                        );
                      } else {
                        void handleStartExam(exam.id);
                      }
                    };

                    return (
                      <div
                        key={exam.id}
                        className={`relative flex min-h-[158px] flex-col justify-between overflow-hidden rounded-2xl border p-4 transition ${cardCls}`}
                      >
                        {/* Signature Subtle JLPT Watermark matching Screenshot 7 */}
                        <span
                          aria-hidden="true"
                          className="pointer-events-none select-none absolute -bottom-2 right-3 text-[54px] font-black leading-none tracking-tighter text-slate-900/[0.04] dark:text-white/[0.04]"
                        >
                          JLPT
                        </span>

                        <div className="relative z-10">
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex items-start gap-2 min-w-0">
                              <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-slate-200/80 text-slate-600 dark:bg-slate-700 dark:text-slate-300">
                                <FileText className="h-3.5 w-3.5" />
                              </span>
                              <h3 className="line-clamp-2 text-[13.5px] font-bold leading-snug text-slate-900 dark:text-white">
                                {exam.title}
                              </h3>
                            </div>
                            {statusDotCls && (
                              <span
                                className={`mt-1 h-2.5 w-2.5 shrink-0 rounded-[3px] ${statusDotCls}`}
                                title={
                                  status === 'in_progress'
                                    ? 'Đang làm'
                                    : passed
                                      ? 'Đạt'
                                      : 'Chưa đạt'
                                }
                              />
                            )}
                          </div>

                          <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs font-medium text-slate-500 dark:text-slate-400">
                            <span>{exam.total_questions} câu</span>
                            <span>{formatMinutesLabel(exam.total_duration_sec)}</span>
                            {(hasScore180 || hasScore60) && (
                              <span
                                className={`rounded-md px-1.5 py-0.5 text-[11px] font-bold ${
                                  passed
                                    ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300'
                                    : 'bg-rose-100 text-rose-700 dark:bg-rose-900/50 dark:text-rose-300'
                                }`}
                              >
                                {hasScore180
                                  ? `${exam.best_total_score_180}/180`
                                  : `${exam.best_scaled_score_60}/60`}
                              </span>
                            )}
                          </div>

                          {/* Compact single-section launch chips for multi-section full mocks */}
                          {exam.sections.length > 1 && (
                            <div className="mt-2.5 flex flex-wrap gap-1">
                              {exam.sections.map((s) => (
                                <button
                                  key={s.id}
                                  type="button"
                                  disabled={startingExamId !== null}
                                  onClick={() => void handleStartExam(exam.id, s.section_code)}
                                  className="rounded-md border border-slate-200/80 bg-white/90 px-2 py-0.5 font-jp text-[10px] font-semibold text-slate-600 transition hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-700 dark:bg-slate-900/80 dark:text-slate-300"
                                  title={`Làm riêng phần ${s.title} (${s.question_count} câu)`}
                                >
                                  {sectionTitleJa(s.section_code)}
                                </button>
                              ))}
                            </div>
                          )}
                        </div>

                        <div className="relative z-10 mt-4 flex items-center justify-end">
                          <button
                            type="button"
                            disabled={startingExamId !== null}
                            onClick={handlePrimaryCta}
                            className="inline-flex items-center gap-1.5 rounded-xl bg-[#1d6ae5] px-4 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-[#1557c0] disabled:opacity-50"
                          >
                            {isBusy && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                            <span>
                              {status === 'in_progress'
                                ? 'Tiếp tục'
                                : status === 'completed'
                                  ? 'Thi lại'
                                  : 'Bắt đầu'}
                            </span>
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          {/* Right Utility & Progress Sidebar (3 cols — clean, local, zero fake leaderboard!) */}
          <aside className="space-y-4 xl:col-span-3">
            {/* Progress & Pass Target Card */}
            <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                  Tiến độ JLPT N3
                </h3>
                <span className="rounded-lg bg-blue-50 px-2 py-0.5 text-[11px] font-bold text-[#1d6ae5] dark:bg-sky-900/40 dark:text-sky-300">
                  Mục tiêu ≥ 95/180
                </span>
              </div>

              <div className="mt-3.5 space-y-3 text-xs">
                <div className="rounded-xl bg-[#f4f7fa] p-3 dark:bg-slate-800/70">
                  <div className="flex items-center justify-between font-semibold">
                    <span className="text-slate-600 dark:text-slate-300">Đề đã hoàn thành</span>
                    <span className="font-extrabold text-slate-900 tabular-nums dark:text-white">
                      {completedExamsCount}/{allExams.length}
                    </span>
                  </div>
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
                    <div
                      className="h-full rounded-full bg-[#1d6ae5]"
                      style={{
                        width: `${
                          allExams.length > 0
                            ? Math.min(100, Math.round((completedExamsCount / allExams.length) * 100))
                            : 0
                        }%`,
                      }}
                    />
                  </div>
                </div>

                {dashboardSummary && (
                  <div className="grid grid-cols-2 gap-2">
                    <div className="rounded-xl border border-slate-200/75 p-2.5 dark:border-slate-800">
                      <p className="text-[11px] text-slate-500">Ngân hàng câu</p>
                      <p className="mt-0.5 text-base font-extrabold text-slate-900 tabular-nums dark:text-white">
                        {dashboardSummary.totals.active_questions.toLocaleString()}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={onNavigateMistakes}
                      className="rounded-xl border border-slate-200/75 p-2.5 text-left transition hover:border-rose-300 dark:border-slate-800"
                    >
                      <p className="text-[11px] text-slate-500">Câu sai đến hạn</p>
                      <p className="mt-0.5 text-base font-extrabold text-rose-600 tabular-nums dark:text-rose-400">
                        {dashboardSummary.srs_due_today.mistakes_due}
                      </p>
                    </button>
                  </div>
                )}

                {predicted && predicted.basis_attempts > 0 && (
                  <div className="rounded-xl border border-slate-200/75 bg-[#f8fafc] p-3 dark:border-slate-800 dark:bg-slate-800/40">
                    <div className="flex items-center justify-between">
                      <span className="text-[11px] font-semibold text-slate-500">
                        Dự báo điểm N3
                      </span>
                      <span
                        className={`text-sm font-black ${
                          predicted.predicted_pass ? 'text-emerald-600' : 'text-rose-600'
                        }`}
                      >
                        {predicted.total}/180
                      </span>
                    </div>
                    <div className="mt-2 grid grid-cols-3 gap-1.5 text-center text-[10px]">
                      <div className="rounded bg-white py-1 dark:bg-slate-900">
                        <span className="block text-slate-400">Ngôn ngữ</span>
                        <span className="font-bold text-slate-800 dark:text-slate-100">
                          {predicted.col1_language}/60
                        </span>
                      </div>
                      <div className="rounded bg-white py-1 dark:bg-slate-900">
                        <span className="block text-slate-400">Đọc hiểu</span>
                        <span className="font-bold text-slate-800 dark:text-slate-100">
                          {predicted.col2_reading}/60
                        </span>
                      </div>
                      <div className="rounded bg-white py-1 dark:bg-slate-900">
                        <span className="block text-slate-400">Nghe hiểu</span>
                        <span className="font-bold text-slate-800 dark:text-slate-100">
                          {predicted.col3_listening}/60
                        </span>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Strict Mode Toggle Card */}
            <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-[#1d6ae5] dark:text-sky-400" />
                  <span className="text-xs font-bold text-slate-900 dark:text-white">
                    Phòng thi nghiêm ngặt
                  </span>
                </div>
                <button
                  type="button"
                  role="switch"
                  aria-checked={strictMode}
                  onClick={() => setStrictMode((v) => !v)}
                  className={`relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors ${
                    strictMode ? 'bg-[#1d6ae5]' : 'bg-slate-300 dark:bg-slate-700'
                  }`}
                >
                  <span
                    className={`inline-block h-3.5 w-3.5 transform rounded-full bg-white shadow-xs transition-transform ${
                      strictMode ? 'translate-x-[18px]' : 'translate-x-0.5'
                    }`}
                  />
                </button>
              </div>
              <p className="mt-2 text-[11px] leading-relaxed text-slate-500 dark:text-slate-400">
                {strictMode
                  ? 'Bật: Thi liền 3 phần, khóa tua Audio và chỉ xem đáp án sau khi nộp toàn bộ đề.'
                  : 'Tắt (Mặc định): Cho phép tua nghe -5s/+5s và xem giải thích chi tiết ngay sau từng phần.'}
              </p>
            </div>

            {/* Recent Scores Card */}
            <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                  Lượt thi gần đây
                </h3>
                {onNavigateDashboard && (
                  <button
                    type="button"
                    onClick={onNavigateDashboard}
                    className="inline-flex items-center gap-1 text-[11px] font-bold text-[#1d6ae5] hover:underline dark:text-sky-400"
                  >
                    <BarChart3 className="h-3 w-3" /> Chi tiết
                  </button>
                )}
              </div>

              {recentAttempts.length === 0 ? (
                <div className="rounded-xl bg-[#f4f7fa] p-3 text-xs text-slate-500 dark:bg-slate-800/70 dark:text-slate-400">
                  Bạn chưa hoàn thành bài thi nào. Hãy chọn một đề để bắt đầu!
                </div>
              ) : (
                <div className="space-y-2">
                  {recentAttempts.slice(0, 5).map((a) => (
                    <div
                      key={a.attempt_id}
                      className="flex items-center justify-between gap-2 rounded-xl bg-[#f8fafc] px-3 py-2 text-xs dark:bg-slate-800/60"
                    >
                      <span className="truncate font-semibold text-slate-800 dark:text-slate-200">
                        {a.exam_title}
                      </span>
                      <span
                        className={`shrink-0 rounded-md px-1.5 py-0.5 text-[11px] font-bold tabular-nums ${
                          a.status !== 'completed'
                            ? 'bg-blue-50 text-[#1d6ae5] dark:bg-sky-900/50 dark:text-sky-300'
                            : a.passed
                              ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300'
                              : 'bg-rose-100 text-rose-700 dark:bg-rose-900/50 dark:text-rose-300'
                        }`}
                      >
                        {a.total_score !== null
                          ? `${a.total_score}/180`
                          : a.status === 'completed'
                            ? 'Xong'
                            : 'Đang làm'}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </aside>
        </div>
      </div>
    );
  }

  // ===================== PHASE 2: POST-SUBMIT REVIEW =====================
  if (phase === 'review' && completedReviews.length > 0) {
    const activeReview = completedReviews[reviewSectionIdx] ?? completedReviews[0];
    const finalRes =
      completedReviews.find((r) => r.final_jlpt_result !== null)?.final_jlpt_result ?? null;

    return (
      <div className="space-y-4">
        {completedReviews.length > 1 && (
          <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-slate-200/80 bg-white p-2.5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <span className="px-2 text-xs font-bold text-slate-500">Xem lại phần:</span>
            {completedReviews.map((rev, idx) => (
              <button
                key={rev.section_result.section_code}
                type="button"
                onClick={() => setReviewSectionIdx(idx)}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-bold transition ${
                  idx === reviewSectionIdx
                    ? 'bg-[#1d6ae5] text-white'
                    : 'bg-[#f4f7fa] text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {sectionTitleJa(rev.section_result.section_code)} ({rev.section_result.scaled_score_60}/60)
              </button>
            ))}
          </div>
        )}

        {finalRes && activeReview.final_jlpt_result === null && (
          <JlptResultCertificate
            examTitle={session?.examTitle || 'JLPT N3 Mock'}
            result={finalRes}
            onRestart={() => {
              setPhase('picker');
              void loadPickerData();
            }}
          />
        )}

        <SectionReviewPanel
          examTitle={session?.examTitle || 'JLPT N3 Mock'}
          sectionResult={activeReview.section_result}
          mondaiBreakdown={activeReview.mondai_breakdown}
          gradedPassages={activeReview.graded_passages}
          gradedQuestions={activeReview.graded_questions}
          nextSectionCode={activeReview.next_section_code}
          finalJlptResult={activeReview.final_jlpt_result}
          onStartNextSection={handleLoadNextSection}
          onExitToPicker={() => {
            setPhase('picker');
            void loadPickerData();
          }}
        />
      </div>
    );
  }

  // ===================== PHASE 3: FOCUSED FULL-SCREEN LIVE EXAM (Screenshots 1,3,4,5,8) =====================
  if (!session) return null;

  const answeredCount = session.questions.filter(
    (q) =>
      answersByQid[q.id]?.selected_option !== null &&
      answersByQid[q.id]?.selected_option !== undefined,
  ).length;
  const isSingleSectionExam = session.sections.length <= 1;

  const renderMaziiQuestionCard = (
    q: ExamQuestion,
    flatIndex: number,
    displayLabel: string,
  ) => {
    const ans = answersByQid[q.id] ?? {
      question_id: q.id,
      selected_option: null,
      star_order: null,
      is_flagged: false,
      time_spent_sec: 0,
    };

    const isListening = session.activeSectionCode === 'choukai' || Boolean(q.audio_url);

    return (
      <div key={q.id} id={`exam-q-${q.id}`} className="space-y-3">
        {/* Listening Audio Bar ABOVE Question Card (exact layout of Screenshots 1 & 8) */}
        {q.audio_url && (
          <ChoukaiAudioPlayer
            src={q.audio_url}
            isLiveExam
            strictLock={session.strictMode}
          />
        )}

        {/* Crisp White Mazii Question Card */}
        <div
          onClick={() => {
            if (activeQIndex !== flatIndex) {
              accumulateCurrentQuestionTime();
              setActiveQIndex(flatIndex);
            }
          }}
          className="rounded-xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.03)] transition dark:border-slate-800 dark:bg-slate-900"
        >
          {/* Top Row: Subtle Gray Square Badge + Inline Japanese Stem + Subtle Flag Icon */}
          <div className="flex items-start justify-between gap-3">
            <div className="flex min-w-0 flex-1 items-start gap-2.5">
              <span className="mt-0.5 inline-flex min-w-[26px] shrink-0 items-center justify-center rounded-md bg-[#f1f5f9] px-1.5 py-0.5 text-xs font-bold text-slate-700 tabular-nums dark:bg-slate-800 dark:text-slate-200">
                {displayLabel}
              </span>

              {q.stem_ja ? (
                <div className="min-w-0 flex-1 text-[15.5px] font-normal leading-[1.9] text-slate-900 dark:text-slate-100">
                  <RichJapaneseText
                    inline
                    text={q.stem_ja}
                    showFurigana={false}
                    enableWordClick={false}
                  />
                </div>
              ) : (
                isListening && (
                  <span className="text-xs font-medium text-slate-400">
                    Nghe đoạn hội thoại và chọn đáp án đúng
                  </span>
                )
              )}
            </div>

            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                updateQuestionAnswer(q.id, { is_flagged: !ans.is_flagged }, flatIndex);
              }}
              title={ans.is_flagged ? 'Bỏ gắn cờ (F)' : 'Gắn cờ xem lại (F)'}
              aria-label="Gắn cờ câu hỏi"
              className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg transition ${
                ans.is_flagged
                  ? 'bg-amber-100 text-amber-600 dark:bg-amber-900/50 dark:text-amber-300'
                  : 'text-slate-300 hover:bg-slate-100 hover:text-slate-600 dark:text-slate-600 dark:hover:bg-slate-800 dark:hover:text-slate-300'
              }`}
            >
              <Flag className="h-3.5 w-3.5" />
            </button>
          </div>

          {/* Crisp Centered Listening / Visual Illustration Image (Screenshot 8) */}
          {q.image_url && (
            <div className="my-4 flex justify-center">
              <img
                src={q.image_url}
                alt={`Minh họa câu ${displayLabel}`}
                className="max-h-[420px] w-auto max-w-full rounded-lg border border-slate-100 bg-white object-contain dark:border-slate-800"
              />
            </div>
          )}

          {/* Star Puzzle Builder for Mondai 2 ★ Ordering (Screenshot 4) */}
          {q.star_target_index !== null && (
            <div className="mt-4">
              <StarPuzzleBuilder
                options={q.options}
                starTargetIndex={q.star_target_index}
                starOrder={ans.star_order}
                selectedOption={ans.selected_option}
                onChange={(nextOrder, nextSelected) =>
                  updateQuestionAnswer(
                    q.id,
                    {
                      star_order: nextOrder.length ? nextOrder : null,
                      selected_option: nextSelected,
                    },
                    flatIndex,
                  )
                }
              />
            </div>
          )}

          {/* Full-Width Stacked Rounded Radio Option Rows (Screenshots 1, 3, 4, 5, 8) */}
          <div className="mt-4 space-y-2.5">
            {q.options.map((opt, idx) => {
              const optNum = idx + 1;
              const selected = ans.selected_option === optNum;

              return (
                <button
                  key={optNum}
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    updateQuestionAnswer(q.id, { selected_option: optNum }, flatIndex);
                  }}
                  className={`flex w-full items-center gap-3 rounded-xl border px-4 py-3 text-left transition ${
                    selected
                      ? 'border-[#1d6ae5] bg-[#eff6ff]/65 ring-1 ring-[#1d6ae5]/25 dark:border-sky-400 dark:bg-sky-950/40'
                      : 'border-slate-200/85 bg-white hover:border-[#1d6ae5]/55 hover:bg-blue-50/25 dark:border-slate-800 dark:bg-slate-900/60 dark:hover:border-sky-500/60'
                  }`}
                >
                  {/* Circular Radio Indicator */}
                  <span
                    className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-full border-2 transition ${
                      selected
                        ? 'border-[#1d6ae5] dark:border-sky-400'
                        : 'border-slate-300 dark:border-slate-600'
                    }`}
                  >
                    {selected && (
                      <span className="h-2 w-2 rounded-full bg-[#1d6ae5] dark:bg-sky-400" />
                    )}
                  </span>

                  {!q.hide_option_text_in_exam ? (
                    <RichJapaneseText
                      inline
                      text={opt}
                      showFurigana={false}
                      enableWordClick={false}
                      className={`text-[14.5px] leading-[1.7] ${
                        selected
                          ? 'font-semibold text-slate-900 dark:text-white'
                          : 'font-normal text-slate-800 dark:text-slate-200'
                      }`}
                    />
                  ) : (
                    <span className="text-sm font-medium text-slate-700 dark:text-slate-200">
                      {optNum}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      </div>
    );
  };

  const renderPassageBlock = (p: ExamPassage, badgeNum: string | null) => (
    <div className="rounded-xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.03)] dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-3 flex items-start justify-between gap-2">
        <div className="flex items-start gap-2.5">
          {badgeNum && (
            <span className="mt-0.5 inline-flex min-w-[26px] shrink-0 items-center justify-center rounded-md bg-[#f1f5f9] px-1.5 py-0.5 text-xs font-bold text-slate-700 dark:bg-slate-800 dark:text-slate-200">
              {badgeNum}
            </span>
          )}
          <div className="flex items-center gap-1.5 text-xs font-bold text-slate-700 dark:text-slate-200">
            <BookOpen className="h-3.5 w-3.5 text-[#1d6ae5] dark:text-sky-400" />
            <span className="font-jp">
              {p.title || `問題　次の文章を読んで、質問に答えなさい。`}
            </span>
          </div>
        </div>

        <button
          type="button"
          onClick={() => setSplitPassages((v) => !v)}
          className={`hidden shrink-0 items-center gap-1 rounded-lg border px-2 py-1 text-[11px] font-semibold transition lg:inline-flex ${
            splitPassages
              ? 'border-[#1d6ae5] bg-blue-50 text-[#1d6ae5] dark:border-sky-400 dark:bg-sky-950/50 dark:text-sky-300'
              : 'border-slate-200 bg-[#f8fafc] text-slate-500 hover:text-slate-800 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-400'
          }`}
          title="Chuyển bố cục chia đôi màn hình cho bài đọc"
        >
          <Columns2 className="h-3 w-3" />
          <span>{splitPassages ? 'Đang chia đôi' : 'Chia đôi'}</span>
        </button>
      </div>

      {p.media_image_url && (
        <div className="mb-4 flex justify-center">
          <img
            src={p.media_image_url}
            alt={p.title}
            className="max-h-96 rounded-lg border border-slate-200 object-contain dark:border-slate-700"
          />
        </div>
      )}

      {p.content_ja && (
        <RichJapaneseText
          text={p.content_ja}
          showFurigana={false}
          enableWordClick={false}
          className="text-[15.5px] leading-[2.05] text-slate-800 dark:text-slate-100"
        />
      )}
    </div>
  );

  // Stacked Right Question Map Sidebar Cards (exact match to Screenshots 1,3,4,5,8)
  const renderRightSectionMaps = () => (
    <div className="space-y-3">
      {session.sections.map((sec) => {
        const isActiveSection = sec.section_code === session.activeSectionCode;
        return (
          <div
            key={sec.id}
            className="rounded-xl border border-slate-200/80 bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,0.03)] dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="mb-3 flex items-center justify-between border-b border-slate-100 pb-2.5 dark:border-slate-800">
              <h3 className="font-jp text-xs font-bold text-slate-900 dark:text-white">
                {sectionTitleJa(sec.section_code)}
              </h3>
              <span className="text-[11px] font-medium text-slate-400">
                {isActiveSection ? `${answeredCount}/${session.questions.length}` : `${sec.question_count} câu`}
              </span>
            </div>

            {isActiveSection ? (
              <div className="grid grid-cols-5 gap-2">
                {session.questions.map((q, idx) => {
                  const ans = answersByQid[q.id];
                  const isAnswered =
                    ans?.selected_option !== null && ans?.selected_option !== undefined;
                  const isFlagged = Boolean(ans?.is_flagged);
                  const isCurrent = idx === activeQIndex;
                  const lbl = questionLabels.get(q.id) ?? String(q.question_number);

                  let btnCls =
                    'border-transparent bg-[#f1f5f9] text-slate-700 hover:bg-slate-200/80 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700';
                  if (isCurrent) {
                    btnCls =
                      'border-2 border-[#1d6ae5] bg-white font-bold text-[#1d6ae5] dark:border-sky-400 dark:bg-slate-900 dark:text-sky-400';
                  } else if (isAnswered) {
                    btnCls =
                      'border-[#93c5fd] bg-[#dbeafe] font-bold text-[#1565c0] dark:border-sky-700 dark:bg-sky-900/50 dark:text-sky-200';
                  }

                  return (
                    <button
                      key={q.id}
                      type="button"
                      onClick={() => navigateToQuestion(idx)}
                      className={`relative flex h-8 items-center justify-center rounded-lg border text-[11px] font-semibold tabular-nums transition ${btnCls}`}
                    >
                      {lbl}
                      {isFlagged && (
                        <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-amber-400 ring-1 ring-white dark:ring-slate-900" />
                      )}
                    </button>
                  );
                })}
              </div>
            ) : (
              <div
                className="grid grid-cols-5 gap-2 opacity-55"
                title="Phần thi này sẽ mở sau khi bạn nộp phần hiện tại"
              >
                {Array.from({ length: Math.min(sec.question_count, 100) }, (_, i) => (
                  <span
                    key={i}
                    className="flex h-8 items-center justify-center rounded-lg bg-[#f1f5f9] text-[11px] font-medium text-slate-500 tabular-nums dark:bg-slate-800 dark:text-slate-400"
                  >
                    {i + 1}
                  </span>
                ))}
              </div>
            )}
          </div>
        );
      })}

      {/* Compact Save Progress Button */}
      <button
        type="button"
        onClick={() => void syncToServer()}
        className="flex w-full items-center justify-center gap-1.5 rounded-xl border border-slate-200/80 bg-white py-2 text-xs font-semibold text-slate-600 shadow-2xs transition hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300"
      >
        <Save className="h-3.5 w-3.5" />
        <span>{syncMessage || 'Lưu tiến độ tạm thời'}</span>
      </button>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#eef2f6] dark:bg-[#0b1120]">
      {/* Full-Bleed Sticky White Exam Top Header matching Screenshots 1, 3, 4, 5, 8 */}
      <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-2 border-b border-slate-200/80 bg-white px-4 shadow-[0_1px_2px_rgba(15,23,42,0.04)] sm:px-6 dark:border-slate-800 dark:bg-slate-900">
        {/* Left: Exit */}
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleExitLiveExam}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200/80 bg-[#f4f7fa] px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-200/70 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
          >
            <X className="h-3.5 w-3.5" />
            <span>Thoát</span>
          </button>
        </div>

        {/* Center: Exam Title · N3 + Soft-Red Countdown Pill */}
        <div className="flex min-w-0 items-center gap-2.5">
          <h1 className="truncate text-xs font-bold text-slate-900 sm:text-sm dark:text-white">
            {session.examTitle}
            <span className="hidden text-slate-400 sm:inline"> · N3</span>
          </h1>
          <ExamTimer
            variant="pill"
            sessionKey={`${session.attemptId}-${session.activeSectionCode}`}
            initialRemainingSec={session.initialRemainingSec}
            onRemainingChange={handleTimerTick}
            onExpire={handleSubmitSection}
          />
        </div>

        {/* Right: Đã làm X/Y Pill + Royal-Blue Nộp bài Button */}
        <div className="flex shrink-0 items-center gap-2">
          <span className="hidden rounded-lg bg-[#f1f5f9] px-3 py-1.5 text-xs font-semibold text-slate-700 tabular-nums sm:inline-block dark:bg-slate-800 dark:text-slate-200">
            Đã làm: {answeredCount}/{session.questions.length}
          </span>
          <button
            type="button"
            disabled={submitting}
            onClick={() => void handleSubmitSection()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#1d6ae5] px-4 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-[#1557c0] disabled:opacity-50"
          >
            {submitting ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <CheckCircle2 className="h-3.5 w-3.5" />
            )}
            <span>{isSingleSectionExam ? 'Nộp bài' : 'Nộp phần này'}</span>
          </button>
        </div>
      </header>

      {errorMsg && (
        <div className="mx-auto mt-4 max-w-[1060px] px-4">
          <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-semibold text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        </div>
      )}

      {/* Centered 2-Column Exam Content (Left Question Stream + Right Sticky Section Map) */}
      <div className="mx-auto flex max-w-[1060px] items-start gap-5 px-4 py-6">
        {/* Left Question Column */}
        <div className="min-w-0 flex-1 space-y-5">
          {/* Section Banner Card matching Screenshots 3 & 5 */}
          <div className="flex items-center justify-between rounded-xl border border-slate-200/80 bg-white px-5 py-3.5 shadow-[0_1px_2px_rgba(15,23,42,0.03)] dark:border-slate-800 dark:bg-slate-900">
            <span className="font-jp text-[15px] font-bold text-[#1d6ae5] dark:text-sky-400">
              {sectionTitleJa(session.activeSectionCode)}
            </span>
            <span className="text-xs font-bold text-slate-800 dark:text-slate-200">
              {session.questions.length} câu
            </span>
          </div>

          {/* Mondai Blocks */}
          {mondaiBlocks.map((block) => {
            const banner = getMondaiBanner(
              session.activeSectionCode,
              block.skillDomain,
              block.mondaiNumber,
            );
            return (
              <section key={block.key} className="space-y-4">
                {/* Clean Mondai Instruction Text matching Screenshots 1, 3, 5 */}
                <div className="px-1 pt-1">
                  <p className="font-jp text-[13.5px] font-medium leading-relaxed text-slate-700 dark:text-slate-300">
                    {banner.titleJa}
                  </p>
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                    {banner.subtitleVi}
                  </p>
                </div>

                {block.subGroups.map((sg) => {
                  const skipListeningPassage =
                    Boolean(sg.passage) &&
                    session.activeSectionCode === 'choukai' &&
                    (!sg.passage!.content_ja?.trim() ||
                      sg.questions.some(
                        (entry) =>
                          Boolean(entry.question.image_url) &&
                          entry.question.image_url === sg.passage?.media_image_url,
                      ));
                  const showPassage = Boolean(sg.passage) && !skipListeningPassage;

                  if (showPassage && sg.passage && splitPassages) {
                    return (
                      <div key={sg.key} className="grid grid-cols-1 gap-4 lg:grid-cols-12">
                        <div className="lg:col-span-6">
                          <div className="lg:sticky lg:top-[72px] lg:max-h-[calc(100vh-92px)] lg:overflow-y-auto lg:pr-1">
                            {renderPassageBlock(sg.passage, sg.passageBadge)}
                          </div>
                        </div>
                        <div className="space-y-4 lg:col-span-6">
                          {sg.questions.map(({ question, flatIndex, label }) =>
                            renderMaziiQuestionCard(question, flatIndex, label),
                          )}
                        </div>
                      </div>
                    );
                  }

                  if (showPassage && sg.passage) {
                    return (
                      <div key={sg.key} className="space-y-4">
                        {renderPassageBlock(sg.passage, sg.passageBadge)}
                        {sg.questions.map(({ question, flatIndex, label }) =>
                          renderMaziiQuestionCard(question, flatIndex, label),
                        )}
                      </div>
                    );
                  }

                  return (
                    <div key={sg.key} className="space-y-4">
                      {sg.questions.map(({ question, flatIndex, label }) =>
                        renderMaziiQuestionCard(question, flatIndex, label),
                      )}
                    </div>
                  );
                })}
              </section>
            );
          })}
        </div>

        {/* Right Sticky Section Map Column (Desktop lg+) */}
        <aside className="hidden w-[256px] shrink-0 lg:sticky lg:top-[74px] lg:block lg:max-h-[calc(100vh-92px)] lg:overflow-y-auto lg:pr-1">
          {renderRightSectionMaps()}
        </aside>
      </div>

      {/* Mobile Floating Map Trigger */}
      <button
        type="button"
        onClick={() => setMobileMapOpen(true)}
        className="fixed bottom-5 right-5 z-30 inline-flex items-center gap-2 rounded-full bg-[#1d6ae5] px-4 py-2.5 text-xs font-bold text-white shadow-lg lg:hidden"
      >
        <ClipboardList className="h-4 w-4" />
        <span>
          {answeredCount}/{session.questions.length}
        </span>
      </button>

      {/* Mobile Slide-Over Map */}
      {mobileMapOpen && (
        <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/45 lg:hidden">
          <div
            className="flex-1"
            onClick={() => setMobileMapOpen(false)}
          />
          <div className="h-full w-80 overflow-y-auto bg-[#eef2f6] p-4 shadow-2xl dark:bg-[#0b1120]">
            <div className="mb-3 flex items-center justify-between">
              <span className="flex items-center gap-1.5 text-xs font-bold text-slate-900 dark:text-white">
                <Layers className="h-4 w-4 text-[#1d6ae5]" />
                Bản đồ câu hỏi
              </span>
              <button
                type="button"
                onClick={() => setMobileMapOpen(false)}
                className="rounded-lg p-1 text-slate-500 hover:bg-white dark:hover:bg-slate-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            {renderRightSectionMaps()}
          </div>
        </div>
      )}
    </div>
  );
};
