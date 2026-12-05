import React, { useEffect, useRef, useState } from 'react';
import { Lock, Pause, Play, Repeat, RotateCcw } from 'lucide-react';
import { formatDuration } from '../lib/format';

interface ChoukaiAudioPlayerProps {
  src: string;
  /** When true, hides speed & A-B loop; locks seeking only when strictLock is also true */
  isLiveExam: boolean;
  /** Locks seeking and -5s/+5s skips (Strict Exam Room Mode) */
  strictLock?: boolean;
  label?: string;
}

const SkipIcon: React.FC<{ direction: 'back' | 'forward' }> = ({ direction }) => (
  <span className="relative inline-flex h-7 w-7 items-center justify-center rounded-full border border-slate-300 text-[9px] font-extrabold text-slate-700 transition hover:border-[#1d6ae5] hover:text-[#1d6ae5] dark:border-slate-600 dark:text-slate-300 dark:hover:border-sky-400 dark:hover:text-sky-400">
    {direction === 'back' ? '-5' : '+5'}
  </span>
);

export const ChoukaiAudioPlayer: React.FC<ChoukaiAudioPlayerProps> = ({
  src,
  isLiveExam,
  strictLock = false,
  label,
}) => {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [playbackRate, setPlaybackRate] = useState(1);
  const [loopA, setLoopA] = useState<number | null>(null);
  const [loopB, setLoopB] = useState<number | null>(null);

  const lockSeek = isLiveExam && strictLock;

  useEffect(() => {
    setIsPlaying(false);
    setCurrentTime(0);
    setDuration(0);
    setLoopA(null);
    setLoopB(null);
    setPlaybackRate(1);
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current.playbackRate = 1;
    }
  }, [src]);

  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.playbackRate = isLiveExam ? 1 : playbackRate;
    }
  }, [playbackRate, isLiveExam]);

  const togglePlay = () => {
    const el = audioRef.current;
    if (!el) return;
    if (el.paused) {
      void el.play().catch(() => {});
    } else {
      el.pause();
    }
  };

  const skipBy = (deltaSec: number) => {
    if (lockSeek || !audioRef.current) return;
    const maxD = duration || audioRef.current.duration || 0;
    const next = Math.max(0, Math.min(maxD || Infinity, audioRef.current.currentTime + deltaSec));
    audioRef.current.currentTime = next;
    setCurrentTime(next);
  };

  const handleTimeUpdate = () => {
    const el = audioRef.current;
    if (!el) return;
    const t = el.currentTime;
    setCurrentTime(t);
    if (!isLiveExam && loopA !== null && loopB !== null && loopB > loopA && t >= loopB) {
      el.currentTime = loopA;
    }
  };

  const handleSeek = (val: number) => {
    if (lockSeek || !audioRef.current) return;
    audioRef.current.currentTime = val;
    setCurrentTime(val);
  };

  const pct = duration > 0 ? Math.min(100, (currentTime / duration) * 100) : 0;

  return (
    <div className="rounded-xl border border-slate-200/80 bg-white px-4 py-2.5 shadow-[0_1px_2px_rgba(15,23,42,0.03)] dark:border-slate-800 dark:bg-slate-900">
      <audio
        ref={audioRef}
        src={src}
        preload="metadata"
        onPlay={() => setIsPlaying(true)}
        onPause={() => setIsPlaying(false)}
        onEnded={() => setIsPlaying(false)}
        onLoadedMetadata={(e) => setDuration(e.currentTarget.duration || 0)}
        onTimeUpdate={handleTimeUpdate}
      />

      {/* Primary Mazii Inline Bar matching Screenshots 1 & 8: [-5] [▶] [+5] [───●─────] 00:00 / 00:54 */}
      <div className="flex items-center gap-3">
        <div className="flex shrink-0 items-center gap-1.5">
          <button
            type="button"
            disabled={lockSeek}
            onClick={() => skipBy(-5)}
            className="disabled:cursor-not-allowed disabled:opacity-35"
            title={lockSeek ? 'Khóa tua (Strict Mode)' : 'Lùi 5 giây'}
            aria-label="Lùi 5 giây"
          >
            <SkipIcon direction="back" />
          </button>

          <button
            type="button"
            onClick={togglePlay}
            className="flex h-8 w-8 items-center justify-center rounded-full text-slate-900 transition hover:bg-slate-100 dark:text-white dark:hover:bg-slate-800"
            aria-label={isPlaying ? 'Tạm dừng' : 'Phát audio'}
          >
            {isPlaying ? (
              <Pause className="h-4 w-4 fill-current" />
            ) : (
              <Play className="ml-0.5 h-4 w-4 fill-current" />
            )}
          </button>

          <button
            type="button"
            disabled={lockSeek}
            onClick={() => skipBy(5)}
            className="disabled:cursor-not-allowed disabled:opacity-35"
            title={lockSeek ? 'Khóa tua (Strict Mode)' : 'Tiến 5 giây'}
            aria-label="Tiến 5 giây"
          >
            <SkipIcon direction="forward" />
          </button>
        </div>

        {/* Sleek Horizontal Seek Slider / Locked Progress */}
        <div className="flex min-w-0 flex-1 items-center">
          {lockSeek ? (
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
              <div
                className="h-full rounded-full bg-[#1d6ae5] transition-all duration-200 dark:bg-sky-400"
                style={{ width: `${pct}%` }}
              />
            </div>
          ) : (
            <input
              type="range"
              min={0}
              max={duration || 1}
              step={0.1}
              value={currentTime}
              onChange={(e) => handleSeek(Number(e.target.value))}
              aria-label="Thanh tua audio"
              className="mazii-range w-full cursor-pointer"
            />
          )}
        </div>

        {/* Right Timestamp */}
        <div className="flex shrink-0 items-center gap-2">
          <span className="font-mono text-xs font-medium text-slate-600 tabular-nums dark:text-slate-300">
            {formatDuration(currentTime)} / {formatDuration(duration)}
          </span>
          {lockSeek && (
            <span
              className="inline-flex items-center gap-1 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800 dark:bg-amber-900/50 dark:text-amber-300"
              title="Strict Mode: Khóa tua"
            >
              <Lock className="h-2.5 w-2.5" />
            </span>
          )}
        </div>
      </div>

      {/* Review / Intensive Drill Secondary Controls (Speed + A-B Loop) */}
      {!isLiveExam && (
        <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2 dark:border-slate-800">
          <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
            {label || 'Nghe luyện tập · Hỗ trợ tốc độ & lặp A-B'}
          </span>

          <div className="flex flex-wrap items-center gap-1">
            {[0.75, 1, 1.25, 1.5].map((spd) => (
              <button
                key={spd}
                type="button"
                onClick={() => setPlaybackRate(spd)}
                className={`rounded-md px-2 py-0.5 text-[11px] font-bold transition ${
                  playbackRate === spd
                    ? 'bg-[#1d6ae5] text-white'
                    : 'bg-[#f4f7fa] text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
                }`}
              >
                {spd}x
              </button>
            ))}

            <span className="mx-1 h-3.5 w-px bg-slate-200 dark:bg-slate-700" />

            <button
              type="button"
              onClick={() => setLoopA(currentTime)}
              className={`rounded-md px-2 py-0.5 text-[11px] font-semibold transition ${
                loopA !== null
                  ? 'bg-amber-500 text-white'
                  : 'bg-[#f4f7fa] text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
              }`}
              title="Đặt điểm lặp A"
            >
              A{loopA !== null ? ` (${formatDuration(loopA)})` : ''}
            </button>
            <button
              type="button"
              onClick={() => {
                if (loopA !== null && currentTime > loopA) {
                  setLoopB(currentTime);
                  if (audioRef.current) audioRef.current.currentTime = loopA;
                }
              }}
              disabled={loopA === null}
              className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-semibold transition disabled:opacity-40 ${
                loopB !== null
                  ? 'bg-emerald-600 text-white'
                  : 'bg-[#f4f7fa] text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
              }`}
              title="Đặt điểm lặp B"
            >
              <Repeat className="h-3 w-3" /> B
              {loopB !== null ? ` (${formatDuration(loopB)})` : ''}
            </button>
            {(loopA !== null || loopB !== null) && (
              <button
                type="button"
                onClick={() => {
                  setLoopA(null);
                  setLoopB(null);
                }}
                className="rounded-md bg-[#f4f7fa] p-1 text-slate-500 hover:text-rose-600 dark:bg-slate-800 dark:text-slate-300"
                title="Xóa lặp A-B"
              >
                <RotateCcw className="h-3 w-3" />
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
