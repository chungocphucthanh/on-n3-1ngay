"""Deterministic JLPT N3 weighted scoring and 3-column pass/fail engine."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from typing import Any, Iterable, Mapping, Optional, Union


def get_question_weight(
    section_code: str, skill_domain: str, mondai_number: int
) -> float:
    """Return the exact deterministic JLPT N3 weight for a question."""
    m = int(mondai_number)
    if section_code == "moji_goi":
        return 1.5 if m == 5 else 1.0
    if section_code == "bunpou_dokkai":
        if skill_domain == "grammar" or m in (1, 2, 3):
            return 1.5 if m == 3 else 1.0
        reading_weights = {4: 2.0, 5: 3.0, 6: 4.0, 7: 3.0}
        return reading_weights.get(m, 2.0)
    if section_code == "choukai":
        return 2.0 if m in (1, 2, 3) else 1.0
    return 1.0


def _get_attr(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(key, default)
    try:
        return obj[key]
    except (KeyError, IndexError, TypeError):
        return getattr(obj, key, default)


def _parse_json_list(val: Any) -> Optional[list[int]]:
    if val is None:
        return None
    if isinstance(val, list):
        return [int(x) for x in val]
    if isinstance(val, str) and val.strip():
        try:
            parsed = json.loads(val)
            if isinstance(parsed, list):
                return [int(x) for x in parsed]
        except Exception:
            return None
    return None


def is_answer_correct(question: Any, answer: Optional[Any]) -> bool:
    """Evaluate correctness of a user answer against a question row or dict."""
    if answer is None:
        return False

    correct_option = _get_attr(question, "correct_option")
    selected_option = _get_attr(answer, "selected_option")

    if selected_option is not None and correct_option is not None:
        return int(selected_option) == int(correct_option)

    # Support star_puzzle answers supplied solely via star_order
    star_order = _get_attr(answer, "star_order")
    if star_order is None:
        star_order = _parse_json_list(_get_attr(answer, "star_order_json"))

    star_correct = _get_attr(question, "star_correct_order")
    if star_correct is None:
        star_correct = _parse_json_list(
            _get_attr(question, "star_correct_order_json")
        )
    star_target = _get_attr(question, "star_target_index")

    if star_order is not None and star_correct is not None:
        return [int(x) for x in star_order] == [int(x) for x in star_correct]

    if (
        star_order is not None
        and star_target is not None
        and correct_option is not None
        and 1 <= int(star_target) <= len(star_order)
    ):
        return int(star_order[int(star_target) - 1]) == int(correct_option)

    return False


def grade_section(
    questions: Iterable[Any],
    answers: Union[Iterable[Any], Mapping[int, Any]],
) -> dict[str, Any]:
    """Grade all questions in a single section with deterministic N3 weights."""
    q_list = list(questions)
    if isinstance(answers, Mapping):
        ans_map: dict[int, Any] = {int(k): v for k, v in answers.items()}
    else:
        ans_map = {}
        for ans in answers:
            qid = _get_attr(ans, "question_id")
            if qid is not None:
                ans_map[int(qid)] = ans

    raw_earned = 0.0
    raw_max = 0.0
    correct_count = 0
    total_count = len(q_list)
    total_time = 0.0

    mondai_buckets: dict[int, dict[str, Any]] = defaultdict(
        lambda: {
            "mondai_number": 0,
            "skill_domain": "",
            "correct": 0,
            "total": 0,
            "earned_weight": 0.0,
            "max_weight": 0.0,
        }
    )
    outcomes: list[dict[str, Any]] = []

    for q in q_list:
        qid = int(_get_attr(q, "id"))
        section_code = str(_get_attr(q, "section_code"))
        skill_domain = str(_get_attr(q, "skill_domain"))
        mondai_number = int(_get_attr(q, "mondai_number"))
        weight = get_question_weight(section_code, skill_domain, mondai_number)

        ans = ans_map.get(qid)
        correct = is_answer_correct(q, ans)
        selected_option = (
            _get_attr(ans, "selected_option") if ans is not None else None
        )
        star_order = _get_attr(ans, "star_order") if ans is not None else None
        is_flagged = bool(_get_attr(ans, "is_flagged", False)) if ans is not None else False
        time_spent = float(_get_attr(ans, "time_spent_sec", 0.0) or 0.0) if ans is not None else 0.0

        raw_max += weight
        total_time += time_spent
        if correct:
            raw_earned += weight
            correct_count += 1

        bucket = mondai_buckets[mondai_number]
        bucket["mondai_number"] = mondai_number
        if not bucket["skill_domain"]:
            bucket["skill_domain"] = skill_domain
        bucket["total"] += 1
        bucket["max_weight"] += weight
        if correct:
            bucket["correct"] += 1
            bucket["earned_weight"] += weight

        outcomes.append(
            {
                "question_id": qid,
                "section_code": section_code,
                "selected_option": selected_option,
                "star_order": star_order,
                "is_correct": correct,
                "is_flagged": is_flagged,
                "time_spent_sec": time_spent,
                "weight": weight,
            }
        )

    scaled_score_60 = round((raw_earned / raw_max) * 60) if raw_max > 0 else 0
    accuracy_pct = round((correct_count / total_count) * 100, 1) if total_count > 0 else 0.0
    avg_time_sec = round(total_time / total_count, 2) if total_count > 0 else 0.0

    mondai_breakdown: list[dict[str, Any]] = []
    for m_num in sorted(mondai_buckets.keys()):
        b = mondai_buckets[m_num]
        m_total = b["total"]
        mondai_breakdown.append(
            {
                "mondai_number": m_num,
                "skill_domain": b["skill_domain"],
                "correct": b["correct"],
                "total": m_total,
                "accuracy_pct": round((b["correct"] / m_total) * 100, 1)
                if m_total > 0
                else 0.0,
                "earned_weight": round(b["earned_weight"], 4),
                "max_weight": round(b["max_weight"], 4),
            }
        )

    return {
        "raw_earned_weight": round(raw_earned, 4),
        "raw_max_weight": round(raw_max, 4),
        "scaled_score_60": int(scaled_score_60),
        "correct_count": correct_count,
        "total_count": total_count,
        "accuracy_pct": accuracy_pct,
        "avg_time_sec": avg_time_sec,
        "mondai_breakdown": mondai_breakdown,
        "question_outcomes": outcomes,
    }


def classify_jlpt_column(
    section_code: str, skill_domain: str, mondai_number: int
) -> str:
    """Map a question to its official JLPT N3 scoring column."""
    if section_code == "moji_goi":
        return "col1"
    if section_code == "bunpou_dokkai":
        if skill_domain == "grammar" or int(mondai_number) in (1, 2, 3):
            return "col1"
        return "col2"
    if section_code == "choukai":
        return "col3"
    return "col1"


def compute_three_column_scores(
    question_rows_with_answers: Iterable[Any],
) -> dict[str, Any]:
    """Pure helper computing the official 3-column JLPT N3 score (0..180) and pass/fail."""
    earned = {"col1": 0.0, "col2": 0.0, "col3": 0.0}
    max_w = {"col1": 0.0, "col2": 0.0, "col3": 0.0}

    for row in question_rows_with_answers:
        section_code = str(_get_attr(row, "section_code"))
        skill_domain = str(_get_attr(row, "skill_domain"))
        mondai_number = int(_get_attr(row, "mondai_number"))
        weight = get_question_weight(section_code, skill_domain, mondai_number)
        col = classify_jlpt_column(section_code, skill_domain, mondai_number)

        raw_is_correct = _get_attr(row, "is_correct")
        if raw_is_correct is not None:
            correct = bool(int(raw_is_correct))
        else:
            correct = is_answer_correct(row, row)

        max_w[col] += weight
        if correct:
            earned[col] += weight

    col1 = round((earned["col1"] / max_w["col1"]) * 60) if max_w["col1"] > 0 else 0
    col2 = round((earned["col2"] / max_w["col2"]) * 60) if max_w["col2"] > 0 else 0
    col3 = round((earned["col3"] / max_w["col3"]) * 60) if max_w["col3"] > 0 else 0
    total = col1 + col2 + col3

    passed = col1 >= 19 and col2 >= 19 and col3 >= 19 and total >= 95
    fail_reasons: list[str] = []
    if not passed:
        if col1 < 19:
            fail_reasons.append(
                f"Điểm liệt Kiến thức ngôn ngữ (Từ vựng・Ngữ pháp): {col1}/60 (< 19 điểm liệt)"
            )
        if col2 < 19:
            fail_reasons.append(
                f"Điểm liệt Đọc hiểu (Dokkai): {col2}/60 (< 19 điểm liệt)"
            )
        if col3 < 19:
            fail_reasons.append(
                f"Điểm liệt Nghe hiểu (Choukai): {col3}/60 (< 19 điểm liệt)"
            )
        if total < 95:
            fail_reasons.append(
                f"Tổng điểm chưa đạt chuẩn đỗ JLPT N3: {total}/180 (< 95 điểm)"
            )

    return {
        "col1_language": int(col1),
        "col2_reading": int(col2),
        "col3_listening": int(col3),
        "total": int(total),
        "passed": passed,
        "fail_reasons": fail_reasons,
    }


def compute_final_jlpt_n3(
    conn: sqlite3.Connection, attempt_id: int
) -> dict[str, Any]:
    """Aggregate attempt_answers + questions + sections across all 3 sections of an attempt."""
    attempt_row = conn.execute(
        "SELECT id, exam_id FROM attempts WHERE id = ?", (attempt_id,)
    ).fetchone()
    if attempt_row is None:
        raise ValueError(f"Attempt {attempt_id} not found")

    exam_id = attempt_row["exam_id"]
    if exam_id is not None:
        rows = conn.execute(
            """
            SELECT
                s.section_code AS section_code,
                q.skill_domain AS skill_domain,
                q.mondai_number AS mondai_number,
                q.correct_option AS correct_option,
                q.star_target_index AS star_target_index,
                q.star_correct_order_json AS star_correct_order_json,
                aa.selected_option AS selected_option,
                aa.star_order_json AS star_order_json,
                COALESCE(aa.is_correct, 0) AS is_correct
            FROM sections s
            JOIN exam_section_questions esq ON esq.section_id = s.id
            JOIN questions q ON q.id = esq.question_id
            LEFT JOIN attempt_answers aa
                ON aa.question_id = q.id AND aa.attempt_id = ?
            WHERE s.exam_id = ? AND q.status = 'active'

            UNION ALL

            SELECT
                s.section_code AS section_code,
                q.skill_domain AS skill_domain,
                q.mondai_number AS mondai_number,
                q.correct_option AS correct_option,
                q.star_target_index AS star_target_index,
                q.star_correct_order_json AS star_correct_order_json,
                aa.selected_option AS selected_option,
                aa.star_order_json AS star_order_json,
                COALESCE(aa.is_correct, 0) AS is_correct
            FROM sections s
            JOIN questions q ON q.section_id = s.id
            LEFT JOIN attempt_answers aa
                ON aa.question_id = q.id AND aa.attempt_id = ?
            WHERE s.exam_id = ? AND q.status = 'active'
              AND NOT EXISTS (
                  SELECT 1 FROM exam_section_questions esq0 WHERE esq0.section_id = s.id
              )
            """,
            (attempt_id, exam_id, attempt_id, exam_id),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT
                aa.section_code AS section_code,
                q.skill_domain AS skill_domain,
                q.mondai_number AS mondai_number,
                q.correct_option AS correct_option,
                q.star_target_index AS star_target_index,
                q.star_correct_order_json AS star_correct_order_json,
                aa.selected_option AS selected_option,
                aa.star_order_json AS star_order_json,
                COALESCE(aa.is_correct, 0) AS is_correct
            FROM attempt_answers aa
            JOIN questions q ON q.id = aa.question_id
            WHERE aa.attempt_id = ?
            """,
            (attempt_id,),
        ).fetchall()

    return compute_three_column_scores(rows)
