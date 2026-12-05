"""Black-box acceptance & regression tests for DB repair, exam packaging, enrichment, and immediate drill feedback."""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

import backend.config as config_mod
import backend.database.db as db_mod
from backend.main import app

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
PROD_DB_PATH = DATA_DIR / "n3_exam_hub.db"
BACKUP_DB_PATH = DATA_DIR / "n3_exam_hub.backup.db"

# Punctuation/whitespace that must NEVER be trapped directly inside <u>...</u>
TRAPPED_START_RE = re.compile(r"<u>[、。，．・「」『』（）()\s….,]")
TRAPPED_END_RE = re.compile(r"[、。，．・「」『』（）()\s….,]</u>")
EMPTY_U_RE = re.compile(r"<u>\s*</u>")

# Un-decoded HTML entities or ASCII control chars
ENTITY_RE = re.compile(r"&(?:lt|gt|amp|nbsp|#\d+|#x[0-9a-fA-F]+);")
CTRL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# HTML tag whitelist & stack validator
HTML_TAG_RE = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b([^>]*)>")
ALLOWED_TAGS = {"u", "ruby", "rt", "b", "br"}
STACK_TAGS = {"u", "ruby", "rt", "b"}


def _find_tag_errors(text: str) -> list[str]:
    errors: list[str] = []
    stack: list[str] = []
    for m in HTML_TAG_RE.finditer(text):
        is_close = m.group(1) == "/"
        tag = m.group(2).lower()
        attrs = m.group(3).strip()
        if tag not in ALLOWED_TAGS:
            errors.append(f"non-whitelisted tag <{'/' if is_close else ''}{tag}>")
            continue
        if tag == "br":
            if is_close:
                errors.append("invalid closing </br>")
            elif attrs not in ("", "/"):
                errors.append(f"unexpected attributes on <br{m.group(3)}>")
            continue
        if is_close:
            if attrs:
                errors.append(f"unexpected attributes on </{tag}>")
            if not stack or stack[-1] != tag:
                errors.append(f"unbalanced closing </{tag}> (stack={stack})")
            else:
                stack.pop()
        else:
            if attrs:
                errors.append(f"unexpected attributes on <{tag}{m.group(3)}>")
            stack.append(tag)
    if stack:
        errors.append(f"unclosed tags {stack}")
    return errors


def _wrong_option(correct_option: int | None, num_options: int = 4) -> int:
    if correct_option is None:
        return 1
    return 1 if correct_option != 1 else (2 if num_options >= 2 else 1)


@pytest.fixture()
def temp_db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Create an isolated snapshot copy of production DB in tmp_path."""
    dst = tmp_path / "n3_exam_hub_test.db"
    src_conn = sqlite3.connect(str(PROD_DB_PATH))
    dst_conn = sqlite3.connect(str(dst))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    monkeypatch.setattr(config_mod, "DB_PATH", dst)
    monkeypatch.setattr(db_mod, "DB_PATH", dst)
    return dst


@pytest.fixture()
def client(temp_db_path: Path) -> TestClient:
    """FastAPI TestClient bound strictly to the isolated temporary DB."""
    return TestClient(app)


# ---------------------------------------------------------------------------
# 1. Backup & Read-Only Production DB Integrity Invariants
# ---------------------------------------------------------------------------
def test_backup_database_exists_and_nonempty() -> None:
    assert BACKUP_DB_PATH.is_file(), f"Missing backup DB at {BACKUP_DB_PATH}"
    assert BACKUP_DB_PATH.stat().st_size > 1_000_000


def test_db_clean_html_entities_punctuation_and_balanced_tags() -> None:
    conn = sqlite3.connect(str(PROD_DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        q_rows = conn.execute(
            "SELECT id, stem_ja, stem_furigana_html, options_json, explanation_vi FROM questions"
        ).fetchall()
        p_rows = conn.execute(
            "SELECT id, content_ja, content_furigana_html, transcript_ja FROM passages"
        ).fetchall()
    finally:
        conn.close()

    def _check_field(table: str, row_id: int, field: str, value: str, *, allow_br: bool) -> list[str]:
        issues: list[str] = []
        if not value:
            return issues
        if TRAPPED_START_RE.search(value) or TRAPPED_END_RE.search(value) or EMPTY_U_RE.search(value):
            issues.append(f"{table}#{row_id}.{field}: trapped/empty <u>")
        if ENTITY_RE.search(value):
            issues.append(f"{table}#{row_id}.{field}: un-decoded HTML entity")
        if CTRL_CHAR_RE.search(value):
            issues.append(f"{table}#{row_id}.{field}: ASCII control char")
        tag_errs = _find_tag_errors(value)
        if not allow_br and re.search(r"<br\b", value, re.IGNORECASE):
            tag_errs.append("unexpected <br> in plain field")
        if tag_errs:
            issues.append(f"{table}#{row_id}.{field}: {', '.join(tag_errs)}")
        return issues

    all_issues: list[str] = []
    for r in q_rows:
        qid = int(r["id"])
        all_issues.extend(_check_field("questions", qid, "stem_ja", r["stem_ja"] or "", allow_br=False))
        all_issues.extend(
            _check_field(
                "questions",
                qid,
                "stem_furigana_html",
                r["stem_furigana_html"] or "",
                allow_br=True,
            )
        )
        all_issues.extend(
            _check_field(
                "questions",
                qid,
                "explanation_vi",
                r["explanation_vi"] or "",
                allow_br=True,
            )
        )
        opts = json.loads(r["options_json"] or "[]")
        for idx, opt in enumerate(opts):
            all_issues.extend(
                _check_field("questions", qid, f"options_json[{idx}]", str(opt), allow_br=False)
            )

    for p in p_rows:
        pid = int(p["id"])
        all_issues.extend(_check_field("passages", pid, "content_ja", p["content_ja"] or "", allow_br=False))
        all_issues.extend(
            _check_field(
                "passages",
                pid,
                "content_furigana_html",
                p["content_furigana_html"] or "",
                allow_br=True,
            )
        )
        all_issues.extend(
            _check_field("passages", pid, "transcript_ja", p["transcript_ja"] or "", allow_br=False)
        )

    assert all_issues == [], f"Found {len(all_issues)} HTML/entity/punctuation violations: {all_issues[:10]}"


def test_grammar_mondai2_star_frames_and_reclassification() -> None:
    conn = sqlite3.connect(str(PROD_DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        m2_rows = conn.execute(
            """
            SELECT id, stem_ja, stem_furigana_html, star_target_index
            FROM questions
            WHERE status = 'active' AND skill_domain = 'grammar' AND mondai_number = 2
            """
        ).fetchall()
        exam18_rows = conn.execute(
            """
            SELECT q.id, q.skill_domain, q.mondai_number, s.section_code
            FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE q.id BETWEEN 1413 AND 1447
            ORDER BY q.id
            """
        ).fetchall()
        exam20_rows = conn.execute(
            "SELECT id, skill_domain, status FROM questions WHERE id BETWEEN 1690 AND 1705"
        ).fetchall()
        q821 = conn.execute("SELECT id, status FROM questions WHERE id = 821").fetchone()
    finally:
        conn.close()

    assert len(m2_rows) > 0
    for row in m2_rows:
        qid = int(row["id"])
        assert row["star_target_index"] in (1, 2, 3, 4), f"q#{qid} invalid star_target_index"
        stem_ja = row["stem_ja"] or ""
        assert "★" in stem_ja, f"q#{qid} stem_ja missing ★"
        assert stem_ja.count("＿＿") >= 3, f"q#{qid} stem_ja missing 3x ＿＿ blanks"
        assert "<u>★</u>" not in stem_ja
        furi = (row["stem_furigana_html"] or "").strip()
        if furi:
            assert "★" in furi, f"q#{qid} stem_furigana_html missing ★"
            assert furi.count("＿＿") >= 3, f"q#{qid} stem_furigana_html missing 3x ＿＿ blanks"
            assert "<u>★</u>" not in furi

    # Exam 18 reclassification checks
    assert len(exam18_rows) == 35
    for r in exam18_rows:
        assert r["section_code"] == "moji_goi"
        assert r["skill_domain"] in ("kanji", "vocab")

    # Exam 20 & Exam 9 quarantine checks
    assert len(exam20_rows) == 16
    for r in exam20_rows:
        assert r["skill_domain"] == "reading"
        assert r["status"] == "quarantine"
    assert q821 is not None and q821["status"] == "quarantine"


def test_long_reading_passages_have_paragraph_breaks() -> None:
    conn = sqlite3.connect(str(PROD_DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT DISTINCT p.id, p.content_ja
            FROM passages p
            JOIN questions q ON q.passage_id = p.id
            WHERE q.status = 'active'
              AND q.skill_domain = 'reading'
              AND LENGTH(TRIM(p.content_ja)) > 250
            """
        ).fetchall()
    finally:
        conn.close()

    assert len(rows) > 0
    dense = [int(r["id"]) for r in rows if "\n\n" not in (r["content_ja"] or "")]
    assert dense == [], f"Long reading passages missing paragraph breaks (\\n\\n): {dense}"


def test_active_questions_have_option_breakdown_and_enriched_explanation() -> None:
    conn = sqlite3.connect(str(PROD_DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT id, options_json, correct_option, option_breakdown_json, explanation_vi
            FROM questions
            WHERE status = 'active'
            """
        ).fetchall()
    finally:
        conn.close()

    assert len(rows) > 3000
    for r in rows:
        qid = int(r["id"])
        opts = json.loads(r["options_json"] or "[]")
        assert len(opts) in (3, 4), f"q#{qid} unexpected options count"
        breakdown = json.loads(r["option_breakdown_json"] or "[]")
        assert isinstance(breakdown, list) and len(breakdown) == len(opts), (
            f"q#{qid} option_breakdown_json length mismatch"
        )
        for idx, item in enumerate(breakdown, start=1):
            assert item["option_number"] == idx
            for key in ("text", "reading_kana", "han_viet", "meaning_vi", "is_correct"):
                assert key in item, f"q#{qid} option_breakdown[{idx}] missing {key}"
        if r["correct_option"] in (1, 2, 3, 4):
            correct_items = [it for it in breakdown if it["is_correct"]]
            assert len(correct_items) == 1
            assert correct_items[0]["option_number"] == int(r["correct_option"])
        assert (r["explanation_vi"] or "").strip() != "", f"q#{qid} empty explanation_vi"


def test_enrichment_quality_and_spot_checks() -> None:
    latin_or_vi_re = re.compile(r"[a-zA-ZÀ-ỹ]{2,}")
    conn = sqlite3.connect(str(PROD_DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT id, option_breakdown_json, explanation_vi
            FROM questions
            WHERE status = 'active'
            """
        ).fetchall()
    finally:
        conn.close()

    by_id: dict[int, list[dict[str, Any]]] = {}
    bad_hv_or_exp: list[int] = []
    bad_kana: list[tuple[int, int, str]] = []

    for r in rows:
        qid = int(r["id"])
        exp = r["explanation_vi"] or ""
        if "Hiragana ThuanNhat" in exp or "Katakana" in exp:
            bad_hv_or_exp.append(qid)
        breakdown = json.loads(r["option_breakdown_json"] or "[]")
        by_id[qid] = breakdown
        for idx, item in enumerate(breakdown, start=1):
            hv = item.get("han_viet") or ""
            rk = item.get("reading_kana") or ""
            if "Hiragana ThuanNhat" in hv or "Katakana" in hv:
                bad_hv_or_exp.append(qid)
            if latin_or_vi_re.search(rk):
                bad_kana.append((qid, idx, rk))

    assert bad_hv_or_exp == [], f"Found bogus Hiragana ThuanNhat/Katakana labels: {bad_hv_or_exp[:10]}"
    assert bad_kana == [], f"Found Latin/Vietnamese prose in reading_kana: {bad_kana[:10]}"

    # Spot check id=27 ("おろす" must NOT inherit "Dấn Xuý" from "引き出す")
    q27_orosu = next((it for it in by_id[27] if "おろす" in it["text"]), None)
    assert q27_orosu is not None
    assert "Dấn Xuý" not in (q27_orosu.get("han_viet") or "")

    # Spot check id=26 ("とても込んでいた" / "とても空いていた" must NOT share generic "Rất, lắm")
    q26_meanings = [
        (it["text"], (it.get("meaning_vi") or "").strip())
        for it in by_id[26]
        if "とても" in it["text"]
    ]
    assert len(q26_meanings) >= 2
    for opt_text, meaning in q26_meanings:
        assert meaning != "Rất, lắm", f"id=26 option {opt_text} collapsed to generic adverb meaning"

    # Spot check id=54 ("太っていた" must NOT be falsely labeled as "Ngữ pháp って~")
    q54_futotte = next((it for it in by_id[54] if "太っていた" in it["text"]), None)
    assert q54_futotte is not None
    assert "Ngữ pháp って" not in (q54_futotte.get("meaning_vi") or "")


def test_misclassification_and_spillover_regression() -> None:
    kana_only_re = re.compile(r"^[\u3040-\u309f\u30a0-\u30ffー]+$")
    kanji_re = re.compile(r"[\u4e00-\u9faf]")
    underline_re = re.compile(r"<u>(.*?)</u>")
    spillover_opt_re = re.compile(r"\n|配\s*点|問<u>題</u>|(?:^|\s)問題\s*(?:[1-7１-７IVXⅠ-Ⅶ\[【]|$)")

    conn = sqlite3.connect(str(PROD_DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        exam20_vocab = conn.execute(
            "SELECT id, skill_domain, mondai_number FROM questions WHERE id BETWEEN 1658 AND 1666 ORDER BY id"
        ).fetchall()
        exam11_m2 = conn.execute(
            """
            SELECT id, skill_domain, mondai_number, star_target_index, stem_ja
            FROM questions
            WHERE id BETWEEN 942 AND 946
            ORDER BY id
            """
        ).fetchall()
        grammar_non_m2_stars = conn.execute(
            """
            SELECT id
            FROM questions
            WHERE status = 'active'
              AND skill_domain = 'grammar'
              AND mondai_number != 2
              AND (stem_ja LIKE '%★%' OR stem_ja LIKE '%☆%'
                   OR stem_furigana_html LIKE '%★%' OR stem_furigana_html LIKE '%☆%')
            """
        ).fetchall()
        active_rows = conn.execute(
            "SELECT id, skill_domain, mondai_number, stem_ja, options_json FROM questions WHERE status = 'active'"
        ).fetchall()
        exam25_write_kanji = conn.execute(
            """
            SELECT id, skill_domain, mondai_number, stem_ja, options_json
            FROM questions
            WHERE status = 'active' AND id BETWEEN 1862 AND 2061
            ORDER BY id
            """
        ).fetchall()
        rows_564_568 = conn.execute(
            "SELECT id, skill_domain, mondai_number FROM questions WHERE id BETWEEN 564 AND 568 ORDER BY id"
        ).fetchall()
        rows_fixed_u = conn.execute(
            "SELECT id, status, skill_domain, mondai_number, stem_ja FROM questions WHERE id IN (971, 1047, 1261, 1927)"
        ).fetchall()
        q229 = conn.execute(
            "SELECT id, option_breakdown_json, explanation_vi FROM questions WHERE id = 229"
        ).fetchone()
        quarantined_pair = conn.execute(
            "SELECT id, status FROM questions WHERE id IN (1579, 1632) ORDER BY id"
        ).fetchall()
    finally:
        conn.close()

    # Exam 20 vocab M4 (1658-1661) and M5 (1662-1666)
    assert len(exam20_vocab) == 9
    for r in exam20_vocab:
        qid = int(r["id"])
        assert r["skill_domain"] == "vocab"
        expected_mondai = 4 if 1658 <= qid <= 1661 else 5
        assert int(r["mondai_number"]) == expected_mondai

    # Exam 11 M2 (942-946)
    assert len(exam11_m2) == 5
    for r in exam11_m2:
        assert r["skill_domain"] == "grammar"
        assert int(r["mondai_number"]) == 2
        assert r["star_target_index"] in (1, 2, 3, 4)
        assert "★" in (r["stem_ja"] or "")
        assert (r["stem_ja"] or "").count("＿＿") >= 3

    # 0 active grammar questions outside mondai_number=2 contain ★ or ☆
    assert grammar_non_m2_stars == []

    # 0 active questions contain spillover/newline in options_json,
    # 0 kanji M1 lack <u>...</u> or have write-kanji options,
    # 0 kanji M2 have pure-kana options.
    spillover_ids: list[int] = []
    kanji_m1_write_ids: list[int] = []
    kanji_m1_missing_u: list[int] = []
    kanji_m2_kana_opts: list[int] = []
    for r in active_rows:
        qid = int(r["id"])
        opts = [str(o) for o in json.loads(r["options_json"] or "[]")]
        if any(spillover_opt_re.search(o) for o in opts):
            spillover_ids.append(qid)
        if r["skill_domain"] == "kanji" and int(r["mondai_number"]) == 1:
            u_match = underline_re.search(r["stem_ja"] or "")
            if not u_match:
                kanji_m1_missing_u.append(qid)
            else:
                focus = u_match.group(1).strip()
                if kana_only_re.match(focus) and all(kanji_re.search(o) for o in opts):
                    kanji_m1_write_ids.append(qid)
        if r["skill_domain"] == "kanji" and int(r["mondai_number"]) == 2:
            cleaned_opts = [re.sub(r"</?u>", "", o).strip() for o in opts]
            if cleaned_opts and all(kana_only_re.match(o) for o in cleaned_opts):
                kanji_m2_kana_opts.append(qid)

    assert spillover_ids == [], f"Spillover or newline in options_json: {spillover_ids}"
    assert kanji_m1_write_ids == [], f"Kanji M1 contains write-kanji items: {kanji_m1_write_ids}"
    assert kanji_m1_missing_u == [], f"Kanji M1 missing <u>...</u>: {kanji_m1_missing_u}"
    assert kanji_m2_kana_opts == [], f"Kanji M2 has pure-kana options: {kanji_m2_kana_opts}"

    # 564-568 are kanji M1; 971, 1047, 1261, 1927 have <u>...</u>
    assert len(rows_564_568) == 5
    for r in rows_564_568:
        assert r["skill_domain"] == "kanji" and int(r["mondai_number"]) == 1
    assert len(rows_fixed_u) == 4
    for r in rows_fixed_u:
        assert underline_re.search(r["stem_ja"] or "") is not None

    # id=229 has zero 配点 / Phối Điểm artifacts; 1579 and 1632 are quarantined
    assert q229 is not None
    for field_val in (q229["option_breakdown_json"] or "", q229["explanation_vi"] or ""):
        assert "配点" not in field_val
        assert "Phối Điểm" not in field_val
    assert len(quarantined_pair) == 2
    for r in quarantined_pair:
        assert r["status"] == "quarantine"

    # Exam 25 (1862..2061) write-kanji items are mondai_number=2
    exam25_write_found = 0
    for r in exam25_write_kanji:
        opts = [str(o) for o in json.loads(r["options_json"] or "[]")]
        u_match = underline_re.search(r["stem_ja"] or "")
        if u_match and kana_only_re.match(u_match.group(1).strip()) and all(kanji_re.search(o) for o in opts):
            exam25_write_found += 1
            assert r["skill_domain"] == "kanji"
            assert int(r["mondai_number"]) == 2
    assert exam25_write_found > 0


# ---------------------------------------------------------------------------
# 2. Packaged Exam Categories, Status Persistence & No-Leak Contracts
# ---------------------------------------------------------------------------
def test_packaged_exam_categories_and_filtering(client: TestClient) -> None:
    all_resp = client.get("/api/exams")
    assert all_resp.status_code == 200
    exams = all_resp.json()["exams"]

    by_cat: dict[str, list[dict[str, Any]]] = {}
    for ex in exams:
        cat = ex.get("mock_category", "")
        by_cat.setdefault(cat, []).append(ex)

    assert len(by_cat.get("full_mock", [])) >= 4
    assert len(by_cat.get("moji_goi_mock", [])) == 24
    assert len(by_cat.get("kanji_mock", [])) >= 15
    assert len(by_cat.get("vocab_mock", [])) >= 15
    assert len(by_cat.get("grammar_mock", [])) >= 15
    assert len(by_cat.get("reading_mock", [])) >= 15
    assert len(by_cat.get("bunpou_dokkai_mock", [])) >= 15
    assert len(by_cat.get("listening_mock", [])) >= 6

    expected_categories = (
        "full_mock",
        "moji_goi_mock",
        "kanji_mock",
        "vocab_mock",
        "grammar_mock",
        "reading_mock",
        "bunpou_dokkai_mock",
        "listening_mock",
    )
    for cat in expected_categories:
        cat_resp = client.get("/api/exams", params={"mock_category": cat})
        assert cat_resp.status_code == 200
        cat_exams = cat_resp.json()["exams"]
        assert len(cat_exams) == len(by_cat[cat])
        for item in cat_exams:
            assert item["mock_category"] == cat
            if item["id"] > 37:
                assert item["attempt_status"] == "not_started"
            else:
                assert item["attempt_status"] in ("not_started", "in_progress", "completed")
            assert item["total_questions"] > 0


def test_packaged_skill_mock_lifecycle_best_score_and_no_leak(
    client: TestClient, temp_db_path: Path
) -> None:
    kanji_exams = client.get("/api/exams", params={"mock_category": "kanji_mock"}).json()["exams"]
    target_exam = kanji_exams[0]
    exam_id = target_exam["id"]
    sec_code = target_exam["sections"][0]["section_code"]

    # 1. Start exam: MUST NOT leak answers/explanations/option_breakdown/furigana
    start1 = client.post("/api/exams/start", json={"exam_id": exam_id})
    assert start1.status_code == 200
    s1 = start1.json()
    assert len(s1["questions"]) == target_exam["total_questions"]
    for q in s1["questions"]:
        assert "correct_option" not in q
        assert "explanation_vi" not in q
        assert "option_breakdown" not in q
        assert q.get("stem_furigana_html") is None

    # Verify in_progress status before submission
    mid_list = client.get("/api/exams", params={"mock_category": "kanji_mock"}).json()["exams"]
    mid_item = next(e for e in mid_list if e["id"] == exam_id)
    assert mid_item["attempt_status"] == "in_progress"

    # Lookup canonical answers in temp DB to submit 100% score
    q_ids = [q["id"] for q in s1["questions"]]
    conn = db_mod.get_conn(temp_db_path)
    try:
        placeholders = ",".join("?" for _ in q_ids)
        ans_rows = conn.execute(
            f"SELECT id, correct_option, options_json FROM questions WHERE id IN ({placeholders})",
            q_ids,
        ).fetchall()
    finally:
        conn.close()
    correct_map = {int(r["id"]): int(r["correct_option"]) for r in ans_rows}
    wrong_map = {
        int(r["id"]): _wrong_option(int(r["correct_option"]), len(json.loads(r["options_json"])))
        for r in ans_rows
    }

    # 2. Submit 100% correct
    sub1 = client.post(
        f"/api/attempts/{s1['attempt_id']}/submit-section",
        json={
            "section_code": sec_code,
            "answers": [
                {"question_id": qid, "selected_option": correct_map[qid]} for qid in q_ids
            ],
        },
    )
    assert sub1.status_code == 200
    sub1_body = sub1.json()
    assert sub1_body["section_result"]["scaled_score_60"] == 60
    for gq in sub1_body["graded_questions"]:
        assert len(gq["option_breakdown"]) in (3, 4)
        assert gq["explanation_vi"].strip() != ""

    # Verify completed status & best_scaled_score_60 persisted
    done_list = client.get("/api/exams", params={"mock_category": "kanji_mock"}).json()["exams"]
    done_item = next(e for e in done_list if e["id"] == exam_id)
    assert done_item["attempt_status"] == "completed"
    assert done_item["best_scaled_score_60"] == 60
    assert done_item["best_correct_count"] == len(q_ids)
    assert done_item["best_total_count"] == len(q_ids)

    # 3. Start retake -> status MUST stay 'completed' (never regress to 'in_progress')
    start2 = client.post("/api/exams/start", json={"exam_id": exam_id})
    assert start2.status_code == 200
    retake_list = client.get("/api/exams", params={"mock_category": "kanji_mock"}).json()["exams"]
    retake_item = next(e for e in retake_list if e["id"] == exam_id)
    assert retake_item["attempt_status"] == "completed"

    # 4. Submit retake with 0% -> best score & accuracy MUST stay from winning row (60, 20/20)
    sub2 = client.post(
        f"/api/attempts/{start2.json()['attempt_id']}/submit-section",
        json={
            "section_code": sec_code,
            "answers": [
                {"question_id": qid, "selected_option": wrong_map[qid]} for qid in q_ids
            ],
        },
    )
    assert sub2.status_code == 200
    assert sub2.json()["section_result"]["scaled_score_60"] == 0

    after_retake_list = client.get("/api/exams", params={"mock_category": "kanji_mock"}).json()["exams"]
    after_retake_item = next(e for e in after_retake_list if e["id"] == exam_id)
    assert after_retake_item["attempt_status"] == "completed"
    assert after_retake_item["best_scaled_score_60"] == 60
    assert after_retake_item["best_correct_count"] == len(q_ids)
    assert after_retake_item["best_total_count"] == len(q_ids)


def test_full_mock_packaged_via_join_table_and_best_total_180(
    client: TestClient, temp_db_path: Path
) -> None:
    full_mocks = client.get("/api/exams", params={"mock_category": "full_mock"}).json()["exams"]
    assert len(full_mocks) >= 5
    # Pick the newest full mock (Full Mock #05 packaged via exam_section_questions)
    target = full_mocks[-1]
    exam_id = target["id"]

    start_resp = client.post("/api/exams/start", json={"exam_id": exam_id})
    assert start_resp.status_code == 200
    attempt_id = start_resp.json()["attempt_id"]

    for sec in target["sections"]:
        sec_code = sec["section_code"]
        detail = client.get(f"/api/attempts/{attempt_id}", params={"section_code": sec_code}).json()
        q_ids = [q["id"] for q in detail["questions"]]
        assert len(q_ids) == sec["question_count"] > 0

        conn = db_mod.get_conn(temp_db_path)
        try:
            placeholders = ",".join("?" for _ in q_ids)
            c_rows = conn.execute(
                f"SELECT id, correct_option FROM questions WHERE id IN ({placeholders})",
                q_ids,
            ).fetchall()
        finally:
            conn.close()
        cmap = {int(r["id"]): int(r["correct_option"]) for r in c_rows}

        sub = client.post(
            f"/api/attempts/{attempt_id}/submit-section",
            json={
                "section_code": sec_code,
                "answers": [{"question_id": qid, "selected_option": cmap[qid]} for qid in q_ids],
            },
        )
        assert sub.status_code == 200

    updated_full = client.get("/api/exams", params={"mock_category": "full_mock"}).json()["exams"]
    completed = next(e for e in updated_full if e["id"] == exam_id)
    assert completed["attempt_status"] == "completed"
    assert completed["best_total_score_180"] == 180


# ---------------------------------------------------------------------------
# 3. Drill Immediate Check-Answer & No-Leak Guard
# ---------------------------------------------------------------------------
def test_drill_generate_no_leak_and_immediate_check_answer_with_srs(
    client: TestClient, temp_db_path: Path
) -> None:
    gen_resp = client.post(
        "/api/drills/generate",
        json={
            "skill_domain": "kanji",
            "mondai_numbers": [1],
            "limit": 3,
            "immediate_feedback": True,
        },
    )
    assert gen_resp.status_code == 200
    drill = gen_resp.json()
    attempt_id = drill["attempt_id"]
    questions = drill["questions"]
    assert len(questions) == 3

    # Verify generate does NOT leak answers/explanations/option_breakdown
    for q in questions:
        assert "correct_option" not in q
        assert "explanation_vi" not in q
        assert "option_breakdown" not in q
        assert q.get("stem_furigana_html") is None

    q_wrong = questions[0]["id"]
    q_right = questions[1]["id"]
    q_unanswered = questions[2]["id"]

    conn = db_mod.get_conn(temp_db_path)
    try:
        rows = conn.execute(
            "SELECT id, correct_option, options_json FROM questions WHERE id IN (?, ?)",
            (q_wrong, q_right),
        ).fetchall()
    finally:
        conn.close()
    by_id = {int(r["id"]): r for r in rows}
    wrong_choice = _wrong_option(
        int(by_id[q_wrong]["correct_option"]),
        len(json.loads(by_id[q_wrong]["options_json"])),
    )
    right_choice = int(by_id[q_right]["correct_option"])

    # Wrong answer check -> is_correct=False, reveals breakdown + explanation, enrolls in mistake_srs
    chk_wrong = client.post(
        "/api/drills/check-answer",
        json={
            "attempt_id": attempt_id,
            "question_id": q_wrong,
            "selected_option": wrong_choice,
        },
    )
    assert chk_wrong.status_code == 200
    wbody = chk_wrong.json()
    assert wbody["attempt_id"] == attempt_id
    assert wbody["is_correct"] is False
    wgq = wbody["graded_question"]
    assert wgq["id"] == q_wrong
    assert wgq["correct_option"] == int(by_id[q_wrong]["correct_option"])
    assert wgq["selected_option"] == wrong_choice
    assert len(wgq["option_breakdown"]) in (3, 4)
    assert wgq["explanation_vi"].strip() != ""

    due = client.get("/api/mistakes/due").json()
    assert any(it["question_id"] == q_wrong for it in due["items"])

    # Right answer check -> is_correct=True, reveals breakdown + explanation
    chk_right = client.post(
        "/api/drills/check-answer",
        json={
            "attempt_id": attempt_id,
            "question_id": q_right,
            "selected_option": right_choice,
        },
    )
    assert chk_right.status_code == 200
    rbody = chk_right.json()
    assert rbody["is_correct"] is True
    assert rbody["graded_question"]["id"] == q_right
    assert len(rbody["graded_question"]["option_breakdown"]) in (3, 4)
    assert rbody["graded_question"]["explanation_vi"].strip() != ""

    # Unsubmitted attempt detail must still NOT leak answers for unchecked questions
    attempt_detail = client.get(f"/api/attempts/{attempt_id}").json()
    unanswered_q = next(q for q in attempt_detail["questions"] if q["id"] == q_unanswered)
    assert "correct_option" not in unanswered_q
    assert "option_breakdown" not in unanswered_q

    # Error handling: nonexistent attempt or question not in drill
    assert (
        client.post(
            "/api/drills/check-answer",
            json={"attempt_id": 9999999, "question_id": q_wrong, "selected_option": 1},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/drills/check-answer",
            json={"attempt_id": attempt_id, "question_id": 9999999, "selected_option": 1},
        ).status_code
        == 404
    )
