"""Speaking prompts and faster-whisper Japanese pronunciation evaluation endpoints."""

from __future__ import annotations

import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile

from backend.database.db import get_db
from backend.models.schemas import (
    PromptType,
    SpeakingEvaluateResponse,
    SpeakingPromptsResponse,
)
from backend.services.dictionary import to_hiragana
from backend.services.exam_helpers import parse_json_list
from backend.services.media import format_media_url
from backend.services.speaking import evaluate_speaking_audio

router = APIRouter(prefix="/api/speaking", tags=["speaking"])


@router.get("/prompts", response_model=SpeakingPromptsResponse)
def get_speaking_prompts(
    prompt_type: PromptType = Query(default="shadowing"),
    limit: int = Query(default=20, ge=1, le=100),
    conn: sqlite3.Connection = Depends(get_db),
) -> SpeakingPromptsResponse:
    prompts = []

    if prompt_type == "mondai5_reflex":
        rows = conn.execute(
            """
            SELECT q.id, q.mondai_number, q.question_number, q.stem_ja,
                   q.options_json, q.correct_option, q.explanation_vi, q.audio_path
            FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE s.section_code = 'choukai'
              AND q.status = 'active'
              AND q.mondai_number IN (4, 5)
              AND q.correct_option IS NOT NULL
            ORDER BY (q.audio_path IS NOT NULL) DESC, q.mondai_number DESC, q.id ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        for r in rows:
            options = [str(x) for x in parse_json_list(r["options_json"])]
            c_idx = int(r["correct_option"]) - 1
            ref_ja = (
                options[c_idx]
                if 0 <= c_idx < len(options)
                else (options[0] if options else r["stem_ja"])
            )
            prompts.append(
                {
                    "id": f"reflex_{r['id']}",
                    "question_id": int(r["id"]),
                    "prompt_type": "mondai5_reflex",
                    "title": f"Choukai M{r['mondai_number']} Q{r['question_number']}",
                    "prompt_ja": r["stem_ja"] or "",
                    "reference_ja": ref_ja,
                    "reference_kana": to_hiragana(ref_ja),
                    "translation_vi": r["explanation_vi"] or "",
                    "audio_url": format_media_url(r["audio_path"], "audio"),
                }
            )
    else:
        rows = conn.execute(
            """
            SELECT id, word_ja, reading_kana, example_ja, example_vi, example_audio_path
            FROM vocab_cards
            WHERE example_ja IS NOT NULL AND example_ja != ''
            ORDER BY (example_audio_path IS NOT NULL) DESC, (jlpt_level = 'N3') DESC, id ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        for r in rows:
            ref_ja = r["example_ja"] or ""
            prompts.append(
                {
                    "id": f"shadow_{r['id']}",
                    "question_id": None,
                    "prompt_type": "shadowing",
                    "title": f"{r['word_ja']} ({r['reading_kana']})",
                    "prompt_ja": ref_ja,
                    "reference_ja": ref_ja,
                    "reference_kana": to_hiragana(ref_ja),
                    "translation_vi": r["example_vi"] or "",
                    "audio_url": format_media_url(r["example_audio_path"], "anki"),
                }
            )

    return SpeakingPromptsResponse(prompts=prompts)


@router.post("/evaluate", response_model=SpeakingEvaluateResponse)
async def evaluate_speaking(
    audio: UploadFile = File(...),
    reference_ja: str = Form(...),
    prompt_type: PromptType = Form(default="shadowing"),
    question_id: Optional[int] = Form(default=None),
    conn: sqlite3.Connection = Depends(get_db),
) -> SpeakingEvaluateResponse:
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Uploaded audio file is empty")

    result = evaluate_speaking_audio(
        conn,
        audio_bytes=audio_bytes,
        filename=audio.filename or "recording.webm",
        reference_ja=reference_ja,
        prompt_type=prompt_type,
        question_id=question_id,
    )
    return SpeakingEvaluateResponse(**result)
