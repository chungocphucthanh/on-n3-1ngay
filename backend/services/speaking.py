"""Japanese Speaking & Shadowing evaluation using faster-whisper + ffmpeg + mora diff."""

from __future__ import annotations

import difflib
import gc
import json
import os
import re
import sqlite3
import subprocess
import threading
import uuid
from pathlib import Path
from typing import Any, Optional, Tuple

import numpy as np
from fastapi import HTTPException

from backend.config import TMP_AUDIO_DIR, resolve_ffmpeg
from backend.services.dictionary import katakana_to_hiragana, to_hiragana

_SMALL_ATTACHED_KANA = set("ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ")
_KANA_KEEP_RE = re.compile(r"[^\u3041-\u3096ー]")

_whisper_lock = threading.Lock()
_whisper_model: Optional[Any] = None
_engine_device: str = "uninitialized"


def get_whisper_model() -> Tuple[Any, str]:
    """Lazy singleton loader for faster-whisper with mandatory CUDA warmup and CPU fallback."""
    global _whisper_model, _engine_device
    if _whisper_model is not None:
        return _whisper_model, _engine_device

    with _whisper_lock:
        if _whisper_model is not None:
            return _whisper_model, _engine_device

        from faster_whisper import WhisperModel

        model_size = os.environ.get("WHISPER_MODEL_SIZE", "small")
        model = None
        try:
            model = WhisperModel(model_size, device="cuda", compute_type="float16")
            warmup_audio = np.zeros(8000, dtype=np.float32)
            segments, _ = model.transcribe(warmup_audio, language="ja", beam_size=1)
            list(segments)
            _whisper_model = model
            _engine_device = "cuda:float16"
        except Exception:
            if model is not None:
                del model
            gc.collect()
            cpu_model = WhisperModel(
                model_size, device="cpu", compute_type="int8", cpu_threads=8
            )
            _whisper_model = cpu_model
            _engine_device = "cpu:int8"

        return _whisper_model, _engine_device


def split_japanese_moras(text: str) -> Tuple[str, list[str]]:
    """Convert Japanese text to hiragana and split into moras (keeping small ゃゅょ attached)."""
    hira = katakana_to_hiragana(to_hiragana(text))
    clean_kana = _KANA_KEEP_RE.sub("", hira)
    moras: list[str] = []
    for ch in clean_kana:
        if ch in _SMALL_ATTACHED_KANA and moras:
            moras[-1] = moras[-1] + ch
        else:
            moras.append(ch)
    return clean_kana, moras


def align_moras(
    ref_moras: list[str], hyp_moras: list[str]
) -> Tuple[list[dict[str, Any]], float]:
    """Align reference and hypothesis moras with SequenceMatcher and compute accuracy."""
    matcher = difflib.SequenceMatcher(None, ref_moras, hyp_moras)
    diff: list[dict[str, Any]] = []
    correct_count = 0

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for m in ref_moras[i1:i2]:
                correct_count += 1
                diff.append(
                    {"mora": m, "status": "correct", "expected": m, "actual": m}
                )
        elif tag == "delete":
            for m in ref_moras[i1:i2]:
                diff.append(
                    {"mora": m, "status": "missing", "expected": m, "actual": None}
                )
        elif tag == "insert":
            for m in hyp_moras[j1:j2]:
                diff.append(
                    {"mora": m, "status": "extra", "expected": None, "actual": m}
                )
        elif tag == "replace":
            ref_slice = ref_moras[i1:i2]
            hyp_slice = hyp_moras[j1:j2]
            common = min(len(ref_slice), len(hyp_slice))
            for k in range(common):
                diff.append(
                    {
                        "mora": ref_slice[k],
                        "status": "sub",
                        "expected": ref_slice[k],
                        "actual": hyp_slice[k],
                    }
                )
            for k in range(common, len(ref_slice)):
                diff.append(
                    {
                        "mora": ref_slice[k],
                        "status": "missing",
                        "expected": ref_slice[k],
                        "actual": None,
                    }
                )
            for k in range(common, len(hyp_slice)):
                diff.append(
                    {
                        "mora": hyp_slice[k],
                        "status": "extra",
                        "expected": None,
                        "actual": hyp_slice[k],
                    }
                )

    accuracy = (
        round((correct_count / len(ref_moras)) * 100.0, 1) if ref_moras else 0.0
    )
    return diff, accuracy


def decode_audio_with_ffmpeg(audio_bytes: bytes, filename: str) -> Tuple[np.ndarray, float]:
    """Decode uploaded audio via ffmpeg into a 16kHz mono float32 numpy array."""
    ffmpeg_bin = resolve_ffmpeg()
    if not ffmpeg_bin:
        raise HTTPException(
            status_code=503,
            detail="ffmpeg binary is not available on PATH or configured fallback.",
        )

    TMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    ext = Path(filename or "recording.webm").suffix.lower() or ".webm"
    if len(ext) > 10 or not ext.startswith("."):
        ext = ".webm"

    token = uuid.uuid4().hex
    raw_in_path = TMP_AUDIO_DIR / f"in_{token}{ext}"
    wav_out_path = TMP_AUDIO_DIR / f"out_{token}.wav"

    try:
        raw_in_path.write_bytes(audio_bytes)
        cmd = [
            ffmpeg_bin,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(raw_in_path),
            "-ar",
            "16000",
            "-ac",
            "1",
            str(wav_out_path),
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "f32le",
            "pipe:1",
        ]
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode != 0:
            err_msg = proc.stderr.decode("utf-8", errors="replace").strip()
            raise HTTPException(
                status_code=400,
                detail=f"Failed to decode audio with ffmpeg: {err_msg or 'unknown error'}",
            )

        arr = np.frombuffer(proc.stdout, dtype=np.float32).copy()
        duration_sec = round(len(arr) / 16000.0, 2) if len(arr) > 0 else 0.0
        return arr, duration_sec
    finally:
        for tmp_p in (raw_in_path, wav_out_path):
            try:
                if tmp_p.exists():
                    tmp_p.unlink()
            except OSError:
                pass


def evaluate_speaking_audio(
    conn: sqlite3.Connection,
    *,
    audio_bytes: bytes,
    filename: str,
    reference_ja: str,
    prompt_type: str,
    question_id: Optional[int] = None,
) -> dict[str, Any]:
    """Transcribe Japanese speech, compute mora-level diff, and save session."""
    audio_arr, duration_sec = decode_audio_with_ffmpeg(audio_bytes, filename)
    if len(audio_arr) == 0:
        transcript_ja = ""
        engine_device = _engine_device if _whisper_model is not None else "none"
    else:
        model, engine_device = get_whisper_model()
        segments, _ = model.transcribe(audio_arr, language="ja", beam_size=1)
        transcript_ja = "".join(seg.text for seg in segments).strip()

    reference_kana, ref_moras = split_japanese_moras(reference_ja)
    transcript_kana, hyp_moras = split_japanese_moras(transcript_ja)
    mora_diff, mora_accuracy_pct = align_moras(ref_moras, hyp_moras)
    speech_rate = (
        round(len(hyp_moras) / duration_sec, 2) if duration_sec > 0 else 0.0
    )

    cur = conn.execute(
        """
        INSERT INTO speaking_sessions (
            question_id, prompt_type, reference_ja, reference_kana,
            transcript_ja, transcript_kana, mora_accuracy_pct,
            speech_rate_mora_sec, diff_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            question_id,
            prompt_type,
            reference_ja,
            reference_kana,
            transcript_ja,
            transcript_kana,
            mora_accuracy_pct,
            speech_rate,
            json.dumps(mora_diff, ensure_ascii=False),
        ),
    )
    conn.commit()
    session_id = int(cur.lastrowid)

    return {
        "session_id": session_id,
        "prompt_type": prompt_type,
        "reference_ja": reference_ja,
        "reference_kana": reference_kana,
        "transcript_ja": transcript_ja,
        "transcript_kana": transcript_kana,
        "mora_accuracy_pct": mora_accuracy_pct,
        "speech_rate_mora_sec": speech_rate,
        "duration_sec": duration_sec,
        "engine_device": engine_device,
        "mora_diff": mora_diff,
    }
