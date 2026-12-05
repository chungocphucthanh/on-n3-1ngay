"""Exam listing, detail, and live-exam start endpoints."""

from __future__ import annotations

import sqlite3
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.database.db import get_db
from backend.models.schemas import (
    ExamDetailResponse,
    ExamListResponse,
    ExamType,
    StartExamRequest,
    StartExamResponse,
)
from backend.services.exam_helpers import (
    fetch_passages_for_section,
    fetch_questions_for_section,
    fetch_sections_for_exam,
    serialize_exam_passage,
    serialize_exam_question,
)

router = APIRouter(prefix="/api/exams", tags=["exams"])


def _get_exam_progress(
    conn: sqlite3.Connection, exam_id: int, exam_type: str, mock_category: str
) -> dict[str, Any]:
    has_completed = (
        conn.execute(
            "SELECT 1 FROM attempts WHERE exam_id = ? AND status = 'completed' LIMIT 1",
            (exam_id,),
        ).fetchone()
        is not None
    )
    in_prog_row = conn.execute(
        "SELECT id FROM attempts WHERE exam_id = ? AND status = 'in_progress' ORDER BY id DESC LIMIT 1",
        (exam_id,),
    ).fetchone()
    in_progress_attempt_id = int(in_prog_row["id"]) if in_prog_row is not None else None

    if has_completed:
        attempt_status = "completed"
    else:
        attempt_status = "in_progress" if in_progress_attempt_id is not None else "not_started"

    best_scaled_score_60 = None
    best_correct_count = None
    best_total_count = None
    best_total_score_180 = None
    best_passed: Optional[bool] = None

    if attempt_status == "completed":
        if mock_category == "full_mock" or exam_type == "full_mock":
            row = conn.execute(
                """
                SELECT MAX(total_score) AS best_total,
                       MAX(CASE WHEN passed = 1 THEN 1 ELSE 0 END) AS any_passed
                FROM attempts
                WHERE exam_id = ? AND status = 'completed' AND total_score IS NOT NULL
                """,
                (exam_id,),
            ).fetchone()
            if row and row["best_total"] is not None:
                best_total_score_180 = int(row["best_total"])
                best_passed = bool(row["any_passed"])
        else:
            row = conn.execute(
                """
                SELECT sr.scaled_score_60, sr.correct_count, sr.total_count
                FROM section_results sr
                JOIN attempts a ON a.id = sr.attempt_id
                WHERE a.exam_id = ? AND a.status = 'completed'
                ORDER BY sr.scaled_score_60 DESC, sr.correct_count DESC, sr.id DESC
                LIMIT 1
                """,
                (exam_id,),
            ).fetchone()
            if row is not None:
                best_scaled_score_60 = int(row["scaled_score_60"])
                best_correct_count = int(row["correct_count"])
                best_total_count = int(row["total_count"])
                best_passed = best_scaled_score_60 >= 32

    return {
        "attempt_status": attempt_status,
        "in_progress_attempt_id": in_progress_attempt_id,
        "best_passed": best_passed,
        "best_scaled_score_60": best_scaled_score_60,
        "best_correct_count": best_correct_count,
        "best_total_count": best_total_count,
        "best_total_score_180": best_total_score_180,
    }


@router.get("", response_model=ExamListResponse)
def list_exams(
    exam_type: Optional[ExamType] = Query(default=None),
    mock_category: Optional[str] = Query(default=None),
    conn: sqlite3.Connection = Depends(get_db),
) -> ExamListResponse:
    if mock_category:
        if exam_type:
            exam_rows = conn.execute(
                """
                SELECT * FROM exams
                WHERE mock_category = ? AND exam_type = ?
                ORDER BY id ASC
                """,
                (mock_category, exam_type),
            ).fetchall()
        else:
            exam_rows = conn.execute(
                """
                SELECT * FROM exams
                WHERE mock_category = ?
                ORDER BY id ASC
                """,
                (mock_category,),
            ).fetchall()
    elif exam_type:
        exam_rows = conn.execute(
            """
            SELECT * FROM exams
            WHERE exam_type = ?
            ORDER BY is_official_format DESC, id ASC
            """,
            (exam_type,),
        ).fetchall()
    else:
        exam_rows = conn.execute(
            """
            SELECT * FROM exams
            ORDER BY
                CASE exam_type
                    WHEN 'full_mock' THEN 1
                    WHEN 'section_pack' THEN 2
                    ELSE 3
                END,
                is_official_format DESC,
                id ASC
            """
        ).fetchall()

    exams_out = []
    for er in exam_rows:
        eid = int(er["id"])
        mc = er["mock_category"] if "mock_category" in er.keys() else ""
        sections = fetch_sections_for_exam(conn, eid)
        total_q = sum(s["question_count"] for s in sections)
        total_dur = sum(s["time_limit_sec"] for s in sections)
        progress = _get_exam_progress(conn, eid, er["exam_type"], mc or "")
        exams_out.append(
            {
                "id": eid,
                "title": er["title"],
                "exam_type": er["exam_type"],
                "is_official_format": bool(er["is_official_format"]),
                "description": er["description"] or "",
                "mock_category": mc or "",
                "level": "N3",
                **progress,
                "total_questions": total_q,
                "total_duration_sec": total_dur,
                "sections": sections,
            }
        )

    return ExamListResponse(exams=exams_out)


@router.get("/{exam_id}", response_model=ExamDetailResponse)
def get_exam_detail(
    exam_id: int, conn: sqlite3.Connection = Depends(get_db)
) -> ExamDetailResponse:
    er = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
    if er is None:
        raise HTTPException(status_code=404, detail=f"Exam {exam_id} not found")

    mc = er["mock_category"] if "mock_category" in er.keys() else ""
    sections = fetch_sections_for_exam(conn, exam_id)
    return ExamDetailResponse(
        id=int(er["id"]),
        title=er["title"],
        exam_type=er["exam_type"],
        is_official_format=bool(er["is_official_format"]),
        description=er["description"] or "",
        mock_category=mc or "",
        level="N3",
        sections=sections,
    )


@router.post("/start", response_model=StartExamResponse)
def start_exam(
    req: StartExamRequest, conn: sqlite3.Connection = Depends(get_db)
) -> StartExamResponse:
    er = conn.execute("SELECT * FROM exams WHERE id = ?", (req.exam_id,)).fetchone()
    if er is None:
        raise HTTPException(status_code=404, detail=f"Exam {req.exam_id} not found")

    sections = fetch_sections_for_exam(conn, req.exam_id)
    if not sections:
        raise HTTPException(
            status_code=400, detail=f"Exam {req.exam_id} has no sections"
        )

    if req.section_code:
        matching = [s for s in sections if s["section_code"] == req.section_code]
        if not matching:
            raise HTTPException(
                status_code=404,
                detail=f"Section '{req.section_code}' not found in exam {req.exam_id}",
            )
        active_sec = matching[0]
    else:
        active_sec = sections[0]

    active_section_code = active_sec["section_code"]
    active_section_id = active_sec["id"]

    cur = conn.execute(
        """
        INSERT INTO attempts (exam_id, mode, strict_mode, status, current_section_code, config_json)
        VALUES (?, ?, ?, 'in_progress', ?, '{}')
        """,
        (req.exam_id, er["exam_type"], 1 if req.strict_mode else 0, active_section_code),
    )
    conn.commit()
    attempt_id = int(cur.lastrowid)

    passage_rows = fetch_passages_for_section(conn, active_section_id)
    question_rows = fetch_questions_for_section(conn, active_section_id)
    mc = er["mock_category"] if "mock_category" in er.keys() else ""

    return StartExamResponse(
        attempt_id=attempt_id,
        mode=er["exam_type"],
        strict_mode=req.strict_mode,
        exam={
            "id": int(er["id"]),
            "title": er["title"],
            "exam_type": er["exam_type"],
            "mock_category": mc or "",
        },
        sections=sections,
        active_section_code=active_section_code,
        time_limit_sec=int(active_sec["time_limit_sec"]),
        passages=[serialize_exam_passage(p) for p in passage_rows],
        questions=[serialize_exam_question(q) for q in question_rows],
        saved_answers=[],
    )
