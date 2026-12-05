"""Tests for official past JLPT N3 exam ingestion (ĐỀ THI), media integrity, and Mazii UI API extensions."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import backend.config as config_mod
import backend.database.db as db_mod
from backend.main import app

PROD_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "n3_exam_hub.db"


@pytest.fixture()
def temp_db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    dst = tmp_path / "n3_exam_hub_dethi_test.db"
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
    return TestClient(app)


def test_official_dethi_exams_ingested_and_packaged(client: TestClient) -> None:
    full_resp = client.get("/api/exams", params={"mock_category": "full_mock"})
    assert full_resp.status_code == 200
    full_exams = full_resp.json()["exams"]
    titles = [e["title"] for e in full_exams]

    # Original 5 full mocks + 4 official past JLPT N3 full mocks = 9
    assert len(full_exams) >= 9
    assert any("07/2016" in t for t in titles)
    assert any("12/2016" in t for t in titles)
    assert any("07/2017" in t for t in titles)
    assert any("07/2010" in t for t in titles)

    for ex in full_exams:
        assert ex["level"] == "N3"
        assert ex["is_official_format"] is True
        assert "best_passed" in ex
        assert "in_progress_attempt_id" in ex
        assert len(ex["sections"]) == 3
        assert ex["total_questions"] >= 90

    listen_resp = client.get("/api/exams", params={"mock_category": "listening_mock"})
    assert listen_resp.status_code == 200
    listen_exams = listen_resp.json()["exams"]
    listen_titles = [e["title"] for e in listen_exams]
    assert len(listen_exams) >= 9
    assert any("07/2018" in t for t in listen_titles)
    assert any("12/2021" in t for t in listen_titles)
    assert any("07/2023" in t for t in listen_titles)


def test_zero_broken_media_across_all_questions_and_passages(client: TestClient) -> None:
    conn = sqlite3.connect(str(PROD_DB_PATH))
    try:
        audio_paths = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT audio_path FROM questions WHERE audio_path IS NOT NULL AND audio_path != ''"
            ).fetchall()
        ]
        img_paths = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT image_path FROM questions WHERE image_path IS NOT NULL AND image_path != ''"
            ).fetchall()
        ]
        p_img_paths = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT media_image_path FROM passages WHERE media_image_path IS NOT NULL AND media_image_path != ''"
            ).fetchall()
        ]
    finally:
        conn.close()

    # Original 149 + 84 new official Choukai clips = 233 audio files
    assert len(audio_paths) >= 233
    # Original 25 + 18 official Choukai illustrations + 3 M7 notices
    assert len(set(img_paths) | set(p_img_paths)) >= 46

    # Spot check HTTP media streaming on newly added official assets
    official_audio = [p for p in audio_paths if "jlpt_20" in p]
    official_imgs = [p for p in (set(img_paths) | set(p_img_paths)) if "jlpt_20" in p]
    assert len(official_audio) == 84
    assert len(official_imgs) == 21

    for url in official_audio[:6]:
        r = client.get(url, headers={"Range": "bytes=0-1023"})
        assert r.status_code == 206, f"Failed audio range request for {url}"
        assert len(r.content) > 0

    for url in official_imgs:
        r = client.get(url)
        assert r.status_code == 200, f"Failed image request for {url}"
        assert r.content[:4] == b"\x89PNG"


def test_exam_summary_in_progress_and_best_passed(
    client: TestClient, temp_db_path: Path
) -> None:
    full_exams = client.get("/api/exams", params={"mock_category": "full_mock"}).json()["exams"]
    target = next(e for e in full_exams if "07/2016" in e["title"])
    eid = target["id"]
    assert target["attempt_status"] == "not_started"
    assert target["in_progress_attempt_id"] is None
    assert target["best_passed"] is None

    # Start -> should expose in_progress_attempt_id
    start = client.post("/api/exams/start", json={"exam_id": eid}).json()
    aid = start["attempt_id"]

    mid = next(
        e for e in client.get("/api/exams", params={"mock_category": "full_mock"}).json()["exams"]
        if e["id"] == eid
    )
    assert mid["attempt_status"] == "in_progress"
    assert mid["in_progress_attempt_id"] == aid
    assert mid["best_passed"] is None

    # Submit all 3 sections 100% correct -> best_passed=True, best_total_score_180=180
    for sec in target["sections"]:
        sec_code = sec["section_code"]
        detail = client.get(f"/api/attempts/{aid}", params={"section_code": sec_code}).json()
        qids = [q["id"] for q in detail["questions"]]
        conn = db_mod.get_conn(temp_db_path)
        try:
            ph = ",".join("?" for _ in qids)
            rows = conn.execute(
                f"SELECT id, correct_option FROM questions WHERE id IN ({ph})", qids
            ).fetchall()
        finally:
            conn.close()
        cmap = {int(r["id"]): int(r["correct_option"]) for r in rows}
        sub = client.post(
            f"/api/attempts/{aid}/submit-section",
            json={
                "section_code": sec_code,
                "answers": [{"question_id": qid, "selected_option": cmap[qid]} for qid in qids],
            },
        )
        assert sub.status_code == 200

    done = next(
        e for e in client.get("/api/exams", params={"mock_category": "full_mock"}).json()["exams"]
        if e["id"] == eid
    )
    assert done["attempt_status"] == "completed"
    assert done["in_progress_attempt_id"] is None
    assert done["best_passed"] is True
    assert done["best_total_score_180"] == 180


def test_flashcards_summary_and_mastery_filtering(client: TestClient) -> None:
    resp = client.get("/api/flashcards/summary")
    assert resp.status_code == 200
    body = resp.json()
    buckets = body["buckets"]
    assert body["total"] > 0
    assert (
        buckets["unlearned"] + buckets["fuzzy"] + buckets["familiar"] + buckets["mastered"]
        == body["total"]
    )
    cat_names = [c["name"] for c in body["categories"]]
    assert "Hán Việt" in cat_names
    assert "Katakana" in cat_names
    assert "Phó từ" in cat_names

    # Filter flashcards by mastery bucket
    for bucket_name in ("unlearned", "fuzzy", "familiar", "mastered"):
        f_resp = client.get("/api/flashcards", params={"mastery": bucket_name, "limit": 5})
        assert f_resp.status_code == 200
        f_body = f_resp.json()
        assert f_body["total"] == buckets[bucket_name]
        for card in f_body["cards"]:
            reps = card["srs_repetitions"]
            if bucket_name == "unlearned":
                assert reps == 0
            elif bucket_name == "fuzzy":
                assert reps == 1
            elif bucket_name == "familiar":
                assert reps == 2
            else:
                assert reps >= 3

    # Verify synced Anki_N3_BoSung supplementary cards and audio streaming
    bosung = client.get("/api/flashcards", params={"tag": "N3_BoSung", "limit": 10}).json()
    assert bosung["total"] >= 650
    with_audio = [c for c in bosung["cards"] if c["audio_url"]]
    assert len(with_audio) >= 1
    aud_resp = client.get(with_audio[0]["audio_url"], headers={"Range": "bytes=0-1023"})
    assert aud_resp.status_code == 206
    assert len(aud_resp.content) > 0


def test_official_dethi_zero_midword_newlines_and_clean_passages() -> None:
    scene_re = re.compile(r"^[（(][^）)]{1,20}[）)]$")
    speaker_re = re.compile(r"^[^。、？！?!「」()（）]{1,16}\s*[:：]?\s*「")
    dialogue_end_re = re.compile(r"[」』）)。？！?!]$")

    conn = sqlite3.connect(str(PROD_DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        q_rows = conn.execute(
            """
            SELECT q.id, q.stem_ja
            FROM questions q
            WHERE q.status = 'active' AND q.tags_json LIKE '%official_jlpt%'
            """
        ).fetchall()
        p_rows = conn.execute(
            """
            SELECT p.id, p.title, p.content_ja
            FROM passages p
            JOIN sections s ON s.id = p.section_id
            JOIN exams e ON e.id = s.exam_id
            WHERE e.title LIKE '%Chính thức%' AND p.content_ja IS NOT NULL AND TRIM(p.content_ja) != ''
            """
        ).fetchall()
    finally:
        conn.close()

    assert len(q_rows) >= 306
    all_stems = "\n".join(r["stem_ja"] or "" for r in q_rows)

    # Every newline inside an official stem must be an intentional scene/dialogue break
    bad_breaks: list[tuple[int, str, str]] = []
    for r in q_rows:
        stem = r["stem_ja"] or ""
        if "\n" not in stem:
            continue
        lines = stem.split("\n")
        for i in range(len(lines) - 1):
            prev_ln, next_ln = lines[i].strip(), lines[i + 1].strip()
            if not (
                scene_re.match(prev_ln)
                or (speaker_re.match(next_ln) and dialogue_end_re.search(prev_ln))
            ):
                bad_breaks.append((int(r["id"]), prev_ln[-15:], next_ln[:15]))
    assert bad_breaks == [], f"Found mid-word/mid-sentence newlines in official stems: {bad_breaks}"

    # Verify previously broken wraps are cleanly joined while dialogue breaks stay intact
    for expected in (
        "面白くなかった",
        "とてもうれしかったです",
        "行われるもので",
        "オレンジ色と答えた。",
        "買いに行ってしまった",
        "行っている案内",
        "歩いて登れるもので",
        "(服屋で)\n店員「",
        "(メールで)\n佐藤先輩",
    ):
        assert expected in all_stems, f"Expected clean phrase missing from official stems: {expected}"

    # Verify official passages have no split underline tags, leftover instruction tails, or mid-word wraps
    for p in p_rows:
        txt = p["content_ja"] or ""
        assert "</u><u>" not in txt, f"Split underline in passage #{p['id']}"
        assert not txt.startswith("なさい。"), f"Leftover instruction tail in passage #{p['id']}"
        assert "先\n生" not in txt, f"Mid-word wrap in passage #{p['id']}"

