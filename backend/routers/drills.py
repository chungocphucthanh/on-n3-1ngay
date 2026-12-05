"""Custom Skill Drill generator endpoint."""

from __future__ import annotations

import json
import random
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from backend.database.db import get_db
from backend.models.schemas import (
    CheckDrillAnswerRequest,
    CheckDrillAnswerResponse,
    GenerateDrillRequest,
    GenerateDrillResponse,
)
from backend.services.exam_helpers import (
    parse_json_list,
    serialize_exam_passage,
    serialize_exam_question,
    serialize_graded_question,
)
from backend.services.scoring import is_answer_correct
from backend.services.srs import enroll_or_bump_mistake

router = APIRouter(prefix="/api/drills", tags=["drills"])

_SKILL_TO_SECTION = {
    "kanji": "moji_goi",
    "vocab": "moji_goi",
    "grammar": "bunpou_dokkai",
    "star_puzzle": "bunpou_dokkai",
    "reading": "bunpou_dokkai",
    "listening": "choukai",
    "speaking": "choukai",
}

_VOCAB_CATEGORY_TAGS = {"Hán Việt", "Thuần Nhật", "Katakana", "Phó từ", "Từ láy"}


@router.post("/generate", response_model=GenerateDrillResponse)
def generate_drill(
    req: GenerateDrillRequest, conn: sqlite3.Connection = Depends(get_db)
) -> GenerateDrillResponse:
    where_clauses = ["q.status = 'active'"]
    params: list[Any] = []

    if req.skill_domain == "star_puzzle":
        where_clauses.append("q.skill_domain = 'grammar' AND q.mondai_number = 2")
    elif req.skill_domain == "speaking":
        # Prefer dedicated speaking questions if present; otherwise Choukai M4/M5 reflex prompts
        has_speaking = (
            conn.execute(
                "SELECT 1 FROM questions WHERE skill_domain = 'speaking' AND status = 'active' LIMIT 1"
            ).fetchone()
            is not None
        )
        if has_speaking:
            where_clauses.append("q.skill_domain = 'speaking'")
        else:
            where_clauses.append("q.skill_domain = 'listening' AND q.mondai_number IN (4, 5)")
    else:
        where_clauses.append("q.skill_domain = ?")
        params.append(req.skill_domain)

    if req.mondai_numbers:
        placeholders = ",".join("?" for _ in req.mondai_numbers)
        where_clauses.append(f"q.mondai_number IN ({placeholders})")
        params.extend(int(m) for m in req.mondai_numbers)

    sql = f"""
        SELECT q.*, s.section_code
        FROM questions q
        JOIN sections s ON s.id = q.section_id
        WHERE {' AND '.join(where_clauses)}
    """
    candidates = conn.execute(sql, params).fetchall()

    if req.tags:
        requested_tags = [t.strip() for t in req.tags if t.strip()]
        cat_words: set[str] = set()
        for tag in requested_tags:
            if tag in _VOCAB_CATEGORY_TAGS:
                v_rows = conn.execute(
                    "SELECT word_ja FROM vocab_cards WHERE category_tags LIKE '%' || ? || '%'",
                    (tag,),
                ).fetchall()
                cat_words.update(r["word_ja"] for r in v_rows if r["word_ja"])

        filtered: list[sqlite3.Row] = []
        for row in candidates:
            q_tags = [str(t) for t in parse_json_list(row["tags_json"])]
            if any(rt in q_tags or any(rt in qt for qt in q_tags) for rt in requested_tags):
                filtered.append(row)
                continue
            if cat_words:
                blob = f"{row['stem_ja']} {row['options_json']}"
                if any(w in blob for w in cat_words):
                    filtered.append(row)
        candidates = filtered

    chosen = list(candidates)
    random.shuffle(chosen)
    chosen = chosen[: req.limit]

    section_code = _SKILL_TO_SECTION.get(req.skill_domain, "moji_goi")
    time_limit_sec = req.time_limit_sec or (req.limit * 45)
    question_ids = [int(q["id"]) for q in chosen]

    cfg = {
        "skill_domain": req.skill_domain,
        "section_code": section_code,
        "mondai_numbers": req.mondai_numbers,
        "tags": req.tags,
        "time_limit_sec": time_limit_sec,
        "immediate_feedback": bool(req.immediate_feedback),
        "question_ids": question_ids,
        "title": f"Skill Drill: {req.skill_domain}",
    }

    cur = conn.execute(
        """
        INSERT INTO attempts (exam_id, mode, strict_mode, status, current_section_code, config_json)
        VALUES (NULL, 'skill_drill', 0, 'in_progress', ?, ?)
        """,
        (section_code, json.dumps(cfg, ensure_ascii=False)),
    )
    conn.commit()
    attempt_id = int(cur.lastrowid)

    passage_ids = list(
        dict.fromkeys(int(q["passage_id"]) for q in chosen if q["passage_id"] is not None)
    )
    passages_out: list[dict[str, Any]] = []
    if passage_ids:
        placeholders = ",".join("?" for _ in passage_ids)
        p_rows = conn.execute(
            f"SELECT * FROM passages WHERE id IN ({placeholders}) ORDER BY mondai_number ASC, id ASC",
            passage_ids,
        ).fetchall()
        passages_out = [serialize_exam_passage(p) for p in p_rows]

    questions_out = [
        serialize_exam_question(q, section_code_override=section_code) for q in chosen
    ]

    return GenerateDrillResponse(
        attempt_id=attempt_id,
        mode="skill_drill",
        section_code=section_code,
        time_limit_sec=time_limit_sec,
        passages=passages_out,
        questions=questions_out,
    )


@router.post("/check-answer", response_model=CheckDrillAnswerResponse)
def check_drill_answer(
    req: CheckDrillAnswerRequest, conn: sqlite3.Connection = Depends(get_db)
) -> CheckDrillAnswerResponse:
    attempt = conn.execute(
        "SELECT id, mode, current_section_code, config_json FROM attempts WHERE id = ?",
        (req.attempt_id,),
    ).fetchone()
    if attempt is None:
        raise HTTPException(
            status_code=404, detail=f"Attempt {req.attempt_id} not found"
        )
    if attempt["mode"] != "skill_drill":
        raise HTTPException(
            status_code=400,
            detail=f"Attempt {req.attempt_id} is not a skill_drill attempt",
        )

    try:
        cfg = json.loads(attempt["config_json"] or "{}")
    except Exception:
        cfg = {}
    q_ids = [int(x) for x in cfg.get("question_ids", [])]
    if req.question_id not in q_ids:
        raise HTTPException(
            status_code=404,
            detail=f"Question {req.question_id} not found in drill attempt {req.attempt_id}",
        )

    q_row = conn.execute(
        """
        SELECT q.*, s.section_code
        FROM questions q
        JOIN sections s ON s.id = q.section_id
        WHERE q.id = ?
        """,
        (req.question_id,),
    ).fetchone()
    if q_row is None:
        raise HTTPException(
            status_code=404, detail=f"Question {req.question_id} not found"
        )

    sec_code = cfg.get("section_code") or attempt["current_section_code"] or q_row["section_code"]
    correct = is_answer_correct(q_row, req)

    conn.execute(
        """
        INSERT INTO attempt_answers (
            attempt_id, section_code, question_id, selected_option,
            star_order_json, is_correct, is_flagged, time_spent_sec, answered_at
        )
        VALUES (?, ?, ?, ?, ?, ?, 0, 0.0, datetime('now'))
        ON CONFLICT(attempt_id, question_id) DO UPDATE SET
            section_code = excluded.section_code,
            selected_option = excluded.selected_option,
            star_order_json = excluded.star_order_json,
            is_correct = excluded.is_correct,
            answered_at = datetime('now')
        """,
        (
            req.attempt_id,
            sec_code,
            req.question_id,
            req.selected_option,
            json.dumps(req.star_order) if req.star_order is not None else None,
            1 if correct else 0,
        ),
    )

    if not correct:
        enroll_or_bump_mistake(conn, req.question_id, is_wrong=True)

    conn.commit()

    graded_q = serialize_graded_question(
        q_row,
        section_code_override=sec_code,
        selected_option=req.selected_option,
        is_correct=correct,
        is_flagged=False,
    )
    return CheckDrillAnswerResponse(
        attempt_id=req.attempt_id,
        is_correct=correct,
        graded_question=graded_q,
    )
