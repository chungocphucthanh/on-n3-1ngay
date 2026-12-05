"""Health check and Dashboard summary endpoints."""

from __future__ import annotations

import json
import sqlite3

from fastapi import APIRouter, Depends

from backend.config import resolve_ffmpeg
from backend.database.db import get_db
from backend.models.schemas import DashboardSummaryResponse, HealthResponse

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/health", response_model=HealthResponse)
def get_health(conn: sqlite3.Connection = Depends(get_db)) -> HealthResponse:
    db_ready = False
    try:
        conn.execute("SELECT 1").fetchone()
        db_ready = True
    except Exception:
        db_ready = False

    return HealthResponse(
        status="ok" if db_ready else "degraded",
        db_ready=db_ready,
        ffmpeg_available=resolve_ffmpeg() is not None,
    )


@router.get("/dashboard/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    conn: sqlite3.Connection = Depends(get_db),
) -> DashboardSummaryResponse:
    exam_counts = {
        r["exam_type"]: int(r["cnt"])
        for r in conn.execute(
            "SELECT exam_type, COUNT(*) AS cnt FROM exams GROUP BY exam_type"
        ).fetchall()
    }
    q_counts = {
        r["status"]: int(r["cnt"])
        for r in conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM questions GROUP BY status"
        ).fetchall()
    }

    vocab_cards = int(conn.execute("SELECT COUNT(*) FROM vocab_cards").fetchone()[0])
    kanji_entries = int(
        conn.execute("SELECT COUNT(*) FROM kanji_entries").fetchone()[0]
    )
    grammar_points = int(
        conn.execute("SELECT COUNT(*) FROM grammar_points").fetchone()[0]
    )
    listening_clips = int(
        conn.execute(
            "SELECT COUNT(*) FROM questions WHERE audio_path IS NOT NULL AND status = 'active'"
        ).fetchone()[0]
    )

    totals = {
        "exams": sum(exam_counts.values()),
        "full_mocks": exam_counts.get("full_mock", 0),
        "section_packs": exam_counts.get("section_pack", 0),
        "skill_drills": exam_counts.get("skill_drill", 0),
        "active_questions": q_counts.get("active", 0),
        "quarantine_questions": q_counts.get("quarantine", 0),
        "vocab_cards": vocab_cards,
        "kanji_entries": kanji_entries,
        "grammar_points": grammar_points,
        "listening_clips": listening_clips,
    }

    q_total_by_skill = {
        r["skill_domain"]: int(r["cnt"])
        for r in conn.execute(
            "SELECT skill_domain, COUNT(*) AS cnt FROM questions WHERE status = 'active' GROUP BY skill_domain"
        ).fetchall()
    }
    ans_by_skill = {
        r["skill_domain"]: (int(r["attempted"]), int(r["correct"] or 0))
        for r in conn.execute(
            """
            SELECT
                q.skill_domain AS skill_domain,
                COUNT(aa.id) AS attempted,
                SUM(CASE WHEN aa.is_correct = 1 THEN 1 ELSE 0 END) AS correct
            FROM attempt_answers aa
            JOIN questions q ON q.id = aa.question_id
            WHERE aa.is_correct IS NOT NULL
            GROUP BY q.skill_domain
            """
        ).fetchall()
    }
    speaking_total = int(
        conn.execute("SELECT COUNT(*) FROM speaking_sessions").fetchone()[0]
    )
    speaking_good = int(
        conn.execute(
            "SELECT COUNT(*) FROM speaking_sessions WHERE mora_accuracy_pct >= 70.0"
        ).fetchone()[0]
    )

    skill_stats = []
    for domain in ("kanji", "vocab", "grammar", "reading", "listening", "speaking"):
        if domain == "speaking" and q_total_by_skill.get("speaking", 0) == 0:
            total = speaking_total
            attempted = speaking_total
            correct = speaking_good
        else:
            total = q_total_by_skill.get(domain, 0)
            attempted, correct = ans_by_skill.get(domain, (0, 0))
        acc = round((correct / attempted) * 100.0, 1) if attempted > 0 else 0.0
        skill_stats.append(
            {
                "skill_domain": domain,
                "total": total,
                "attempted": attempted,
                "correct": correct,
                "accuracy_pct": acc,
            }
        )

    completed_mocks = conn.execute(
        """
        SELECT col1_score, col2_score, col3_score
        FROM attempts
        WHERE mode = 'full_mock'
          AND status = 'completed'
          AND col1_score IS NOT NULL
          AND col2_score IS NOT NULL
          AND col3_score IS NOT NULL
        ORDER BY id DESC
        LIMIT 5
        """
    ).fetchall()

    basis_attempts = len(completed_mocks)
    if basis_attempts > 0:
        col1 = round(sum(int(r["col1_score"]) for r in completed_mocks) / basis_attempts)
        col2 = round(sum(int(r["col2_score"]) for r in completed_mocks) / basis_attempts)
        col3 = round(sum(int(r["col3_score"]) for r in completed_mocks) / basis_attempts)
        total_score = col1 + col2 + col3
        predicted_pass = col1 >= 19 and col2 >= 19 and col3 >= 19 and total_score >= 95
    else:
        col1 = col2 = col3 = total_score = 0
        predicted_pass = False

    mistakes_due = int(
        conn.execute(
            "SELECT COUNT(*) FROM mistake_srs WHERE graduated = 0 AND next_review_at <= datetime('now')"
        ).fetchone()[0]
    )
    flashcards_due = int(
        conn.execute(
            """
            SELECT COUNT(*)
            FROM vocab_cards
            WHERE (is_user_saved = 1 OR srs_repetitions > 0)
              AND (srs_next_review_at IS NULL OR srs_next_review_at <= datetime('now'))
            """
        ).fetchone()[0]
    )

    recent_rows = conn.execute(
        """
        SELECT
            a.id AS attempt_id,
            e.title AS exam_title,
            a.mode,
            a.status,
            a.config_json,
            a.started_at,
            a.completed_at,
            a.col1_score,
            a.col2_score,
            a.col3_score,
            a.total_score,
            a.passed
        FROM attempts a
        LEFT JOIN exams e ON e.id = a.exam_id
        ORDER BY a.id DESC
        LIMIT 10
        """
    ).fetchall()

    recent_attempts = []
    for r in recent_rows:
        title = r["exam_title"]
        if not title:
            try:
                cfg = json.loads(r["config_json"] or "{}")
                title = cfg.get("title") or f"Skill Drill ({cfg.get('skill_domain', 'N3')})"
            except Exception:
                title = "Skill Drill"
        recent_attempts.append(
            {
                "attempt_id": int(r["attempt_id"]),
                "exam_title": title,
                "mode": r["mode"],
                "status": r["status"],
                "started_at": r["started_at"],
                "completed_at": r["completed_at"],
                "col1_score": r["col1_score"],
                "col2_score": r["col2_score"],
                "col3_score": r["col3_score"],
                "total_score": r["total_score"],
                "passed": bool(r["passed"]) if r["passed"] is not None else None,
            }
        )

    return DashboardSummaryResponse(
        totals=totals,
        skill_stats=skill_stats,
        predicted_jlpt={
            "col1_language": col1,
            "col2_reading": col2,
            "col3_listening": col3,
            "total": total_score,
            "predicted_pass": predicted_pass,
            "basis_attempts": basis_attempts,
        },
        srs_due_today={
            "mistakes_due": mistakes_due,
            "flashcards_due": flashcards_due,
        },
        recent_attempts=recent_attempts,
    )
