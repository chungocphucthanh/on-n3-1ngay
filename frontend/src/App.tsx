import React, { useEffect, useState } from 'react';
import { api } from './lib/api';
import { useExamLockStore } from './stores/examLockStore';
import { useThemeStore } from './stores/themeStore';
import {
  FlashcardStudyView,
  type FlashcardLaunchConfig,
} from './components/FlashcardStudyView';
import { MaziiLookupDrawer } from './components/MaziiLookupDrawer';
import { SelectionPopover } from './components/SelectionPopover';
import { MaziiAppShell, type AppRoute } from './components/TopNav';
import { DashboardPage } from './pages/DashboardPage';
import { FullMockExamPage } from './pages/FullMockExamPage';
import { LearningHubPage } from './pages/LearningHubPage';
import { MistakeNotebookPage } from './pages/MistakeNotebookPage';
import { QuarantineQueuePage } from './pages/QuarantineQueuePage';
import { SkillDrillHubPage } from './pages/SkillDrillHubPage';

export const App: React.FC = () => {
  const [activeRoute, setActiveRoute] = useState<AppRoute>('mock');
  const [mistakesDueCount, setMistakesDueCount] = useState<number>(0);
  const [quarantineCount, setQuarantineCount] = useState<number>(0);
  const [flashcardSession, setFlashcardSession] = useState<FlashcardLaunchConfig | null>(null);
  const isLiveExam = useExamLockStore((s) => s.isLiveExam);

  // Initialize theme store subscription so html.dark class stays synced
  useThemeStore((s) => s.isDark);

  useEffect(() => {
    api
      .getDashboardSummary()
      .then((res) => {
        setMistakesDueCount(res.srs_due_today.mistakes_due);
        setQuarantineCount(res.totals.quarantine_questions);
      })
      .catch(() => {
        // ignore initial badge fetch failure
      });
  }, []);

  const handleNavigate = (route: AppRoute) => {
    if (flashcardSession) {
      setFlashcardSession(null);
    }
    if (route === activeRoute) return;
    if (isLiveExam && activeRoute === 'mock') {
      const ok = window.confirm(
        'Bạn đang trong bài thi thử JLPT N3 (tiến độ đã được lưu cục bộ). Bạn có chắc muốn tạm rời phòng thi?',
      );
      if (!ok) return;
    }
    setActiveRoute(route);
    window.scrollTo({ top: 0, behavior: 'instant' as ScrollBehavior });
  };

  const hideChrome = isLiveExam || Boolean(flashcardSession);

  return (
    <MaziiAppShell
      activeRoute={activeRoute}
      onNavigate={handleNavigate}
      onOpenFlashcards={() => setFlashcardSession({ title: 'Sổ tay từ vựng N3' })}
      isLiveExam={isLiveExam}
      hideChrome={hideChrome}
      mistakesDueCount={mistakesDueCount}
      quarantineCount={quarantineCount}
    >
      {flashcardSession ? (
        <FlashcardStudyView
          config={flashcardSession}
          onExit={() => setFlashcardSession(null)}
        />
      ) : (
        <>
          {activeRoute === 'learning' && (
            <LearningHubPage
              mistakesDueCount={mistakesDueCount}
              onLaunchFlashcards={(cfg) => setFlashcardSession(cfg)}
              onNavigateMistakes={() => handleNavigate('mistakes')}
            />
          )}
          {activeRoute === 'mock' && (
            <FullMockExamPage
              onNavigateDashboard={() => handleNavigate('dashboard')}
              onNavigateMistakes={() => handleNavigate('mistakes')}
            />
          )}
          {activeRoute === 'drills' && (
            <SkillDrillHubPage
              onLaunchFlashcards={(cfg) => setFlashcardSession(cfg)}
            />
          )}
          {activeRoute === 'mistakes' && (
            <MistakeNotebookPage onCountChange={setMistakesDueCount} />
          )}
          {activeRoute === 'dashboard' && (
            <DashboardPage
              onNavigate={handleNavigate}
              onSyncCounts={(mDue, qTotal) => {
                setMistakesDueCount(mDue);
                setQuarantineCount(qTotal);
              }}
            />
          )}
          {activeRoute === 'quarantine' && (
            <QuarantineQueuePage onCountChange={setQuarantineCount} />
          )}
        </>
      )}

      {/* Global Mazii Detail Modal & Selection Popover (unlocked in FlashCard, locked in Live Exam) */}
      {!isLiveExam && <MaziiLookupDrawer />}
      <SelectionPopover disabled={isLiveExam} />
    </MaziiAppShell>
  );
};

export default App;
