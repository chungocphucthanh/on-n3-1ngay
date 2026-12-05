import React, { useEffect, useRef, useState } from 'react';
import {
  Activity,
  Loader2,
  Mic,
  RefreshCw,
  Square,
  Volume2,
} from 'lucide-react';
import { api } from '../lib/api';
import { playQuickAudio } from '../lib/format';
import type {
  SpeakingEvaluateResponse,
  SpeakingPrompt,
  SpeakingPromptType,
} from '../types/api';
import { RichJapaneseText } from './RichJapaneseText';

export const SpeakingLab: React.FC = () => {
  const [promptType, setPromptType] = useState<SpeakingPromptType>('shadowing');
  const [prompts, setPrompts] = useState<SpeakingPrompt[]>([]);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [loadingPrompts, setLoadingPrompts] = useState(true);

  const [isRecording, setIsRecording] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [evalResult, setEvalResult] = useState<SpeakingEvaluateResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const rafRef = useRef<number | null>(null);

  const loadPrompts = (type: SpeakingPromptType) => {
    setLoadingPrompts(true);
    setErrorMsg(null);
    setEvalResult(null);
    api
      .getSpeakingPrompts(type, 20)
      .then((res) => {
        setPrompts(res.prompts);
        setSelectedIdx(0);
      })
      .catch((err: unknown) => {
        setErrorMsg(err instanceof Error ? err.message : 'Không tải được bài luyện nói');
      })
      .finally(() => setLoadingPrompts(false));
  };

  useEffect(() => {
    loadPrompts(promptType);
    return () => {
      stopAudioCleanup();
    };
  }, [promptType]);

  const stopAudioCleanup = () => {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (audioCtxRef.current) {
      void audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
  };

  const drawIdleWave = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = '#94a3b8';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, canvas.height / 2);
    ctx.lineTo(canvas.width, canvas.height / 2);
    ctx.stroke();
  };

  useEffect(() => {
    if (!isRecording) drawIdleWave();
  }, [isRecording, selectedIdx]);

  const currentPrompt = prompts[selectedIdx] ?? null;

  const startRecording = async () => {
    if (!currentPrompt) return;
    setErrorMsg(null);
    setEvalResult(null);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      // Setup WebAudio waveform visualizer
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      const audioCtx = new AudioCtx();
      audioCtxRef.current = audioCtx;
      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 1024;
      source.connect(analyser);

      const bufferLen = analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLen);

      const renderWave = () => {
        const canvas = canvasRef.current;
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;
        analyser.getByteTimeDomainData(dataArray);

        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.lineWidth = 2.5;
        ctx.strokeStyle = '#0284c7';
        ctx.beginPath();

        const sliceWidth = canvas.width / bufferLen;
        let x = 0;
        for (let i = 0; i < bufferLen; i++) {
          const v = dataArray[i] / 128.0;
          const y = (v * canvas.height) / 2;
          if (i === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
          x += sliceWidth;
        }
        ctx.lineTo(canvas.width, canvas.height / 2);
        ctx.stroke();

        rafRef.current = requestAnimationFrame(renderWave);
      };
      renderWave();

      // Setup MediaRecorder
      const mimeType = MediaRecorder.isTypeSupported('audio/webm')
        ? 'audio/webm'
        : 'audio/mp4';
      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = recorder;
      chunksRef.current = [];

      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunksRef.current.push(ev.data);
      };

      recorder.onstop = async () => {
        stopAudioCleanup();
        const blob = new Blob(chunksRef.current, { type: mimeType });
        setEvaluating(true);
        try {
          const ext = mimeType.includes('mp4') ? 'm4a' : 'webm';
          const res = await api.evaluateSpeaking({
            audio: blob,
            filename: `speaking.${ext}`,
            reference_ja: currentPrompt.reference_ja,
            prompt_type: promptType,
            question_id: currentPrompt.question_id,
          });
          setEvalResult(res);
        } catch (err: unknown) {
          setErrorMsg(err instanceof Error ? err.message : 'Lỗi chấm điểm phát âm');
        } finally {
          setEvaluating(false);
        }
      };

      recorder.start();
      setIsRecording(true);
    } catch (err: unknown) {
      stopAudioCleanup();
      setErrorMsg(
        err instanceof Error
          ? `Không thể truy cập Microphone: ${err.message}`
          : 'Không thể truy cập Microphone',
      );
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    setIsRecording(false);
  };

  return (
    <div className="space-y-5">
      {/* Mode switcher */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setPromptType('shadowing')}
            className={`rounded-xl px-4 py-2 text-xs font-bold transition ${
              promptType === 'shadowing'
                ? 'bg-[#1d6ae5] text-white shadow-xs'
                : 'bg-[#f4f7fa] text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
            }`}
          >
            Shadowing (Nhại theo chuẩn Mora)
          </button>
          <button
            type="button"
            onClick={() => setPromptType('mondai5_reflex')}
            className={`rounded-xl px-4 py-2 text-xs font-bold transition ${
              promptType === 'mondai5_reflex'
                ? 'bg-[#1d6ae5] text-white shadow-xs'
                : 'bg-[#f4f7fa] text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300'
            }`}
          >
            Phản xạ nhanh Mondai 5
          </button>
        </div>

        <button
          type="button"
          onClick={() => loadPrompts(promptType)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Tải lại đề
        </button>
      </div>

      {errorMsg && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-semibold text-rose-700 dark:border-rose-900 dark:bg-rose-950/30 dark:text-rose-300">
          {errorMsg}
        </div>
      )}

      {loadingPrompts ? (
        <div className="flex items-center justify-center py-12 text-sky-600">
          <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Đang tải mẫu luyện nói...
        </div>
      ) : prompts.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900">
          Chưa có dữ liệu bài luyện nói cho chế độ này.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Prompt List */}
          <div className="space-y-2 rounded-2xl border border-slate-200 bg-white p-3 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-4">
            <p className="px-2 py-1 text-xs font-bold uppercase tracking-wider text-slate-400">
              Danh sách câu ({prompts.length})
            </p>
            <div className="max-h-[420px] space-y-1.5 overflow-y-auto pr-1">
              {prompts.map((p, idx) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => {
                    setSelectedIdx(idx);
                    setEvalResult(null);
                  }}
                  className={`w-full rounded-xl border p-3 text-left transition ${
                    idx === selectedIdx
                      ? 'border-sky-500 bg-sky-50 dark:border-sky-500 dark:bg-sky-950/40'
                      : 'border-slate-200 hover:border-sky-300 dark:border-slate-800 dark:hover:border-slate-700'
                  }`}
                >
                  <p className="text-[11px] font-bold text-sky-600 dark:text-sky-400">
                    #{idx + 1} · {p.title}
                  </p>
                  <RichJapaneseText
                    text={p.prompt_ja || p.reference_ja}
                    className="mt-0.5 line-clamp-2 text-xs font-medium text-slate-800 dark:text-slate-200"
                  />
                </button>
              ))}
            </div>
          </div>

          {/* Active Recorder & Mora Diff */}
          {currentPrompt && (
            <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-8">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4 dark:border-slate-800">
                <div>
                  <span className="rounded-full bg-sky-100 px-2.5 py-0.5 text-[11px] font-bold text-sky-700 dark:bg-sky-900/50 dark:text-sky-300">
                    {currentPrompt.title}
                  </span>
                  {currentPrompt.prompt_ja &&
                    currentPrompt.prompt_ja !== currentPrompt.reference_ja && (
                      <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
                        Đề bài:{' '}
                        <RichJapaneseText inline enableWordClick text={currentPrompt.prompt_ja} />
                      </p>
                    )}
                  <RichJapaneseText
                    enableWordClick
                    text={currentPrompt.reference_ja}
                    className="mt-2 text-xl font-bold leading-relaxed text-slate-900 dark:text-white"
                  />
                  <RichJapaneseText
                    enableWordClick
                    text={currentPrompt.reference_kana}
                    className="mt-1 text-xs text-[#1E64D8] dark:text-sky-400"
                  />
                  {currentPrompt.translation_vi && (
                    <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">
                      Nghĩa: {currentPrompt.translation_vi}
                    </p>
                  )}
                </div>

                {currentPrompt.audio_url && (
                  <button
                    type="button"
                    onClick={() => playQuickAudio(currentPrompt.audio_url)}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-sky-100 px-3.5 py-2 text-xs font-bold text-sky-700 hover:bg-sky-200 dark:bg-sky-900/50 dark:text-sky-300"
                  >
                    <Volume2 className="h-4 w-4" /> Nghe mẫu
                  </button>
                )}
              </div>

              {/* Waveform Canvas + Record Button */}
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-700 dark:bg-slate-950/60">
                <canvas
                  ref={canvasRef}
                  width={600}
                  height={84}
                  className="h-20 w-full rounded-lg bg-white dark:bg-slate-900"
                />

                <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                    <Activity className="h-4 w-4 text-sky-500" />
                    {isRecording
                      ? 'Đang thu âm... Hãy nói rõ từng Mora!'
                      : evaluating
                        ? 'Đang phân tích âm tiết Mora...'
                        : 'Nhấn Bắt đầu ghi âm và đọc câu mẫu'}
                  </div>

                  {!isRecording ? (
                    <button
                      type="button"
                      disabled={evaluating}
                      onClick={() => void startRecording()}
                      className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-5 py-2.5 text-xs font-extrabold text-white shadow-sm hover:bg-rose-700 disabled:opacity-50"
                    >
                      {evaluating ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <Mic className="h-4 w-4" />
                      )}
                      {evaluating ? 'Đang chấm điểm...' : 'Ghi âm ngay'}
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={stopRecording}
                      className="inline-flex animate-pulse items-center gap-2 rounded-xl bg-slate-900 px-5 py-2.5 text-xs font-extrabold text-white shadow-sm dark:bg-amber-500 dark:text-slate-900"
                    >
                      <Square className="h-4 w-4 fill-current" /> Dừng &amp; Chấm điểm
                    </button>
                  )}
                </div>
              </div>

              {/* Mora Evaluation Result */}
              {evalResult && (
                <div className="space-y-4 rounded-xl border border-sky-200 bg-sky-50/40 p-4 dark:border-sky-900 dark:bg-sky-950/20">
                  <div className="grid grid-cols-3 gap-3 text-center">
                    <div className="rounded-xl bg-white p-3 shadow-sm dark:bg-slate-800">
                      <p className="text-[11px] font-semibold text-slate-500">
                        Độ chính xác Mora
                      </p>
                      <p className="mt-1 text-2xl font-black text-sky-600 dark:text-sky-400">
                        {evalResult.mora_accuracy_pct.toFixed(1)}%
                      </p>
                    </div>
                    <div className="rounded-xl bg-white p-3 shadow-sm dark:bg-slate-800">
                      <p className="text-[11px] font-semibold text-slate-500">Tốc độ nói</p>
                      <p className="mt-1 text-2xl font-black text-slate-900 dark:text-white">
                        {evalResult.speech_rate_mora_sec.toFixed(1)}
                        <span className="text-xs font-medium text-slate-400"> mora/s</span>
                      </p>
                    </div>
                    <div className="rounded-xl bg-white p-3 shadow-sm dark:bg-slate-800">
                      <p className="text-[11px] font-semibold text-slate-500">Thời lượng</p>
                      <p className="mt-1 text-2xl font-black text-slate-900 dark:text-white">
                        {evalResult.duration_sec.toFixed(1)}s
                      </p>
                    </div>
                  </div>

                  <div className="rounded-xl bg-white p-3 text-xs dark:bg-slate-800">
                    <p className="text-slate-500 dark:text-slate-400">
                      <span className="font-bold">Máy nhận diện được: </span>
                      <RichJapaneseText
                        inline
                        enableWordClick
                        text={evalResult.transcript_ja || '(Không nhận diện được)'}
                        className="text-sm font-bold text-slate-900 dark:text-white"
                      />
                    </p>
                    {evalResult.transcript_kana && (
                      <p className="mt-1 text-slate-500">
                        Kana: <RichJapaneseText inline text={evalResult.transcript_kana} />
                      </p>
                    )}
                  </div>

                  {/* Color-coded Mora Diff */}
                  <div>
                    <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                      <span className="font-bold uppercase tracking-wider text-slate-500">
                        So sánh từng âm tiết Mora
                      </span>
                      <div className="flex items-center gap-3">
                        <span className="flex items-center gap-1">
                          <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" /> Chuẩn
                        </span>
                        <span className="flex items-center gap-1">
                          <span className="h-2.5 w-2.5 rounded-full bg-rose-500" /> Thiếu / Sai
                        </span>
                        <span className="flex items-center gap-1">
                          <span className="h-2.5 w-2.5 rounded-full bg-amber-500" /> Dư
                        </span>
                      </div>
                    </div>

                    <div className="flex flex-wrap gap-1.5">
                      {evalResult.mora_diff.map((m, idx) => {
                        let cls =
                          'border-emerald-300 bg-emerald-100 text-emerald-900 dark:border-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-200';
                        if (m.status === 'missing' || m.status === 'sub') {
                          cls =
                            'border-rose-300 bg-rose-100 text-rose-900 dark:border-rose-700 dark:bg-rose-900/50 dark:text-rose-200';
                        } else if (m.status === 'extra') {
                          cls =
                            'border-amber-300 bg-amber-100 text-amber-900 dark:border-amber-700 dark:bg-amber-900/50 dark:text-amber-200';
                        }
                        return (
                          <span
                            key={`${m.mora}-${idx}`}
                            title={
                              m.status === 'sub'
                                ? `Mong đợi: ${m.expected ?? ''} | Đọc: ${m.actual ?? ''}`
                                : m.status
                            }
                            className={`rounded-lg border px-2.5 py-1 font-jp text-sm font-bold ${cls}`}
                          >
                            {m.mora}
                            {m.status === 'sub' && m.actual && (
                              <span className="ml-1 text-[10px] opacity-75">
                                ({m.actual})
                              </span>
                            )}
                          </span>
                        );
                      })}
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
