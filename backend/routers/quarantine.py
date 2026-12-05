"""Quarantine queue endpoints for reviewing and fixing broken questions."""

from __future__ import annotations

import json
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.database.db import get_db
from backend.models.schemas import (
    DeleteQuarantineResponse,
    QuarantineListResponse,
    UpdateQuarantineRequest,
    UpdateQuarantineResponse,
)
from backend.services.exam_helpers import parse_json_list
from backend.services.media import format_media_url

router = APIRouter(prefix="/api/quarantine", tags=["quarantine"])


@router.get("", response_model=QuarantineListResponse)
def list_quarantine_questions(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    conn: sqlite3.Connection = Depends(get_db),
) -> QuarantineListResponse:
    total = int(
        conn.execute(
            "SELECT COUNT(*) FROM questions WHERE status = 'quarantine'"
        ).fetchone()[0]
    )

    rows = conn.execute(
        """
        SELECT
            q.*,
            s.section_code,
            e.title AS exam_title,
            COALESCE(src.path_or_url, '') AS source_path
        FROM questions q
        JOIN sections s ON s.id = q.section_id
        JOIN exams e ON e.id = s.exam_id
        LEFT JOIN sources src ON src.id = q.source_id
        WHERE q.status = 'quarantine'
        ORDER BY q.id ASC
        LIMIT ? OFFSET ?
        """,
        (limit, offset),
    ).fetchall()

    items = []
    for r in rows:
        items.append(
            {
                "id": int(r["id"]),
                "exam_title": r["exam_title"],
                "section_code": r["section_code"],
                "skill_domain": r["skill_domain"],
                "mondai_number": int(r["mondai_number"]),
                "question_number": int(r["question_number"]),
                "stem_ja": r["stem_ja"] or "",
                "options": [str(x) for x in parse_json_list(r["options_json"])],
                "correct_option": (
                    int(r["correct_option"])
                    if r["correct_option"] is not None
                    else None
                ),
                "explanation_vi": r["explanation_vi"] or "",
                "source_path": r["source_path"] or "",
                "audio_url": format_media_url(r["audio_path"], "audio"),
                "image_url": format_media_url(r["image_path"], "images"),
                "tags": [str(t) for t in parse_json_list(r["tags_json"])],
            }
        )

    return QuarantineListResponse(total=total, items=items)


@router.put("/{question_id}", response_model=UpdateQuarantineResponse)
def update_quarantine_question(
    question_id: int,
    req: UpdateQuarantineRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> UpdateQuarantineResponse:
    row = conn.execute(
        "SELECT id, skill_domain, mondai_number FROM questions WHERE id = ?",
        (question_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Question {question_id} not found")

    new_skill = req.skill_domain or row["skill_domain"]
    new_mondai = (
        req.mondai_number if req.mondai_number is not None else int(row["mondai_number"])
    )

    conn.execute(
        """
        UPDATE questions
        SET stem_ja = ?,
            options_json = ?,
            correct_option = ?,
            explanation_vi = ?,
            skill_domain = ?,
            mondai_number = ?,
            status = 'active'
        WHERE id = ?
        """,
        (
            req.stem_ja,
            json.dumps(req.options, ensure_ascii=False),
            req.correct_option,
            req.explanation_vi,
            new_skill,
            new_mondai,
            question_id,
        ),
    )
    conn.commit()

    return UpdateQuarantineResponse(
        id=question_id,
        status="active",
        correct_option=req.correct_option,
    )


@router.delete("/{question_id}", response_model=DeleteQuarantineResponse)
def delete_quarantine_question(
    question_id: int,
    conn: sqlite3.Connection = Depends(get_db),
) -> DeleteQuarantineResponse:
    row = conn.execute(
        "SELECT id FROM questions WHERE id = ?", (question_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Question {question_id} not found")

    conn.execute("DELETE FROM questions WHERE id = ?", (question_id,))
    conn.commit()
    return DeleteQuarantineResponse(deleted=True, id=question_id)
