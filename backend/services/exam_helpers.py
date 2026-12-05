"""Shared serialization and query helpers for exams, drills, attempts, and mistakes."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Optional

from backend.services.media import format_media_url
from backend.services.scoring import get_question_weight


def parse_json_list(raw: Any, default: Optional[list[Any]] = None) -> list[Any]:
    if isinstance(raw, list):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return parsed
        except Exception:
            pass
    return list(default) if default is not None else []


def parse_json_int_list(raw: Any) -> Optional[list[int]]:
    if raw is None:
        return None
    if isinstance(raw, list):
        return [int(x) for x in raw]
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [int(x) for x in parsed]
        except Exception:
            return None
    return None


def parse_option_breakdown(raw: Any) -> list[dict[str, Any]]:
    items = parse_json_list(raw)
    out: list[dict[str, Any]] = []
    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            continue
        out.append(
            {
                "option_number": int(item.get("option_number") or idx),
                "text": str(item.get("text") or ""),
                "reading_kana": str(item.get("reading_kana") or ""),
                "han_viet": str(item.get("han_viet") or ""),
                "meaning_vi": str(item.get("meaning_vi") or ""),
                "is_correct": bool(item.get("is_correct", False)),
            }
        )
    return out


def _get_row_val(row: Any, key: str, default: Any = None) -> Any:
    if isinstance(row, dict):
        return row.get(key, default)
    try:
        return row[key]
    except (KeyError, IndexError, TypeError):
        return default


def _resolve_question_number(row: Any) -> int:
    disp = _get_row_val(row, "display_question_number")
    if disp is not None:
        return int(disp)
    return int(row["question_number"])


def serialize_exam_passage(row: sqlite3.Row) -> dict[str, Any]:
    """Serialize a passage for live exam/drill mode (furigana & translations stripped)."""
    return {
        "id": int(row["id"]),
        "mondai_number": int(row["mondai_number"]),
        "title": row["title"] or "",
        "content_ja": row["content_ja"] or "",
        "content_furigana_html": None,
        "media_image_url": format_media_url(row["media_image_path"], "images"),
    }


def serialize_graded_passage(row: sqlite3.Row) -> dict[str, Any]:
    """Serialize a passage with full furigana, translation, and transcripts."""
    return {
        "id": int(row["id"]),
        "mondai_number": int(row["mondai_number"]),
        "title": row["title"] or "",
        "content_ja": row["content_ja"] or "",
        "content_furigana_html": row["content_furigana_html"] or "",
        "translation_vi": row["translation_vi"] or "",
        "media_image_url": format_media_url(row["media_image_path"], "images"),
        "transcript_ja": row["transcript_ja"] or "",
        "transcript_vi": row["transcript_vi"] or "",
    }


def serialize_exam_question(
    row: sqlite3.Row, section_code_override: Optional[str] = None
) -> dict[str, Any]:
    """Serialize a question for live exam/drill mode (never leaks answers or explanations)."""
    sec_code = section_code_override or row["section_code"]
    skill_domain = row["skill_domain"]
    mondai_number = int(row["mondai_number"])
    raw_options = [str(x) for x in parse_json_list(row["options_json"])]
    hide_text = bool(row["hide_option_text_in_exam"])
    options = (
        [str(i + 1) for i in range(len(raw_options))]
        if hide_text
        else raw_options
    )

    return {
        "id": int(row["id"]),
        "section_code": sec_code,
        "passage_id": int(row["passage_id"]) if row["passage_id"] is not None else None,
        "skill_domain": skill_domain,
        "mondai_number": mondai_number,
        "question_number": _resolve_question_number(row),
        "stem_ja": row["stem_ja"] or "",
        "stem_furigana_html": None,
        "options": options,
        "hide_option_text_in_exam": hide_text,
        "star_target_index": (
            int(row["star_target_index"])
            if row["star_target_index"] is not None
            else None
        ),
        "weight": get_question_weight(sec_code, skill_domain, mondai_number),
        "audio_url": format_media_url(row["audio_path"], "audio"),
        "image_url": format_media_url(row["image_path"], "images"),
        "tags": [str(t) for t in parse_json_list(row["tags_json"])],
    }


def serialize_graded_question(
    row: sqlite3.Row,
    *,
    section_code_override: Optional[str] = None,
    selected_option: Optional[int] = None,
    is_correct: bool = False,
    is_flagged: bool = False,
) -> dict[str, Any]:
    """Serialize a question after submission (or in mistake review) with full explanations."""
    sec_code = section_code_override or row["section_code"]
    skill_domain = row["skill_domain"]
    mondai_number = int(row["mondai_number"])
    raw_options = [str(x) for x in parse_json_list(row["options_json"])]

    return {
        "id": int(row["id"]),
        "section_code": sec_code,
        "passage_id": int(row["passage_id"]) if row["passage_id"] is not None else None,
        "skill_domain": skill_domain,
        "mondai_number": mondai_number,
        "question_number": _resolve_question_number(row),
        "stem_ja": row["stem_ja"] or "",
        "stem_furigana_html": row["stem_furigana_html"] or "",
        "options": raw_options,
        "hide_option_text_in_exam": bool(row["hide_option_text_in_exam"]),
        "star_target_index": (
            int(row["star_target_index"])
            if row["star_target_index"] is not None
            else None
        ),
        "star_correct_order": parse_json_int_list(row["star_correct_order_json"]),
        "selected_option": selected_option,
        "correct_option": (
            int(row["correct_option"]) if row["correct_option"] is not None else None
        ),
        "is_correct": bool(is_correct),
        "is_flagged": bool(is_flagged),
        "weight": get_question_weight(sec_code, skill_domain, mondai_number),
        "explanation_vi": row["explanation_vi"] or "",
        "option_breakdown": parse_option_breakdown(
            _get_row_val(row, "option_breakdown_json")
        ),
        "evidence_quote_ja": row["evidence_quote_ja"] or "",
        "audio_url": format_media_url(row["audio_path"], "audio"),
        "image_url": format_media_url(row["image_path"], "images"),
        "tags": [str(t) for t in parse_json_list(row["tags_json"])],
    }


def fetch_sections_for_exam(
    conn: sqlite3.Connection, exam_id: int
) -> list[dict[str, Any]]:
    """Fetch ordered section summaries with active question counts for an exam."""
    rows = conn.execute(
        """
        SELECT
            s.id,
            s.section_code,
            s.title,
            s.time_limit_sec,
            s.order_index,
            CASE
                WHEN EXISTS (SELECT 1 FROM exam_section_questions esq WHERE esq.section_id = s.id)
                THEN (
                    SELECT COUNT(*)
                    FROM exam_section_questions esq
                    JOIN questions q ON q.id = esq.question_id
                    WHERE esq.section_id = s.id AND q.status = 'active'
                )
                ELSE (
                    SELECT COUNT(*)
                    FROM questions q
                    WHERE q.section_id = s.id AND q.status = 'active'
                )
            END AS question_count
        FROM sections s
        WHERE s.exam_id = ?
        ORDER BY s.order_index ASC, s.id ASC
        """,
        (exam_id,),
    ).fetchall()
    return [
        {
            "id": int(r["id"]),
            "section_code": r["section_code"],
            "title": r["title"],
            "time_limit_sec": int(r["time_limit_sec"]),
            "order_index": int(r["order_index"]),
            "question_count": int(r["question_count"]),
        }
        for r in rows
    ]


def fetch_questions_for_section(
    conn: sqlite3.Connection, section_id: int
) -> list[sqlite3.Row]:
    """Fetch active questions for a section via exam_section_questions or direct FK."""
    has_esq = (
        conn.execute(
            "SELECT 1 FROM exam_section_questions WHERE section_id = ? LIMIT 1",
            (section_id,),
        ).fetchone()
        is not None
    )
    if has_esq:
        return conn.execute(
            """
            SELECT
                q.*,
                s.section_code AS section_code,
                esq.display_question_number AS display_question_number
            FROM exam_section_questions esq
            JOIN sections s ON s.id = esq.section_id
            JOIN questions q ON q.id = esq.question_id
            WHERE esq.section_id = ? AND q.status = 'active'
            ORDER BY esq.order_index ASC, q.mondai_number ASC, esq.display_question_number ASC
            """,
            (section_id,),
        ).fetchall()

    return conn.execute(
        """
        SELECT q.*, s.section_code AS section_code
        FROM questions q
        JOIN sections s ON s.id = q.section_id
        WHERE q.section_id = ? AND q.status = 'active'
        ORDER BY q.mondai_number ASC, q.question_number ASC, q.id ASC
        """,
        (section_id,),
    ).fetchall()


def fetch_passages_for_section(
    conn: sqlite3.Connection, section_id: int
) -> list[sqlite3.Row]:
    """Fetch passages for a section via linked packaged questions or direct FK."""
    has_esq = (
        conn.execute(
            "SELECT 1 FROM exam_section_questions WHERE section_id = ? LIMIT 1",
            (section_id,),
        ).fetchone()
        is not None
    )
    if has_esq:
        return conn.execute(
            """
            SELECT DISTINCT p.*
            FROM passages p
            JOIN questions q ON q.passage_id = p.id
            JOIN exam_section_questions esq ON esq.question_id = q.id
            WHERE esq.section_id = ?
              AND q.passage_id IS NOT NULL
              AND q.status = 'active'
            ORDER BY p.mondai_number ASC, p.id ASC
            """,
            (section_id,),
        ).fetchall()

    return conn.execute(
        """
        SELECT * FROM passages
        WHERE section_id = ?
        ORDER BY mondai_number ASC, id ASC
        """,
        (section_id,),
    ).fetchall()


def fetch_saved_answers(
    conn: sqlite3.Connection,
    attempt_id: int,
    section_code: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Fetch persisted answers for an attempt (optionally filtered by section_code)."""
    if section_code:
        rows = conn.execute(
            """
            SELECT question_id, selected_option, star_order_json, is_flagged, time_spent_sec
            FROM attempt_answers
            WHERE attempt_id = ? AND section_code = ?
            ORDER BY id ASC
            """,
            (attempt_id, section_code),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT question_id, selected_option, star_order_json, is_flagged, time_spent_sec
            FROM attempt_answers
            WHERE attempt_id = ?
            ORDER BY id ASC
            """,
            (attempt_id,),
        ).fetchall()

    return [
        {
            "question_id": int(r["question_id"]),
            "selected_option": (
                int(r["selected_option"]) if r["selected_option"] is not None else None
            ),
            "star_order": parse_json_int_list(r["star_order_json"]),
            "is_flagged": bool(r["is_flagged"]),
            "time_spent_sec": float(r["time_spent_sec"] or 0.0),
        }
        for r in rows
    ]
