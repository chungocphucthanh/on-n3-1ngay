"""Deterministic JLPT N3 weighted scoring engine & section/Mondai labels."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Mapping, Optional


def get_question_weight(section_code: str, skill_domain: str, mondai_number: int) -> float:
    m = int(mondai_number)
    if section_code == "moji_goi":
        return 1.5 if m == 5 else 1.0
    if section_code == "bunpou_dokkai":
        if skill_domain == "grammar" or m in (1, 2, 3):
            return 1.5 if m == 3 else 1.0
        return {4: 2.0, 5: 3.0, 6: 4.0, 7: 3.0}.get(m, 2.0)
    if section_code == "choukai":
        return 2.0 if m in (1, 2, 3) else 1.0
    return 1.0


def classify_jlpt_column(section_code: str, skill_domain: str, mondai_number: int) -> str:
    if section_code == "moji_goi":
        return "col1"
    if section_code == "bunpou_dokkai":
        if skill_domain == "grammar" or int(mondai_number) in (1, 2, 3):
            return "col1"
        return "col2"
    if section_code == "choukai":
        return "col3"
    return "col1"


def grade_exam(
    sections: list[dict[str, Any]],
    answers: Mapping[int, Optional[int]],
    is_full_mock: bool = False,
) -> dict[str, Any]:
    """Grade all sections of an exam and compute official JLPT N3 3-column scores."""
    earned_col = {"col1": 0.0, "col2": 0.0, "col3": 0.0}
    max_col = {"col1": 0.0, "col2": 0.0, "col3": 0.0}

    section_results: dict[str, dict[str, Any]] = {}
    wrong_qids: list[int] = []
    total_correct = 0
    total_questions = 0

    for sec in sections:
        sec_code = sec["section_code"]
        sec_earned = 0.0
        sec_max = 0.0
        sec_correct = 0
        sec_total = len(sec["questions"])
        mondai_map: dict[int, dict[str, Any]] = defaultdict(
            lambda: {"mondai_number": 0, "skill_domain": "", "correct": 0, "total": 0}
        )

        for q in sec["questions"]:
            qid = int(q["id"])
            skill = q["skill_domain"]
            mnum = int(q["mondai_number"])
            w = get_question_weight(sec_code, skill, mnum)
            col = classify_jlpt_column(sec_code, skill, mnum)

            selected = answers.get(qid)
            correct_opt = q.get("correct_option")
            is_correct = (
                selected is not None
                and correct_opt is not None
                and int(selected) == int(correct_opt)
            )

            sec_max += w
            max_col[col] += w
            total_questions += 1

            mb = mondai_map[mnum]
            mb["mondai_number"] = mnum
            if not mb["skill_domain"]:
                mb["skill_domain"] = skill
            mb["total"] += 1

            if is_correct:
                sec_earned += w
                earned_col[col] += w
                sec_correct += 1
                total_correct += 1
                mb["correct"] += 1
            else:
                wrong_qids.append(qid)

        scaled_60 = round((sec_earned / sec_max) * 60) if sec_max > 0 else 0
        acc = round((sec_correct / sec_total) * 100, 1) if sec_total > 0 else 0.0
        section_results[sec_code] = {
            "section_code": sec_code,
            "title": sec["title"],
            "correct": sec_correct,
            "total": sec_total,
            "accuracy_pct": acc,
            "scaled_60": int(scaled_60),
            "mondai_breakdown": [mondai_map[k] for k in sorted(mondai_map.keys())],
        }

    col1 = round((earned_col["col1"] / max_col["col1"]) * 60) if max_col["col1"] > 0 else 0
    col2 = round((earned_col["col2"] / max_col["col2"]) * 60) if max_col["col2"] > 0 else 0
    col3 = round((earned_col["col3"] / max_col["col3"]) * 60) if max_col["col3"] > 0 else 0
    total_180 = int(col1 + col2 + col3)

    fail_reasons: list[str] = []
    if is_full_mock or (max_col["col1"] > 0 and max_col["col2"] > 0 and max_col["col3"] > 0):
        passed = col1 >= 19 and col2 >= 19 and col3 >= 19 and total_180 >= 95
        if not passed:
            if col1 < 19:
                fail_reasons.append(f"Điểm liệt Kiến thức ngôn ngữ (Từ vựng・Ngữ pháp): {col1}/60 (< 19 điểm liệt)")
            if col2 < 19:
                fail_reasons.append(f"Điểm liệt Đọc hiểu (Dokkai): {col2}/60 (< 19 điểm liệt)")
            if col3 < 19:
                fail_reasons.append(f"Điểm liệt Nghe hiểu (Choukai): {col3}/60 (< 19 điểm liệt)")
            if total_180 < 95:
                fail_reasons.append(f"Tổng điểm chưa đạt chuẩn đỗ JLPT N3: {total_180}/180 (< 95 điểm)")
    else:
        # Single-section or skill mock
        only_sec = next(iter(section_results.values()), None)
        sec_score = only_sec["scaled_60"] if only_sec else 0
        passed = sec_score >= 32
        if not passed:
            fail_reasons.append(f"Điểm quy đổi phần thi: {sec_score}/60 (cần đạt >= 32/60)")

    return {
        "is_full_mock": is_full_mock or (max_col["col1"] > 0 and max_col["col2"] > 0 and max_col["col3"] > 0),
        "col1_language": int(col1),
        "col2_reading": int(col2),
        "col3_listening": int(col3),
        "total_180": total_180,
        "total_correct": total_correct,
        "total_questions": total_questions,
        "accuracy_pct": round((total_correct / total_questions) * 100, 1) if total_questions > 0 else 0.0,
        "passed": passed,
        "fail_reasons": fail_reasons,
        "section_results": section_results,
        "wrong_question_ids": wrong_qids,
    }


def section_title_ja(code: str) -> str:
    return {
        "moji_goi": "文字・語彙",
        "bunpou_dokkai": "文法・読解",
        "choukai": "聴解",
    }.get(code, code)


def section_short_vi(code: str) -> str:
    return {
        "moji_goi": "Phần 1: Từ vựng · Kanji",
        "bunpou_dokkai": "Phần 2: Ngữ pháp · Đọc hiểu",
        "choukai": "Phần 3: Nghe hiểu",
    }.get(code, code)


def skill_label_vi(domain: str) -> str:
    return {
        "kanji": "Chữ Hán (Kanji)",
        "vocab": "Từ vựng",
        "grammar": "Ngữ pháp",
        "star_puzzle": "Ghép sao ★",
        "reading": "Đọc hiểu",
        "listening": "Nghe hiểu",
    }.get(domain, domain)


def get_mondai_banner(section_code: str, skill_domain: str, mondai_number: int) -> tuple[str, str]:
    """Return (Japanese Mondai header, Vietnamese instruction)."""
    m = int(mondai_number)
    if section_code == "choukai" or skill_domain == "listening":
        return {
            1: ("問題１　課題理解", "Nghe hiểu nhiệm vụ: Chọn hành động tiếp theo phù hợp nhất."),
            2: ("問題２　ポイント理解", "Nghe hiểu điểm chính: Đọc trước 4 đáp án và nắm bắt ý trọng tâm."),
            3: ("問題３　概要理解", "Nghe hiểu khái quát: Không có chữ gợi ý, nắm chủ đề và ý định người nói."),
            4: ("問題４　発話表現", "Biểu hiện phát ngôn: Quan sát tranh và chọn câu nói tự nhiên theo mũi tên."),
            5: ("問題５　即時応答", "Phản xạ nhanh: Nghe câu hỏi ngắn và chọn câu trả lời 1, 2, 3 phù hợp."),
        }.get(m, (f"問題{m}", "Nghe hiểu JLPT N3"))

    if section_code == "moji_goi" or skill_domain in ("kanji", "vocab"):
        return {
            1: ("問題１　漢字読み", "Chọn cách đọc Hiragana đúng cho từ Kanji được gạch chân."),
            2: ("問題２　表記", "Chọn chữ Kanji viết đúng cho từ được gạch chân."),
            3: ("問題３　文脈規定", "Chọn từ vựng phù hợp nhất để điền vào chỗ trống trong câu."),
            4: ("問題４　言い換え類義", "Chọn từ hoặc cụm từ có nghĩa gần nhất với phần gạch chân."),
            5: ("問題５　用法", "Chọn câu sử dụng từ vựng đã cho tự nhiên và chính xác nhất."),
        }.get(m, (f"問題{m}", "Từ vựng · Chữ Hán JLPT N3"))

    if skill_domain == "grammar" or (section_code == "bunpou_dokkai" and m <= 3):
        grammar_banners = {
            1: ("問題１　文の文法１（文法形式の判断）", "Chọn mẫu ngữ pháp hoặc trợ từ đúng nhất điền vào chỗ trống."),
            2: ("問題２　文の文法２（文の組み立て）", "Sắp xếp 4 mảnh câu vào vị trí trống và chọn mảnh ở vị trí dấu sao ★."),
            3: ("問題３　文章の文法", "Đọc đoạn văn và chọn ngữ pháp/liên từ phù hợp cho từng chỗ trống."),
        }
        if m in grammar_banners:
            return grammar_banners[m]

    return {
        4: ("問題４　内容理解（短文）", "Đọc hiểu đoạn văn ngắn và trả lời câu hỏi nội dung."),
        5: ("問題５　内容理解（中文）", "Đọc hiểu đoạn văn trung bình và nắm bắt luận điểm tác giả."),
        6: ("問題６　内容理解（長文）", "Đọc hiểu bài văn dài và phân tích chi tiết từng đoạn."),
        7: ("問題７　情報検索", "Tìm kiếm thông tin chính xác từ thông báo, bảng biểu."),
    }.get(m, (f"問題{m}", skill_label_vi(skill_domain)))
