"""Comprehensive end-to-end Red-Team & integration test suite for N3 Mazii Local."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

import backend.config as config_mod
import backend.database.db as db_mod
from backend.main import app
from backend.services.scoring import compute_three_column_scores

PROD_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "n3_exam_hub.db"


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


def _wrong_option(correct_option: int | None, num_options: int = 4) -> int:
    if correct_option is None:
        return 1
    return 1 if correct_option != 1 else (2 if num_options >= 2 else 1)


# ---------------------------------------------------------------------------
# 1. Deterministic 3-Column JLPT N3 Scoring
# ---------------------------------------------------------------------------
def test_scoring_col2_reading_cutoff_fails_despite_total_110() -> None:
    """Total 110/180 (col1=46, col2=18, col3=46) MUST fail because col2 < 19."""
    rows: list[dict[str, Any]] = []
    # Col 1: 60 questions weight=1.0 -> 46 correct => 46/60
    for i in range(60):
        rows.append(
            {
                "section_code": "moji_goi",
                "skill_domain": "vocab",
                "mondai_number": 3,
                "is_correct": 1 if i < 46 else 0,
            }
        )
    # Col 2: 30 questions M4 weight=2.0 (max=60.0) -> 9 correct (18.0) => 18/60
    for i in range(30):
        rows.append(
            {
                "section_code": "bunpou_dokkai",
                "skill_domain": "reading",
                "mondai_number": 4,
                "is_correct": 1 if i < 9 else 0,
            }
        )
    # Col 3: 30 questions M1 weight=2.0 (max=60.0) -> 23 correct (46.0) => 46/60
    for i in range(30):
        rows.append(
            {
                "section_code": "choukai",
                "skill_domain": "listening",
                "mondai_number": 1,
                "is_correct": 1 if i < 23 else 0,
            }
        )

    res = compute_three_column_scores(rows)
    assert res["col1_language"] == 46
    assert res["col2_reading"] == 18
    assert res["col3_listening"] == 46
    assert res["total"] == 110
    assert res["passed"] is False
    assert len(res["fail_reasons"]) == 1
    reason = res["fail_reasons"][0].lower()
    assert "đọc hiểu" in reason or "dokkai" in reason
    assert "điểm liệt" in reason
    assert "18/60" in reason


def test_scoring_bunpou_m1_m3_goes_to_col1_and_dokkai_to_col2(
    client: TestClient, temp_db_path: Path
) -> None:
    """Moji/Goi=100%, Bunpou M1-M3=0%, Dokkai M4-M7=100% -> Col2=60, Col1 drops."""
    # Pure function verification
    pure_rows = [
        {"section_code": "moji_goi", "skill_domain": "kanji", "mondai_number": 1, "is_correct": 1},
        {"section_code": "bunpou_dokkai", "skill_domain": "grammar", "mondai_number": 1, "is_correct": 0},
        {"section_code": "bunpou_dokkai", "skill_domain": "grammar", "mondai_number": 2, "is_correct": 0},
        {"section_code": "bunpou_dokkai", "skill_domain": "grammar", "mondai_number": 3, "is_correct": 0},
        {"section_code": "bunpou_dokkai", "skill_domain": "reading", "mondai_number": 4, "is_correct": 1},
        {"section_code": "bunpou_dokkai", "skill_domain": "reading", "mondai_number": 5, "is_correct": 1},
        {"section_code": "choukai", "skill_domain": "listening", "mondai_number": 1, "is_correct": 1},
    ]
    pure_res = compute_three_column_scores(pure_rows)
    assert pure_res["col2_reading"] == 60
    assert pure_res["col3_listening"] == 60
    assert pure_res["col1_language"] < 60

    # Full HTTP roundtrip on Full Mock #01 (exam_id=34)
    start_resp = client.post("/api/exams/start", json={"exam_id": 34, "strict_mode": True})
    assert start_resp.status_code == 200
    attempt_id = start_resp.json()["attempt_id"]

    conn = db_mod.get_conn(temp_db_path)
    try:
        q_rows = conn.execute(
            """
            SELECT q.id, s.section_code, q.skill_domain, q.mondai_number, q.correct_option, q.options_json
            FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE s.exam_id = 34 AND q.status = 'active'
            """
        ).fetchall()
    finally:
        conn.close()

    by_sec: dict[str, list[sqlite3.Row]] = {"moji_goi": [], "bunpou_dokkai": [], "choukai": []}
    for r in q_rows:
        by_sec[r["section_code"]].append(r)

    # 1. Moji/Goi: 100% correct
    r1 = client.post(
        f"/api/attempts/{attempt_id}/submit-section",
        json={
            "section_code": "moji_goi",
            "answers": [
                {"question_id": int(q["id"]), "selected_option": int(q["correct_option"])}
                for q in by_sec["moji_goi"]
            ],
        },
    )
    assert r1.status_code == 200
    assert r1.json()["section_result"]["scaled_score_60"] == 60
    assert r1.json()["final_jlpt_result"] is None

    # 2. Bunpou/Dokkai: M1-M3 = 0% (wrong), M4-M7 = 100% (correct)
    bd_answers = []
    for q in by_sec["bunpou_dokkai"]:
        c_opt = int(q["correct_option"])
        if int(q["mondai_number"]) in (1, 2, 3):
            sel = _wrong_option(c_opt, len(json.loads(q["options_json"])))
        else:
            sel = c_opt
        bd_answers.append({"question_id": int(q["id"]), "selected_option": sel})

    r2 = client.post(
        f"/api/attempts/{attempt_id}/submit-section",
        json={"section_code": "bunpou_dokkai", "answers": bd_answers},
    )
    assert r2.status_code == 200
    assert r2.json()["final_jlpt_result"] is None

    # 3. Choukai: 100% correct
    r3 = client.post(
        f"/api/attempts/{attempt_id}/submit-section",
        json={
            "section_code": "choukai",
            "answers": [
                {"question_id": int(q["id"]), "selected_option": int(q["correct_option"])}
                for q in by_sec["choukai"]
            ],
        },
    )
    assert r3.status_code == 200
    final_res = r3.json()["final_jlpt_result"]
    assert final_res is not None
    assert final_res["col2_reading"] == 60
    assert final_res["col3_listening"] == 60
    assert 0 < final_res["col1_language"] < 60
    assert final_res["total"] == final_res["col1_language"] + 60 + 60
    assert final_res["passed"] is True


def test_submit_section1_alone_returns_graded_and_no_final_result(
    client: TestClient, temp_db_path: Path
) -> None:
    """Submitting Section 1 (moji_goi) alone returns graded breakdown & explanations, final=None."""
    start_resp = client.post("/api/exams/start", json={"exam_id": 34, "strict_mode": False})
    assert start_resp.status_code == 200
    start_data = start_resp.json()
    attempt_id = start_data["attempt_id"]
    assert start_data["active_section_code"] == "moji_goi"

    # Submit partial/mixed answers for Section 1 only
    answers = []
    for idx, q in enumerate(start_data["questions"]):
        answers.append(
            {
                "question_id": q["id"],
                "selected_option": 1 if idx % 2 == 0 else 2,
                "is_flagged": idx == 0,
                "time_spent_sec": 12.5,
            }
        )

    sub_resp = client.post(
        f"/api/attempts/{attempt_id}/submit-section",
        json={"section_code": "moji_goi", "answers": answers},
    )
    assert sub_resp.status_code == 200
    body = sub_resp.json()
    assert body["final_jlpt_result"] is None
    assert body["next_section_code"] == "bunpou_dokkai"
    assert 0 <= body["section_result"]["scaled_score_60"] <= 60
    assert len(body["mondai_breakdown"]) >= 4
    assert len(body["graded_questions"]) == len(start_data["questions"])
    for gq in body["graded_questions"]:
        assert "explanation_vi" in gq and isinstance(gq["explanation_vi"], str)
        assert gq["correct_option"] in (1, 2, 3, 4)

    # Section 2 must still be unrevealed
    sec2_detail = client.get(f"/api/attempts/{attempt_id}?section_code=bunpou_dokkai")
    assert sec2_detail.status_code == 200
    for q in sec2_detail.json()["questions"]:
        assert "correct_option" not in q


def test_full_mock_3_sections_completion_and_dashboard(
    client: TestClient, temp_db_path: Path
) -> None:
    """Completing all 3 sections of a full_mock populates final_jlpt_result & dashboard."""
    start_resp = client.post("/api/exams/start", json={"exam_id": 35})
    assert start_resp.status_code == 200
    attempt_id = start_resp.json()["attempt_id"]

    conn = db_mod.get_conn(temp_db_path)
    try:
        q_rows = conn.execute(
            """
            SELECT q.id, s.section_code, q.correct_option
            FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE s.exam_id = 35 AND q.status = 'active'
            """
        ).fetchall()
    finally:
        conn.close()

    by_sec: dict[str, list[sqlite3.Row]] = {"moji_goi": [], "bunpou_dokkai": [], "choukai": []}
    for r in q_rows:
        by_sec[r["section_code"]].append(r)

    for sec in ("moji_goi", "bunpou_dokkai"):
        resp = client.post(
            f"/api/attempts/{attempt_id}/submit-section",
            json={
                "section_code": sec,
                "answers": [
                    {"question_id": int(q["id"]), "selected_option": int(q["correct_option"])}
                    for q in by_sec[sec]
                ],
            },
        )
        assert resp.status_code == 200
        assert resp.json()["final_jlpt_result"] is None

    final_resp = client.post(
        f"/api/attempts/{attempt_id}/submit-section",
        json={
            "section_code": "choukai",
            "answers": [
                {"question_id": int(q["id"]), "selected_option": int(q["correct_option"])}
                for q in by_sec["choukai"]
            ],
        },
    )
    assert final_resp.status_code == 200
    f_body = final_resp.json()
    assert f_body["next_section_code"] is None
    fr = f_body["final_jlpt_result"]
    assert fr is not None
    assert fr["col1_language"] == 60
    assert fr["col2_reading"] == 60
    assert fr["col3_listening"] == 60
    assert fr["total"] == 180
    assert fr["passed"] is True
    assert fr["fail_reasons"] == []

    dash = client.get("/api/dashboard/summary")
    assert dash.status_code == 200
    assert dash.json()["predicted_jlpt"]["basis_attempts"] == 1
    assert dash.json()["predicted_jlpt"]["total"] == 180


# ---------------------------------------------------------------------------
# 2. Choukai Mondai 4 & 5 3-Option Roundtrip
# ---------------------------------------------------------------------------
def test_choukai_mondai_4_5_three_option_roundtrip(client: TestClient) -> None:
    """Live Choukai M4/M5 hides option text & transcripts; submit reveals 3 full Japanese options."""
    start_resp = client.post(
        "/api/exams/start",
        json={"exam_id": 34, "section_code": "choukai", "strict_mode": False},
    )
    assert start_resp.status_code == 200
    data = start_resp.json()
    attempt_id = data["attempt_id"]

    for p in data["passages"]:
        assert p["content_furigana_html"] is None
        assert "transcript_ja" not in p
        assert "transcript_vi" not in p

    m45_questions = [q for q in data["questions"] if q["mondai_number"] in (4, 5)]
    assert len(m45_questions) > 0
    for q in m45_questions:
        assert len(q["options"]) == 3
        assert q["hide_option_text_in_exam"] is True
        assert q["options"] == ["1", "2", "3"]
        assert "correct_option" not in q
        assert q["stem_furigana_html"] is None

    sub_resp = client.post(
        f"/api/attempts/{attempt_id}/submit-section",
        json={
            "section_code": "choukai",
            "answers": [
                {"question_id": q["id"], "selected_option": 1} for q in data["questions"]
            ],
        },
    )
    assert sub_resp.status_code == 200
    sdata = sub_resp.json()

    revealed_passages = sdata["graded_passages"]
    assert any((p.get("transcript_ja") or "").strip() for p in revealed_passages)

    revealed_m45 = [q for q in sdata["graded_questions"] if q["mondai_number"] in (4, 5)]
    assert len(revealed_m45) == len(m45_questions)
    for gq in revealed_m45:
        assert len(gq["options"]) == 3
        assert gq["options"] != ["1", "2", "3"]
        assert gq["correct_option"] in (1, 2, 3)


# ---------------------------------------------------------------------------
# 3. Mazii Dictionary FTS5 & Morphological Lemmatizer
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "query,expected_bucket",
    [
        ("希望", "vocab"),
        ("nhật bản", "kanji"),
        ("nhat ban", "kanji"),
        ("hy vọng", "vocab"),
        ("kibou", "vocab"),
        ("に対して", "grammar"),
    ],
)
def test_mazii_dict_search_queries(
    client: TestClient, query: str, expected_bucket: str
) -> None:
    resp = client.get("/api/dict/search", params={"q": query})
    assert resp.status_code == 200
    data = resp.json()
    assert data["query"] == query
    assert len(data[expected_bucket]) > 0


def test_flashcards_fts_search_and_kanji_detail_and_lemmatizer(
    client: TestClient,
) -> None:
    # Regression test for FTS5 subquery in /api/flashcards?q=...
    fc_resp = client.get("/api/flashcards", params={"q": "希望", "limit": 10})
    assert fc_resp.status_code == 200
    fc_data = fc_resp.json()
    assert fc_data["total"] >= 1
    assert any(c["word_ja"] == "希望" for c in fc_data["cards"])

    # Kanji detail with KanjiVG svg_paths
    kd_resp = client.get("/api/dict/kanji/日")
    assert kd_resp.status_code == 200
    kd = kd_resp.json()
    assert kd["kanji"]["literal"] == "日"
    assert len(kd["kanji"]["svg_paths"]) >= 4
    assert len(kd["related_vocab"]) > 0

    # Morphological lemmatizer
    ana_resp = client.post(
        "/api/dict/analyze-selection",
        json={"text": "昨日ラーメンを食べました"},
    )
    assert ana_resp.status_code == 200
    ana = ana_resp.json()
    lemmas = {t["lemma"] for t in ana["tokens"]}
    assert "食べる" in lemmas
    vocab_words = {v["word_ja"] for v in ana["vocab_matches"]}
    assert "食べる" in vocab_words
    kanji_lits = {k["literal"]: k["svg_paths"] for k in ana["kanji_breakdown"]}
    for ch in ("昨", "日", "食"):
        assert ch in kanji_lits
        assert len(kanji_lits[ch]) > 0


# ---------------------------------------------------------------------------
# 4. HTTP 206 Partial Content Media Streaming & Traversal Protection
# ---------------------------------------------------------------------------
def test_media_http_206_range_streaming_and_traversal_block(
    client: TestClient, temp_db_path: Path
) -> None:
    conn = db_mod.get_conn(temp_db_path)
    try:
        q_audio = conn.execute(
            "SELECT audio_path FROM questions WHERE audio_path IS NOT NULL AND status = 'active' LIMIT 1"
        ).fetchone()[0]
        v_audio = conn.execute(
            "SELECT audio_path FROM vocab_cards WHERE audio_path IS NOT NULL LIMIT 1"
        ).fetchone()[0]
    finally:
        conn.close()

    assert q_audio.startswith("/media/audio/")
    assert v_audio.startswith("/media/anki/")

    for url in (q_audio, v_audio):
        resp = client.get(url, headers={"Range": "bytes=0-1023"})
        assert resp.status_code == 206
        assert resp.headers.get("accept-ranges") == "bytes"
        content_range = resp.headers.get("content-range", "")
        assert content_range.startswith("bytes 0-1023/")
        assert len(resp.content) == 1024

    # Path traversal protection (percent-encoded .. bypasses httpx client-side normalization)
    for bad_url in (
        "/media/audio/..%2f..%2fetc/passwd",
        "/media/audio/%2e%2e/%2e%2e/data/n3_exam_hub.db",
        "/media/audio/riki_drills/../../n3_exam_hub.db",
        "/media/anki/%2e%2e/secret.mp3",
    ):
        bad_resp = client.get(bad_url)
        assert bad_resp.status_code in (403, 404)


# ---------------------------------------------------------------------------
# 5. Speaking Evaluation Pipeline (faster-whisper + ffmpeg + mora diff)
# ---------------------------------------------------------------------------
def test_speaking_evaluate_real_mp3(client: TestClient, temp_db_path: Path) -> None:
    conn = db_mod.get_conn(temp_db_path)
    try:
        row = conn.execute(
            """
            SELECT q.id, q.audio_path, p.transcript_ja
            FROM questions q
            JOIN passages p ON p.id = q.passage_id
            WHERE q.audio_path IS NOT NULL AND q.status = 'active' AND p.transcript_ja != ''
            LIMIT 1
            """
        ).fetchone()
    finally:
        conn.close()

    assert row is not None
    rel = row["audio_path"].lstrip("/").split("/", 2)[2]
    mp3_file = config_mod.PROCESSED_AUDIO_DIR / rel
    assert mp3_file.is_file()

    with mp3_file.open("rb") as f:
        resp = client.post(
            "/api/speaking/evaluate",
            files={"audio": (mp3_file.name, f, "audio/mpeg")},
            data={
                "reference_ja": row["transcript_ja"],
                "prompt_type": "shadowing",
                "question_id": str(row["id"]),
            },
        )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["transcript_ja"].strip()) > 0
    assert len(body["transcript_kana"].strip()) > 0
    assert 0.0 <= body["mora_accuracy_pct"] <= 100.0
    assert body["speech_rate_mora_sec"] > 0
    assert len(body["engine_device"]) > 0
    assert len(body["mora_diff"]) > 0


# ---------------------------------------------------------------------------
# 6. Skill Drills (star_puzzle), Mistake SRS 0/3 -> 3/3, & Quarantine
# ---------------------------------------------------------------------------
def test_star_puzzle_drill_and_mistake_srs_graduation(
    client: TestClient, temp_db_path: Path
) -> None:
    drill_resp = client.post(
        "/api/drills/generate",
        json={"skill_domain": "star_puzzle", "limit": 3},
    )
    assert drill_resp.status_code == 200
    drill = drill_resp.json()
    assert drill["mode"] == "skill_drill"
    assert drill["section_code"] == "bunpou_dokkai"
    assert len(drill["questions"]) == 3
    for q in drill["questions"]:
        assert q["mondai_number"] == 2
        assert q["star_target_index"] in (1, 2, 3, 4)

    first_q = drill["questions"][0]
    qid = first_q["id"]

    conn = db_mod.get_conn(temp_db_path)
    try:
        correct_opt = int(
            conn.execute(
                "SELECT correct_option FROM questions WHERE id = ?", (qid,)
            ).fetchone()[0]
        )
    finally:
        conn.close()

    wrong_opt = _wrong_option(correct_opt, 4)
    sub = client.post(
        f"/api/attempts/{drill['attempt_id']}/submit-section",
        json={
            "section_code": "bunpou_dokkai",
            "answers": [{"question_id": qid, "selected_option": wrong_opt}],
        },
    )
    assert sub.status_code == 200

    # Appears in /api/mistakes/due with consecutive_correct == 0
    due = client.get("/api/mistakes/due").json()
    item = next((it for it in due["items"] if it["question_id"] == qid), None)
    assert item is not None
    assert item["consecutive_correct"] == 0
    assert item["graduated"] is False

    # Review 3x is_correct=True -> 1/3 -> 2/3 -> 3/3 graduated
    for step in (1, 2, 3):
        rev = client.post(f"/api/mistakes/{qid}/review", json={"is_correct": True})
        assert rev.status_code == 200
        rdata = rev.json()
        assert rdata["consecutive_correct"] == step
        assert rdata["graduated"] is (step == 3)

    # No longer due after graduation
    due_after = client.get("/api/mistakes/due").json()
    assert all(it["question_id"] != qid for it in due_after["items"])

    # Still visible when include_graduated=true
    all_items = client.get("/api/mistakes/due", params={"include_graduated": True}).json()
    grad_item = next((it for it in all_items["items"] if it["question_id"] == qid), None)
    assert grad_item is not None
    assert grad_item["graduated"] is True


def test_quarantine_validation_approve_and_delete(client: TestClient) -> None:
    q_list = client.get("/api/quarantine", params={"limit": 10}).json()
    assert q_list["total"] >= 2
    initial_total = q_list["total"]
    id_approve = q_list["items"][0]["id"]
    id_delete = q_list["items"][1]["id"]

    # Reject 2 options (422)
    bad_put = client.put(
        f"/api/quarantine/{id_approve}",
        json={
            "stem_ja": "テスト問題",
            "options": ["A", "B"],
            "correct_option": 1,
            "explanation_vi": "Test",
        },
    )
    assert bad_put.status_code == 422

    # Accept 4 options (200 -> status='active')
    good_put = client.put(
        f"/api/quarantine/{id_approve}",
        json={
            "stem_ja": "正しいテスト問題です。",
            "options": ["選択肢1", "選択肢2", "選択肢3", "選択肢4"],
            "correct_option": 2,
            "explanation_vi": "Giải thích chuẩn",
        },
    )
    assert good_put.status_code == 200
    assert good_put.json()["status"] == "active"
    assert good_put.json()["correct_option"] == 2

    after_approve = client.get("/api/quarantine", params={"limit": 10}).json()
    assert after_approve["total"] == initial_total - 1

    # Delete another quarantine item
    del_resp = client.delete(f"/api/quarantine/{id_delete}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    after_delete = client.get("/api/quarantine", params={"limit": 10}).json()
    assert after_delete["total"] == initial_total - 2
