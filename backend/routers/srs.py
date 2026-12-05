"""Flashcards and Mistake SRS review endpoints."""

from __future__ import annotations

import sqlite3
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.database.db import get_db
from backend.models.schemas import (
    FlashcardListResponse,
    FlashcardSummaryResponse,
    MistakesDueResponse,
    ReviewFlashcardRequest,
    ReviewFlashcardResponse,
    ReviewMistakeRequest,
    ReviewMistakeResponse,
    SaveFlashcardRequest,
    SaveFlashcardResponse,
)
from backend.services.dictionary import build_fts_query, strip_vi_accents
from backend.services.exam_helpers import serialize_graded_question
from backend.services.media import format_media_url
from backend.services.srs import review_flashcard, review_mistake

router = APIRouter(prefix="/api", tags=["srs"])


def _format_flashcard(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "word_ja": row["word_ja"] or "",
        "reading_kana": row["reading_kana"] or "",
        "romaji": row["romaji"] or "",
        "han_viet": row["han_viet"] or "",
        "meaning_vi": row["meaning_vi"] or "",
        "meaning_en": row["meaning_en"] or "",
        "example_ja": row["example_ja"] or "",
        "example_vi": row["example_vi"] or "",
        "category_tags": row["category_tags"] or "",
        "audio_url": format_media_url(row["audio_path"], "anki"),
        "example_audio_url": format_media_url(row["example_audio_path"], "anki"),
        "jlpt_level": row["jlpt_level"] or "N3",
        "srs_repetitions": int(row["srs_repetitions"] or 0),
        "srs_interval_days": int(row["srs_interval_days"] or 0),
        "srs_ease_factor": float(row["srs_ease_factor"] or 2.5),
        "srs_next_review_at": row["srs_next_review_at"],
        "is_user_saved": bool(row["is_user_saved"]),
    }


@router.get("/flashcards/summary", response_model=FlashcardSummaryResponse)
def get_flashcards_summary(
    saved_only: bool = Query(default=False),
    conn: sqlite3.Connection = Depends(get_db),
) -> FlashcardSummaryResponse:
    where_sql = "is_user_saved = 1" if saved_only else "1=1"
    row = conn.execute(
        f"""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN is_user_saved = 1 THEN 1 ELSE 0 END) AS saved_count,
            SUM(CASE WHEN srs_next_review_at IS NULL OR srs_next_review_at <= datetime('now') THEN 1 ELSE 0 END) AS due_count,
            SUM(CASE WHEN COALESCE(srs_repetitions, 0) = 0 THEN 1 ELSE 0 END) AS unlearned,
            SUM(CASE WHEN COALESCE(srs_repetitions, 0) = 1 THEN 1 ELSE 0 END) AS fuzzy,
            SUM(CASE WHEN COALESCE(srs_repetitions, 0) = 2 THEN 1 ELSE 0 END) AS familiar,
            SUM(CASE WHEN COALESCE(srs_repetitions, 0) >= 3 THEN 1 ELSE 0 END) AS mastered
        FROM vocab_cards
        WHERE {where_sql}
        """
    ).fetchone()

    canonical_cats = ["Hán Việt", "Thuần Nhật", "Katakana", "Phó từ", "Từ láy"]
    categories = []
    for cname in canonical_cats:
        cnt = int(
            conn.execute(
                f"SELECT COUNT(*) FROM vocab_cards WHERE {where_sql} AND category_tags LIKE '%' || ? || '%'",
                (cname,),
            ).fetchone()[0]
        )
        categories.append({"name": cname, "count": cnt})

    return FlashcardSummaryResponse(
        total=int(row["total"] or 0),
        saved_count=int(row["saved_count"] or 0),
        due_count=int(row["due_count"] or 0),
        buckets={
            "unlearned": int(row["unlearned"] or 0),
            "fuzzy": int(row["fuzzy"] or 0),
            "familiar": int(row["familiar"] or 0),
            "mastered": int(row["mastered"] or 0),
        },
        categories=categories,
    )


@router.get("/flashcards", response_model=FlashcardListResponse)
def list_flashcards(
    tag: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    saved_only: Optional[bool] = Query(default=None),
    due_only: Optional[bool] = Query(default=None),
    mastery: Optional[Literal["unlearned", "fuzzy", "familiar", "mastered"]] = Query(default=None),
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=40, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> FlashcardListResponse:
    where_clauses: list[str] = ["1=1"]
    params: list[Any] = []

    if tag:
        where_clauses.append("v.category_tags LIKE '%' || ? || '%'")
        params.append(tag.strip())
    if category:
        where_clauses.append("v.category_tags LIKE '%' || ? || '%'")
        params.append(category.strip())
    if saved_only:
        where_clauses.append("v.is_user_saved = 1")
    if due_only:
        where_clauses.append(
            "(v.srs_next_review_at IS NULL OR v.srs_next_review_at <= datetime('now'))"
        )
    if mastery == "unlearned":
        where_clauses.append("COALESCE(v.srs_repetitions, 0) = 0")
    elif mastery == "fuzzy":
        where_clauses.append("COALESCE(v.srs_repetitions, 0) = 1")
    elif mastery == "familiar":
        where_clauses.append("COALESCE(v.srs_repetitions, 0) = 2")
    elif mastery == "mastered":
        where_clauses.append("COALESCE(v.srs_repetitions, 0) >= 3")

    if q and q.strip():
        q_clean = q.strip()
        q_ascii = strip_vi_accents(q_clean).lower()
        fts_q = build_fts_query(q_clean, use_prefix=True)
        if fts_q:
            where_clauses.append(
                "(v.id IN (SELECT vocab_id FROM dict_vocab_fts WHERE dict_vocab_fts MATCH ?) OR v.word_ja LIKE '%' || ? || '%' OR LOWER(v.han_viet_ascii) LIKE '%' || ? || '%')"
            )
            params.extend([fts_q, q_clean, q_ascii])
        else:
            where_clauses.append(
                "(v.word_ja LIKE '%' || ? || '%' OR v.reading_kana LIKE '%' || ? || '%' OR LOWER(v.han_viet_ascii) LIKE '%' || ? || '%')"
            )
            params.extend([q_clean, q_clean, q_ascii])

    where_sql = " AND ".join(where_clauses)
    total = int(
        conn.execute(
            f"SELECT COUNT(*) FROM vocab_cards v WHERE {where_sql}",
            params,
        ).fetchone()[0]
    )

    rows = conn.execute(
        f"""
        SELECT v.*
        FROM vocab_cards v
        WHERE {where_sql}
        ORDER BY v.is_user_saved DESC, (v.audio_path IS NOT NULL) DESC, v.id ASC
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()

    return FlashcardListResponse(
        total=total,
        cards=[_format_flashcard(r) for r in rows],
    )


@router.post("/flashcards/save", response_model=SaveFlashcardResponse)
def save_flashcard(
    req: SaveFlashcardRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> SaveFlashcardResponse:
    row: Optional[sqlite3.Row] = None

    if req.vocab_id is not None:
        conn.execute(
            "UPDATE vocab_cards SET is_user_saved = 1 WHERE id = ?",
            (req.vocab_id,),
        )
        row = conn.execute(
            "SELECT * FROM vocab_cards WHERE id = ?", (req.vocab_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(
                status_code=404, detail=f"Vocab card {req.vocab_id} not found"
            )
    else:
        existing = conn.execute(
            "SELECT * FROM vocab_cards WHERE word_ja = ? AND reading_kana = ?",
            (req.word_ja, req.reading_kana),
        ).fetchone()
        if existing is not None:
            conn.execute(
                "UPDATE vocab_cards SET is_user_saved = 1 WHERE id = ?",
                (existing["id"],),
            )
            row = conn.execute(
                "SELECT * FROM vocab_cards WHERE id = ?", (existing["id"],)
            ).fetchone()
        else:
            han_ascii = strip_vi_accents(req.han_viet)
            cur = conn.execute(
                """
                INSERT INTO vocab_cards (
                    word_ja, reading_kana, han_viet, han_viet_ascii,
                    meaning_vi, is_user_saved
                )
                VALUES (?, ?, ?, ?, ?, 1)
                """,
                (
                    req.word_ja,
                    req.reading_kana,
                    req.han_viet,
                    han_ascii,
                    req.meaning_vi,
                ),
            )
            new_id = int(cur.lastrowid)
            conn.execute(
                """
                INSERT INTO dict_vocab_fts (
                    vocab_id, word_ja, reading_kana, romaji,
                    han_viet, han_viet_ascii, meaning_vi, meaning_en
                )
                VALUES (?, ?, ?, '', ?, ?, ?, '')
                """,
                (
                    new_id,
                    req.word_ja,
                    req.reading_kana,
                    req.han_viet,
                    han_ascii,
                    req.meaning_vi,
                ),
            )
            row = conn.execute(
                "SELECT * FROM vocab_cards WHERE id = ?", (new_id,)
            ).fetchone()

    conn.commit()
    return SaveFlashcardResponse(card=_format_flashcard(row))


@router.post("/flashcards/{card_id}/review", response_model=ReviewFlashcardResponse)
def post_flashcard_review(
    card_id: int,
    req: ReviewFlashcardRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> ReviewFlashcardResponse:
    try:
        res = review_flashcard(conn, card_id, req.quality)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ReviewFlashcardResponse(**res)


@router.get("/mistakes/due", response_model=MistakesDueResponse)
def get_mistakes_due(
    limit: int = Query(default=50, ge=1, le=200),
    include_graduated: bool = Query(default=False),
    conn: sqlite3.Connection = Depends(get_db),
) -> MistakesDueResponse:
    where_sql = (
        "1=1"
        if include_graduated
        else "m.graduated = 0 AND m.next_review_at <= datetime('now')"
    )

    total_due = int(
        conn.execute(
            f"SELECT COUNT(*) FROM mistake_srs m WHERE {where_sql}"
        ).fetchone()[0]
    )

    rows = conn.execute(
        f"""
        SELECT
            m.id AS srs_id,
            m.question_id,
            m.mistake_count,
            m.consecutive_correct,
            m.interval_days,
            m.next_review_at,
            m.graduated,
            q.*,
            s.section_code
        FROM mistake_srs m
        JOIN questions q ON q.id = m.question_id
        JOIN sections s ON s.id = q.section_id
        WHERE {where_sql}
        ORDER BY m.next_review_at ASC, m.mistake_count DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()

    items = []
    for r in rows:
        items.append(
            {
                "srs_id": int(r["srs_id"]),
                "question_id": int(r["question_id"]),
                "mistake_count": int(r["mistake_count"]),
                "consecutive_correct": int(r["consecutive_correct"]),
                "interval_days": int(r["interval_days"]),
                "next_review_at": r["next_review_at"],
                "graduated": bool(r["graduated"]),
                "question": serialize_graded_question(r),
            }
        )

    return MistakesDueResponse(total_due=total_due, items=items)


@router.post("/mistakes/{question_id}/review", response_model=ReviewMistakeResponse)
def post_mistake_review(
    question_id: int,
    req: ReviewMistakeRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> ReviewMistakeResponse:
    try:
        res = review_mistake(conn, question_id, req.is_correct)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return ReviewMistakeResponse(**res)
