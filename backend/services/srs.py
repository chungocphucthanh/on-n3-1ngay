"""SM-2 Spaced Repetition System for Mistake SRS and Vocab Flashcards."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any


def _utc_str(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def utc_now_str() -> str:
    return _utc_str(datetime.now(timezone.utc))


def utc_plus_days_str(days: int) -> str:
    return _utc_str(datetime.now(timezone.utc) + timedelta(days=days))


def enroll_or_bump_mistake(
    conn: sqlite3.Connection,
    question_id: int,
    *,
    is_wrong: bool = True,
) -> None:
    """Insert or reset a question in mistake_srs when answered wrong or flagged."""
    now = utc_now_str()
    existing = conn.execute(
        "SELECT id, mistake_count FROM mistake_srs WHERE question_id = ?",
        (question_id,),
    ).fetchone()

    if existing is None:
        conn.execute(
            """
            INSERT INTO mistake_srs (
                question_id, repetitions, consecutive_correct, interval_days,
                ease_factor, next_review_at, mistake_count, last_wrong_at, graduated
            )
            VALUES (?, 0, 0, 1, 2.5, ?, ?, ?, 0)
            """,
            (question_id, now, 1 if is_wrong else 0, now),
        )
        return

    if is_wrong:
        conn.execute(
            """
            UPDATE mistake_srs
            SET mistake_count = mistake_count + 1,
                consecutive_correct = 0,
                interval_days = 1,
                graduated = 0,
                last_wrong_at = ?,
                next_review_at = ?
            WHERE question_id = ?
            """,
            (now, now, question_id),
        )
    else:
        # Flagged while correct: surface immediately for review without inflating mistake_count
        conn.execute(
            """
            UPDATE mistake_srs
            SET graduated = 0,
                next_review_at = ?
            WHERE question_id = ?
            """,
            (now, question_id),
        )


def review_mistake(
    conn: sqlite3.Connection, question_id: int, is_correct: bool
) -> dict[str, Any]:
    """Apply SM-2 update on mistake_srs; graduate when consecutive_correct >= 3."""
    row = conn.execute(
        """
        SELECT id, repetitions, consecutive_correct, interval_days, ease_factor, graduated
        FROM mistake_srs
        WHERE question_id = ?
        """,
        (question_id,),
    ).fetchone()
    if row is None:
        raise LookupError(f"Mistake SRS entry not found for question_id={question_id}")

    reps = int(row["repetitions"]) + 1
    consec = int(row["consecutive_correct"])
    interval = int(row["interval_days"])
    ef = float(row["ease_factor"])
    now = utc_now_str()

    if is_correct:
        consec += 1
        if consec == 1:
            interval = 1
        elif consec == 2:
            interval = 6
        else:
            interval = max(1, round(interval * ef))
        graduated = 1 if consec >= 3 else 0
        next_review = utc_plus_days_str(interval)
        conn.execute(
            """
            UPDATE mistake_srs
            SET repetitions = ?,
                consecutive_correct = ?,
                interval_days = ?,
                ease_factor = ?,
                next_review_at = ?,
                graduated = ?
            WHERE question_id = ?
            """,
            (reps, consec, interval, ef, next_review, graduated, question_id),
        )
    else:
        consec = 0
        interval = 1
        ef = max(1.3, round(ef - 0.2, 4))
        graduated = 0
        next_review = utc_plus_days_str(1)
        conn.execute(
            """
            UPDATE mistake_srs
            SET repetitions = ?,
                consecutive_correct = 0,
                interval_days = 1,
                ease_factor = ?,
                next_review_at = ?,
                mistake_count = mistake_count + 1,
                last_wrong_at = ?,
                graduated = 0
            WHERE question_id = ?
            """,
            (reps, ef, next_review, now, question_id),
        )

    conn.commit()
    return {
        "question_id": question_id,
        "consecutive_correct": consec,
        "interval_days": interval,
        "ease_factor": ef,
        "next_review_at": next_review,
        "graduated": bool(graduated),
    }


def review_flashcard(
    conn: sqlite3.Connection, card_id: int, quality: int
) -> dict[str, Any]:
    """Apply SM-2 update (quality 0..5) on vocab_cards."""
    row = conn.execute(
        """
        SELECT id, srs_repetitions, srs_interval_days, srs_ease_factor
        FROM vocab_cards
        WHERE id = ?
        """,
        (card_id,),
    ).fetchone()
    if row is None:
        raise LookupError(f"Flashcard not found for card_id={card_id}")

    reps = int(row["srs_repetitions"] or 0)
    interval = int(row["srs_interval_days"] or 0)
    ef = float(row["srs_ease_factor"] or 2.5)

    q = max(0, min(5, int(quality)))
    ef = max(1.3, round(ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)), 4))

    if q < 3:
        reps = 0
        interval = 1
    else:
        if reps == 0:
            interval = 1
        elif reps == 1:
            interval = 6
        else:
            interval = max(1, round(interval * ef))
        reps += 1

    next_review = utc_plus_days_str(interval)
    conn.execute(
        """
        UPDATE vocab_cards
        SET srs_repetitions = ?,
            srs_interval_days = ?,
            srs_ease_factor = ?,
            srs_next_review_at = ?
        WHERE id = ?
        """,
        (reps, interval, ef, next_review, card_id),
    )
    conn.commit()

    return {
        "card_id": card_id,
        "srs_repetitions": reps,
        "srs_interval_days": interval,
        "srs_ease_factor": ef,
        "srs_next_review_at": next_review,
    }
