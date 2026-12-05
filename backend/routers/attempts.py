"""Attempt inspection, autosave progress, and section submission endpoints."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.database.db import get_db
from backend.models.schemas import (
    AttemptDetailResponse,
    SaveProgressRequest,
    SaveProgressResponse,
    SectionCode,
    SubmitSectionRequest,
    SubmitSectionResponse,
)
from backend.services.exam_helpers import (
    fetch_passages_for_section,
    fetch_questions_for_section,
    fetch_saved_answers,
    fetch_sections_for_exam,
    parse_json_list,
    serialize_exam_passage,
    serialize_exam_question,
    serialize_graded_passage,
    serialize_graded_question,
)
from backend.services.scoring import compute_final_jlpt_n3, grade_section
from backend.services.srs import enroll_or_bump_mistake

router = APIRouter(prefix="/api/attempts", tags=["attempts"])


def _load_drill_context(
    conn: sqlite3.Connection, attempt_row: sqlite3.Row
) -> tuple[dict[str, Any], list[dict[str, Any]], list[sqlite3.Row], list[sqlite3.Row], str, int]:
    cfg = json.loads(attempt_row["config_json"] or "{}")
    q_ids = [int(x) for x in cfg.get("question_ids", [])]
    sec_code = cfg.get("section_code") or attempt_row["current_section_code"] or "moji_goi"
    time_limit_sec = int(cfg.get("time_limit_sec") or max(len(q_ids) * 45, 60))
    exam_meta = {
        "id": None,
        "title": cfg.get("title") or f"Skill Drill: {cfg.get('skill_domain', 'N3')}",
        "exam_type": "skill_drill",
    }
    sections = [
        {
            "id": 0,
            "section_code": sec_code,
            "title": exam_meta["title"],
            "time_limit_sec": time_limit_sec,
            "order_index": 1,
            "question_count": len(q_ids),
        }
    ]
    q_rows: list[sqlite3.Row] = []
    if q_ids:
        placeholders = ",".join("?" for _ in q_ids)
        rows = conn.execute(
            f"""
            SELECT q.*, s.section_code
            FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE q.id IN ({placeholders})
            """,
            q_ids,
        ).fetchall()
        by_id = {int(r["id"]): r for r in rows}
        q_rows = [by_id[qid] for qid in q_ids if qid in by_id]

    p_ids = list(
        dict.fromkeys(int(q["passage_id"]) for q in q_rows if q["passage_id"] is not None)
    )
    p_rows: list[sqlite3.Row] = []
    if p_ids:
        placeholders = ",".join("?" for _ in p_ids)
        p_rows = conn.execute(
            f"SELECT * FROM passages WHERE id IN ({placeholders}) ORDER BY mondai_number ASC, id ASC",
            p_ids,
        ).fetchall()

    return exam_meta, sections, p_rows, q_rows, sec_code, time_limit_sec


@router.get("/{attempt_id}", response_model=AttemptDetailResponse)
def get_attempt_detail(
    attempt_id: int,
    section_code: Optional[SectionCode] = Query(default=None),
    conn: sqlite3.Connection = Depends(get_db),
) -> AttemptDetailResponse:
    attempt = conn.execute(
        "SELECT * FROM attempts WHERE id = ?", (attempt_id,)
    ).fetchone()
    if attempt is None:
        raise HTTPException(status_code=404, detail=f"Attempt {attempt_id} not found")

    exam_id = attempt["exam_id"]
    if exam_id is None:
        exam_meta, sections, p_rows, q_rows, default_sec, time_limit_sec = (
            _load_drill_context(conn, attempt)
        )
        active_sec_code = section_code or default_sec
    else:
        exam_row = conn.execute(
            "SELECT id, title, exam_type, mock_category FROM exams WHERE id = ?", (exam_id,)
        ).fetchone()
        exam_meta = (
            {
                "id": int(exam_row["id"]),
                "title": exam_row["title"],
                "exam_type": exam_row["exam_type"],
                "mock_category": exam_row["mock_category"] or "",
            }
            if exam_row
            else {"id": exam_id, "title": "Exam", "exam_type": attempt["mode"], "mock_category": ""}
        )
        sections = fetch_sections_for_exam(conn, exam_id)
        active_sec_code = (
            section_code
            or attempt["current_section_code"]
            or (sections[0]["section_code"] if sections else None)
        )
        sec_row = next(
            (s for s in sections if s["section_code"] == active_sec_code), None
        )
        if sec_row is None and sections:
            sec_row = sections[0]
            active_sec_code = sec_row["section_code"]

        time_limit_sec = int(sec_row["time_limit_sec"]) if sec_row else 0
        if sec_row:
            p_rows = fetch_passages_for_section(conn, sec_row["id"])
            q_rows = fetch_questions_for_section(conn, sec_row["id"])
        else:
            p_rows, q_rows = [], []

    saved_answers = fetch_saved_answers(conn, attempt_id, active_sec_code)
    ans_by_qid = {a["question_id"]: a for a in saved_answers}

    sr_rows = conn.execute(
        "SELECT * FROM section_results WHERE attempt_id = ? ORDER BY id ASC",
        (attempt_id,),
    ).fetchall()
    section_results = [
        {
            "section_code": r["section_code"],
            "raw_earned_weight": float(r["raw_earned_weight"]),
            "raw_max_weight": float(r["raw_max_weight"]),
            "scaled_score_60": int(r["scaled_score_60"]),
            "correct_count": int(r["correct_count"]),
            "total_count": int(r["total_count"]),
            "accuracy_pct": float(r["accuracy_pct"]),
            "avg_time_sec": float(r["avg_time_sec"]),
        }
        for r in sr_rows
    ]
    submitted_codes = {r["section_code"] for r in sr_rows}
    is_section_revealed = (
        attempt["status"] == "completed"
        or (active_sec_code is not None and active_sec_code in submitted_codes)
    )

    if is_section_revealed:
        aa_rows = conn.execute(
            "SELECT question_id, is_correct FROM attempt_answers WHERE attempt_id = ?",
            (attempt_id,),
        ).fetchall()
        correct_by_qid = {
            int(r["question_id"]): bool(r["is_correct"])
            for r in aa_rows
            if r["is_correct"] is not None
        }
        passages_out = [serialize_graded_passage(p) for p in p_rows]
        questions_out = [
            serialize_graded_question(
                q,
                section_code_override=active_sec_code if exam_id is None else None,
                selected_option=ans_by_qid.get(int(q["id"]), {}).get("selected_option"),
                is_correct=correct_by_qid.get(int(q["id"]), False),
                is_flagged=ans_by_qid.get(int(q["id"]), {}).get("is_flagged", False),
            )
            for q in q_rows
        ]
    else:
        passages_out = [serialize_exam_passage(p) for p in p_rows]
        questions_out = [
            serialize_exam_question(
                q, section_code_override=active_sec_code if exam_id is None else None
            )
            for q in q_rows
        ]

    final_jlpt_result = None
    if attempt["col1_score"] is not None:
        final_jlpt_result = {
            "col1_language": int(attempt["col1_score"]),
            "col2_reading": int(attempt["col2_score"] or 0),
            "col3_listening": int(attempt["col3_score"] or 0),
            "total": int(attempt["total_score"] or 0),
            "passed": bool(attempt["passed"]),
            "fail_reasons": [
                str(x) for x in parse_json_list(attempt["fail_reasons_json"])
            ],
        }

    return AttemptDetailResponse(
        attempt_id=attempt_id,
        exam=exam_meta,
        mode=attempt["mode"],
        strict_mode=bool(attempt["strict_mode"]),
        status=attempt["status"],
        current_section_code=attempt["current_section_code"],
        sections=sections,
        active_section_code=active_sec_code,
        time_limit_sec=time_limit_sec,
        passages=passages_out,
        questions=questions_out,
        saved_answers=saved_answers,
        section_results=section_results,
        final_jlpt_result=final_jlpt_result,
    )


@router.post("/{attempt_id}/save-progress", response_model=SaveProgressResponse)
def save_progress(
    attempt_id: int,
    req: SaveProgressRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> SaveProgressResponse:
    attempt = conn.execute(
        "SELECT id, exam_id, status, current_section_code FROM attempts WHERE id = ?",
        (attempt_id,),
    ).fetchone()
    if attempt is None:
        raise HTTPException(status_code=404, detail=f"Attempt {attempt_id} not found")

    attempt_exam_id = attempt["exam_id"]
    default_sec = req.section_code or attempt["current_section_code"] or "moji_goi"
    for ans in req.answers:
        sec_code = req.section_code
        if not sec_code and attempt_exam_id is not None:
            row = conn.execute(
                """
                SELECT s.section_code
                FROM exam_section_questions esq
                JOIN sections s ON s.id = esq.section_id
                WHERE s.exam_id = ? AND esq.question_id = ?
                LIMIT 1
                """,
                (attempt_exam_id, ans.question_id),
            ).fetchone()
            if row:
                sec_code = row["section_code"]
        if not sec_code:
            sec_code = attempt["current_section_code"]
        if not sec_code:
            row = conn.execute(
                """
                SELECT s.section_code
                FROM questions q
                JOIN sections s ON s.id = q.section_id
                WHERE q.id = ?
                """,
                (ans.question_id,),
            ).fetchone()
            sec_code = row["section_code"] if row else default_sec

        conn.execute(
            """
            INSERT INTO attempt_answers (
                attempt_id, section_code, question_id, selected_option,
                star_order_json, is_flagged, time_spent_sec, answered_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ON CONFLICT(attempt_id, question_id) DO UPDATE SET
                section_code = excluded.section_code,
                selected_option = excluded.selected_option,
                star_order_json = excluded.star_order_json,
                is_flagged = excluded.is_flagged,
                time_spent_sec = excluded.time_spent_sec,
                answered_at = datetime('now')
            """,
            (
                attempt_id,
                sec_code,
                ans.question_id,
                ans.selected_option,
                json.dumps(ans.star_order) if ans.star_order is not None else None,
                1 if ans.is_flagged else 0,
                float(ans.time_spent_sec or 0.0),
            ),
        )

    conn.commit()
    return SaveProgressResponse(saved_count=len(req.answers), attempt_id=attempt_id)


@router.post("/{attempt_id}/submit-section", response_model=SubmitSectionResponse)
def submit_section(
    attempt_id: int,
    req: SubmitSectionRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> SubmitSectionResponse:
    attempt = conn.execute(
        "SELECT * FROM attempts WHERE id = ?", (attempt_id,)
    ).fetchone()
    if attempt is None:
        raise HTTPException(status_code=404, detail=f"Attempt {attempt_id} not found")

    exam_id = attempt["exam_id"]
    if exam_id is None:
        _, sections, p_rows, q_rows, drill_sec, _ = _load_drill_context(conn, attempt)
        # Ensure section_code on question rows matches the submitted section
        q_dicts = [dict(q) for q in q_rows]
        for qd in q_dicts:
            qd["section_code"] = req.section_code
        grading_input = q_dicts
    else:
        sections = fetch_sections_for_exam(conn, exam_id)
        sec_row = next(
            (s for s in sections if s["section_code"] == req.section_code), None
        )
        if sec_row is None:
            raise HTTPException(
                status_code=404,
                detail=f"Section '{req.section_code}' not found for attempt {attempt_id}",
            )
        p_rows = fetch_passages_for_section(conn, sec_row["id"])
        q_rows = fetch_questions_for_section(conn, sec_row["id"])
        grading_input = q_rows

    graded = grade_section(grading_input, req.answers)
    outcomes_by_qid = {o["question_id"]: o for o in graded["question_outcomes"]}

    # Upsert attempt_answers for every question in the section + enroll mistakes
    for out in graded["question_outcomes"]:
        qid = int(out["question_id"])
        is_correct = bool(out["is_correct"])
        is_flagged = bool(out["is_flagged"])
        star_order = out["star_order"]

        conn.execute(
            """
            INSERT INTO attempt_answers (
                attempt_id, section_code, question_id, selected_option,
                star_order_json, is_correct, is_flagged, time_spent_sec, answered_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            ON CONFLICT(attempt_id, question_id) DO UPDATE SET
                section_code = excluded.section_code,
                selected_option = excluded.selected_option,
                star_order_json = excluded.star_order_json,
                is_correct = excluded.is_correct,
                is_flagged = excluded.is_flagged,
                time_spent_sec = excluded.time_spent_sec,
                answered_at = datetime('now')
            """,
            (
                attempt_id,
                req.section_code,
                qid,
                out["selected_option"],
                json.dumps(star_order) if star_order is not None else None,
                1 if is_correct else 0,
                1 if is_flagged else 0,
                float(out["time_spent_sec"]),
            ),
        )

        if not is_correct or is_flagged:
            enroll_or_bump_mistake(conn, qid, is_wrong=(not is_correct))

    conn.execute(
        """
        INSERT INTO section_results (
            attempt_id, section_code, raw_earned_weight, raw_max_weight,
            scaled_score_60, correct_count, total_count, accuracy_pct,
            avg_time_sec, mondai_breakdown_json, submitted_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
        ON CONFLICT(attempt_id, section_code) DO UPDATE SET
            raw_earned_weight = excluded.raw_earned_weight,
            raw_max_weight = excluded.raw_max_weight,
            scaled_score_60 = excluded.scaled_score_60,
            correct_count = excluded.correct_count,
            total_count = excluded.total_count,
            accuracy_pct = excluded.accuracy_pct,
            avg_time_sec = excluded.avg_time_sec,
            mondai_breakdown_json = excluded.mondai_breakdown_json,
            submitted_at = datetime('now')
        """,
        (
            attempt_id,
            req.section_code,
            graded["raw_earned_weight"],
            graded["raw_max_weight"],
            graded["scaled_score_60"],
            graded["correct_count"],
            graded["total_count"],
            graded["accuracy_pct"],
            graded["avg_time_sec"],
            json.dumps(graded["mondai_breakdown"], ensure_ascii=False),
        ),
    )

    submitted_codes = {
        r["section_code"]
        for r in conn.execute(
            "SELECT section_code FROM section_results WHERE attempt_id = ?",
            (attempt_id,),
        ).fetchall()
    }
    remaining_sections = [
        s["section_code"]
        for s in sections
        if s["section_code"] not in submitted_codes
    ]
    next_section_code = remaining_sections[0] if remaining_sections else None

    final_jlpt_result: Optional[dict[str, Any]] = None
    if next_section_code is not None:
        conn.execute(
            "UPDATE attempts SET current_section_code = ? WHERE id = ?",
            (next_section_code, attempt_id),
        )
    else:
        if attempt["mode"] == "full_mock":
            final_jlpt_result = compute_final_jlpt_n3(conn, attempt_id)
            conn.execute(
                """
                UPDATE attempts
                SET status = 'completed',
                    completed_at = datetime('now'),
                    current_section_code = NULL,
                    col1_score = ?,
                    col2_score = ?,
                    col3_score = ?,
                    total_score = ?,
                    passed = ?,
                    fail_reasons_json = ?
                WHERE id = ?
                """,
                (
                    final_jlpt_result["col1_language"],
                    final_jlpt_result["col2_reading"],
                    final_jlpt_result["col3_listening"],
                    final_jlpt_result["total"],
                    1 if final_jlpt_result["passed"] else 0,
                    json.dumps(
                        final_jlpt_result["fail_reasons"], ensure_ascii=False
                    ),
                    attempt_id,
                ),
            )
        else:
            conn.execute(
                """
                UPDATE attempts
                SET status = 'completed',
                    completed_at = datetime('now'),
                    current_section_code = NULL
                WHERE id = ?
                """,
                (attempt_id,),
            )

    conn.commit()

    graded_passages = [serialize_graded_passage(p) for p in p_rows]
    graded_questions = []
    for q in q_rows:
        qid = int(q["id"])
        out = outcomes_by_qid.get(qid, {})
        graded_questions.append(
            serialize_graded_question(
                q,
                section_code_override=req.section_code if exam_id is None else None,
                selected_option=out.get("selected_option"),
                is_correct=bool(out.get("is_correct", False)),
                is_flagged=bool(out.get("is_flagged", False)),
            )
        )

    section_result_summary = {
        "section_code": req.section_code,
        "raw_earned_weight": graded["raw_earned_weight"],
        "raw_max_weight": graded["raw_max_weight"],
        "scaled_score_60": graded["scaled_score_60"],
        "correct_count": graded["correct_count"],
        "total_count": graded["total_count"],
        "accuracy_pct": graded["accuracy_pct"],
        "avg_time_sec": graded["avg_time_sec"],
    }

    return SubmitSectionResponse(
        attempt_id=attempt_id,
        section_result=section_result_summary,
        mondai_breakdown=graded["mondai_breakdown"],
        graded_passages=graded_passages,
        graded_questions=graded_questions,
        next_section_code=next_section_code,
        final_jlpt_result=final_jlpt_result,
    )
