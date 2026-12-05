import React, { useEffect, useRef, useState } from 'react';
import { Clock } from 'lucide-react';
import { formatTimerHMS } from '../lib/format';

interface ExamTimerProps {
  /** Changes only when starting/switching a section or resuming */
  sessionKey: string;
  initialRemainingSec: number;
  paused?: boolean;
  /** 'pill' matches the compact soft-red Mazii header pill (Screenshots 1,3,4,5,8) */
  variant?: 'pill' | 'card';
  /** Called periodically (or every tick via ref) without re-rendering parent */
  onRemainingChange?: (remainingSec: number) => void;
  onExpire: () => void;
}

export const ExamTimer: React.FC<ExamTimerProps> = React.memo(
  ({
    sessionKey,
    initialRemainingSec,
    paused = false,
    variant = 'pill',
    onRemainingChange,
    onExpire,
  }) => {
    const [remainingSec, setRemainingSec] = useState<number>(initialRemainingSec);
    const onRemainingRef = useRef(onRemainingChange);
    const onExpireRef = useRef(onExpire);
    const expiredFiredRef = useRef(false);

    onRemainingRef.current = onRemainingChange;
    onExpireRef.current = onExpire;

    useEffect(() => {
      setRemainingSec(Math.max(0, Math.floor(initialRemainingSec)));
      expiredFiredRef.current = false;
    }, [sessionKey, initialRemainingSec]);

    useEffect(() => {
      if (paused) return;
      const timer = window.setInterval(() => {
        setRemainingSec((prev) => {
          const next = Math.max(0, prev - 1);
          onRemainingRef.current?.(next);
          if (next === 0 && !expiredFiredRef.current) {
            expiredFiredRef.current = true;
            window.setTimeout(() => onExpireRef.current(), 0);
          }
          return next;
        });
      }, 1000);
      return () => window.clearInterval(timer);
    }, [paused, sessionKey]);

    const isCritical = remainingSec <= 120;

    if (variant === 'pill') {
      return (
        <div
          className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 font-mono text-xs font-bold tabular-nums transition-colors ${
            isCritical
              ? 'animate-pulse bg-rose-600 text-white'
              : 'bg-[#fde8e8] text-[#dc2626] dark:bg-rose-950/70 dark:text-rose-300'
          }`}
          title="Thời gian làm bài còn lại"
        >
          <Clock className="h-3.5 w-3.5 shrink-0" />
          <span>{formatTimerHMS(remainingSec)}</span>
        </div>
      );
    }

    return (
      <div
        className={`inline-flex items-center gap-2 rounded-xl border px-3.5 py-2 font-mono text-sm font-extrabold tabular-nums transition-colors ${
          isCritical
            ? 'animate-pulse border-rose-300 bg-rose-50 text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300'
            : 'border-rose-200 bg-[#fde8e8]/70 text-[#dc2626] dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-300'
        }`}
      >
        <Clock className="h-4 w-4 shrink-0" />
        <span>{formatTimerHMS(remainingSec)}</span>
      </div>
    );
  },
);

ExamTimer.displayName = 'ExamTimer';
