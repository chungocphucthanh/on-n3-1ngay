import React, { useEffect, useRef, useState } from 'react';
import {
  BarChart3,
  BookMarked,
  BookOpen,
  ClipboardCheck,
  Dumbbell,
  Layers,
  Lock,
  Menu,
  Moon,
  Search,
  ShieldAlert,
  Sun,
  X,
} from 'lucide-react';
import { useDictStore } from '../stores/dictStore';
import { useThemeStore } from '../stores/themeStore';

export type AppRoute =
  | 'learning'
  | 'mock'
  | 'drills'
  | 'mistakes'
  | 'dashboard'
  | 'quarantine';

export const ROUTE_TITLES: Record<AppRoute, string> = {
  learning: 'Học tập',
  mock: 'Thi thử',
  drills: 'Luyện kỹ năng',
  mistakes: 'Sổ tay câu sai',
  dashboard: 'Tổng quan năng lực',
  quarantine: 'Kiểm duyệt đề thi',
};

interface MaziiShellProps {
  activeRoute: AppRoute;
  onNavigate: (route: AppRoute) => void;
  onOpenFlashcards: () => void;
  isLiveExam: boolean;
  hideChrome?: boolean;
  mistakesDueCount?: number;
  quarantineCount?: number;
  children: React.ReactNode;
}

export const MaziiAppShell: React.FC<MaziiShellProps> = ({
  activeRoute,
  onNavigate,
  onOpenFlashcards,
  isLiveExam,
  hideChrome = false,
  mistakesDueCount = 0,
  quarantineCount = 0,
  children,
}) => {
  const { isDark, toggleTheme } = useThemeStore();
  const { openDrawer } = useDictStore();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [searchText, setSearchText] = useState('');
  const searchInputRef = useRef<HTMLInputElement | null>(null);

  // Global Ctrl+K / Cmd+K shortcut for Mazii Dictionary Modal
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (isLiveExam) return;
        if (hideChrome) {
          openDrawer({ query: '', tab: 'vocab', kanjiLiteral: null });
          return;
        }
        searchInputRef.current?.focus();
        searchInputRef.current?.select();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isLiveExam, hideChrome, openDrawer]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (isLiveExam) return;
    openDrawer({
      query: searchText.trim(),
      tab: 'vocab',
      kanjiLiteral: null,
    });
  };

  const primaryNav: {
    id: AppRoute | 'dict';
    label: string;
    icon: React.ReactNode;
    badge?: number;
    badgeColor?: 'rose' | 'amber';
  }[] = [
    {
      id: 'dict',
      label: 'Tra cứu',
      icon: <Search className="h-[18px] w-[18px] shrink-0" />,
    },
    {
      id: 'learning',
      label: 'Học tập',
      icon: <BookOpen className="h-[18px] w-[18px] shrink-0" />,
    },
    {
      id: 'mock',
      label: 'Thi thử',
      icon: <ClipboardCheck className="h-[18px] w-[18px] shrink-0" />,
    },
    {
      id: 'drills',
      label: 'Luyện kỹ năng',
      icon: <Dumbbell className="h-[18px] w-[18px] shrink-0" />,
    },
    {
      id: 'dashboard',
      label: 'Tổng quan',
      icon: <BarChart3 className="h-[18px] w-[18px] shrink-0" />,
    },
  ];

  const secondaryNav: {
    id: AppRoute | 'flashcard';
    label: string;
    icon: React.ReactNode;
    badge?: number;
    badgeColor?: 'rose' | 'amber';
  }[] = [
    {
      id: 'flashcard',
      label: 'FlashCard SRS',
      icon: <Layers className="h-[18px] w-[18px] shrink-0" />,
    },
    {
      id: 'mistakes',
      label: 'Sổ tay câu sai',
      icon: <BookMarked className="h-[18px] w-[18px] shrink-0" />,
      badge: mistakesDueCount,
      badgeColor: 'rose',
    },
    {
      id: 'quarantine',
      label: 'Kiểm duyệt',
      icon: <ShieldAlert className="h-[18px] w-[18px] shrink-0" />,
      badge: quarantineCount,
      badgeColor: 'amber',
    },
  ];

  const handleNavClick = (id: AppRoute | 'dict' | 'flashcard') => {
    setSidebarOpen(false);
    if (id === 'dict') {
      if (!isLiveExam) {
        openDrawer({ query: searchText.trim(), tab: 'vocab', kanjiLiteral: null });
      }
      return;
    }
    if (id === 'flashcard') {
      onOpenFlashcards();
      return;
    }
    onNavigate(id);
  };

  const renderSidebarContent = (collapsed: boolean) => (
    <div className="mazii-sidebar-bg flex h-full flex-col text-white select-none">
      {/* Brand Header matching Mazii Screenshot 6 & 7 */}
      <div className="flex h-14 items-center justify-between px-3.5">
        <div className="flex items-center gap-2.5 overflow-hidden">
          <button
            type="button"
            onClick={() => {
              if (window.innerWidth >= 1024) {
                setSidebarCollapsed((c) => !c);
              } else {
                setSidebarOpen(false);
              }
            }}
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-white/85 transition hover:bg-white/15 hover:text-white"
            aria-label="Thu gọn thanh điều hướng"
            title="Thu gọn / Mở rộng menu"
          >
            <Menu className="h-5 w-5" />
          </button>

          {!collapsed && (
            <button
              type="button"
              onClick={() => onNavigate('mock')}
              className="flex items-center gap-1.5 text-left"
            >
              <span className="flex items-center text-[21px] font-black tracking-tight text-white">
                m
                <span className="mx-0.5 inline-flex h-6 w-6 items-center justify-center rounded-full bg-white/95 font-jp text-sm font-black text-[#1565c0] shadow-xs">
                  あ
                </span>
                zii
              </span>
              <span className="rounded bg-white/20 px-1.5 py-0.5 text-[10px] font-extrabold tracking-wide text-white">
                N3
              </span>
            </button>
          )}
        </div>

        {/* Mobile close icon */}
        <button
          type="button"
          onClick={() => setSidebarOpen(false)}
          className="flex h-8 w-8 items-center justify-center rounded-lg text-white/80 hover:bg-white/15 lg:hidden"
          aria-label="Đóng menu"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Primary Nav */}
      <nav className="flex-1 space-y-1 overflow-y-auto px-2.5 py-3">
        {primaryNav.map((item) => {
          const active = item.id !== 'dict' && activeRoute === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => handleNavClick(item.id)}
              title={collapsed ? item.label : undefined}
              className={`group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-[13.5px] transition-all ${
                collapsed ? 'justify-center px-2' : ''
              } ${
                active
                  ? 'bg-white font-bold text-[#1565c0] shadow-sm'
                  : 'font-medium text-white/90 hover:bg-white/15 hover:text-white'
              }`}
            >
              <span className={active ? 'text-[#1565c0]' : 'text-white/85 group-hover:text-white'}>
                {item.icon}
              </span>
              {!collapsed && <span className="truncate">{item.label}</span>}
            </button>
          );
        })}

        <div className="my-3.5 border-t border-white/15" />

        {secondaryNav.map((item) => {
          const active = item.id !== 'flashcard' && activeRoute === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => handleNavClick(item.id)}
              title={collapsed ? item.label : undefined}
              className={`group relative flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-[13.5px] transition-all ${
                collapsed ? 'justify-center px-2' : 'justify-between'
              } ${
                active
                  ? 'bg-white font-bold text-[#1565c0] shadow-sm'
                  : 'font-medium text-white/90 hover:bg-white/15 hover:text-white'
              }`}
            >
              <span className="flex min-w-0 items-center gap-3">
                <span className={active ? 'text-[#1565c0]' : 'text-white/85 group-hover:text-white'}>
                  {item.icon}
                </span>
                {!collapsed && <span className="truncate">{item.label}</span>}
              </span>

              {item.badge !== undefined && item.badge > 0 && (
                <span
                  className={`shrink-0 rounded-full px-1.5 py-0.5 text-[10px] font-extrabold leading-none ${
                    collapsed ? 'absolute right-1.5 top-1.5' : ''
                  } ${
                    item.badgeColor === 'rose'
                      ? active
                        ? 'bg-rose-600 text-white'
                        : 'bg-rose-500 text-white'
                      : active
                        ? 'bg-amber-500 text-slate-950'
                        : 'bg-amber-400 text-slate-950'
                  }`}
                >
                  {item.badge > 99 ? '99+' : item.badge}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Sidebar Footer */}
      {!collapsed && (
        <div className="border-t border-white/15 px-3.5 py-3">
          <div className="rounded-xl bg-white/10 px-3 py-2.5 text-[11px] text-white/85">
            <p className="font-bold text-white">JLPT N3 Local</p>
            <p className="mt-0.5 text-white/75">Từ điển · Đề thi · FlashCard Offline</p>
          </div>
        </div>
      )}
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#eef2f6] text-[#0f172a] transition-colors dark:bg-[#0b1120] dark:text-slate-100">
      {/* Desktop Fixed Left Sidebar */}
      {!hideChrome && (
        <aside
          className={`hidden shrink-0 transition-all duration-200 lg:sticky lg:top-0 lg:block lg:h-screen ${
            sidebarCollapsed ? 'lg:w-[70px]' : 'lg:w-[228px]'
          }`}
        >
          {renderSidebarContent(sidebarCollapsed)}
        </aside>
      )}

      {/* Mobile Slide-Over Sidebar */}
      {!hideChrome && sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/45 backdrop-blur-[1px]"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative z-10 h-full w-[248px] shadow-2xl">
            {renderSidebarContent(false)}
          </aside>
        </div>
      )}

      {/* Main Column — stays at identical React tree position whether hideChrome is true or false */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Clean White Top Header Bar matching Mazii Screenshots 6 & 7 */}
        {!hideChrome && (
          <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-3 border-b border-slate-200/80 bg-white px-4 shadow-[0_1px_2px_rgba(15,23,42,0.03)] sm:px-6 dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setSidebarOpen(true)}
                className="flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 lg:hidden dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                aria-label="Mở menu điều hướng"
              >
                <Menu className="h-4 w-4" />
              </button>
              <h1 className="text-[16px] font-bold tracking-tight text-slate-900 dark:text-white">
                {ROUTE_TITLES[activeRoute]}
              </h1>
            </div>

            {/* Right Quick Lookup + Theme + Level Indicator */}
            <div className="flex items-center gap-2.5">
              <form onSubmit={handleSearch} className="w-44 sm:w-64 md:w-80">
                <div className="relative flex items-center">
                  <Search className="pointer-events-none absolute left-3 h-4 w-4 text-slate-400" />
                  <input
                    ref={searchInputRef}
                    type="text"
                    disabled={isLiveExam}
                    value={searchText}
                    onChange={(e) => setSearchText(e.target.value)}
                    placeholder={isLiveExam ? 'Đang thi — Khóa tra từ' : 'Tra từ Nhật - Việt, Kanji...'}
                    aria-label="Tra cứu nhanh Mazii"
                    className="w-full rounded-xl border border-slate-200/90 bg-[#f4f7fa] py-1.5 pl-9 pr-16 text-xs font-medium text-slate-900 placeholder-slate-400 transition focus:border-[#1d6ae5] focus:bg-white focus:outline-none disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:focus:border-sky-500"
                  />
                  {isLiveExam ? (
                    <span className="absolute right-2 flex items-center gap-1 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800 dark:bg-amber-900/50 dark:text-amber-300">
                      <Lock className="h-3 w-3" />
                    </span>
                  ) : (
                    <button
                      type="submit"
                      className="absolute right-1.5 rounded-lg bg-[#1d6ae5] px-2.5 py-1 text-[11px] font-bold text-white transition hover:bg-[#1557c0]"
                    >
                      Tra
                    </button>
                  )}
                </div>
              </form>

              <button
                type="button"
                onClick={toggleTheme}
                className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-slate-200/90 bg-white text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-amber-300 dark:hover:bg-slate-700"
                title={isDark ? 'Chuyển sang giao diện Sáng' : 'Chuyển sang giao diện Tối'}
                aria-label="Đổi giao diện Sáng/Tối"
              >
                {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              </button>

              <div className="hidden items-center gap-2 rounded-full border border-slate-200/80 bg-[#f8fafc] py-1 pl-1.5 pr-3 sm:flex dark:border-slate-700 dark:bg-slate-800">
                <span className="flex h-6 w-6 items-center justify-center rounded-full bg-[#1d6ae5] text-[10px] font-extrabold text-white">
                  N3
                </span>
                <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">
                  JLPT Local
                </span>
              </div>
            </div>
          </header>
        )}

        {/* Main Content Canvas */}
        <main
          className={
            hideChrome
              ? 'w-full flex-1'
              : 'mx-auto w-full max-w-[1360px] flex-1 px-4 py-5 sm:px-6'
          }
        >
          {children}
        </main>
      </div>
    </div>
  );
};
