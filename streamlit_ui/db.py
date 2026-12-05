"""Portable SQLite data access & session/local progress persistence for Streamlit Cloud & local."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

import streamlit as st

# Portable repo-relative paths (zero hardcoded OS-specific paths)
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = PROJECT_ROOT / "data"
DB_PATH: Path = DATA_DIR / "n3_exam_hub.db"
PROCESSED_AUDIO_DIR: Path = DATA_DIR / "processed_audio"
PROCESSED_IMAGES_DIR: Path = DATA_DIR / "processed_media" / "images"
LOCAL_STATE_PATH: Path = DATA_DIR / ".streamlit_user_state.json"

_KANJI_RE = re.compile(r"[\u4e00-\u9fff々]")
_HAS_JP_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
_FTS_STRIP_RE = re.compile(r"[\"'*():^+\-/\\.,?!;~〜～・\[\]{}<>「」『』（）=]+")
_FTS_RESERVED = {"AND", "OR", "NOT", "NEAR"}


def get_db_connection() -> sqlite3.Connection:
    """Open a thread-safe SQLite connection supporting writable and read-only WAL cloud mounts."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Không tìm thấy cơ sở dữ liệu JLPT N3 tại: {DB_PATH.as_posix()}"
        )
    # 1. Standard connection (writable local / ephemeral container)
    try:
        conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("SELECT 1").fetchone()
        return conn
    except sqlite3.OperationalError:
        pass

    # 2. Read-only URI connection
    try:
        uri_ro = f"file:{DB_PATH.as_posix()}?mode=ro"
        conn = sqlite3.connect(uri_ro, uri=True, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("SELECT 1").fetchone()
        return conn
    except sqlite3.OperationalError:
        pass

    # 3. Immutable read-only URI fallback (handles WAL-mode SQLite DB on strictly read-only mounts)
    uri_imm = f"file:{DB_PATH.as_posix()}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri_imm, uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("SELECT 1").fetchone()
    return conn


@st.cache_resource(show_spinner=False)
def get_cached_conn() -> sqlite3.Connection:
    """Return a cached SQLite connection for fast queries across reruns."""
    return get_db_connection()


def parse_json_list(raw: Any) -> list[Any]:
    if isinstance(raw, list):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, list) else []
        except Exception:
            return []
    return []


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


def strip_vi_accents(text: str) -> str:
    """Strip Vietnamese diacritics including đ/Đ -> d/D for ASCII matching."""
    if not text:
        return ""
    s = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def build_fts_query(raw_query: str, *, use_prefix: bool = True) -> Optional[str]:
    """Sanitize any user query into a syntax-error-proof SQLite FTS5 MATCH string."""
    normalized = raw_query.replace("đ", "d").replace("Đ", "D")
    cleaned = _FTS_STRIP_RE.sub(" ", normalized).strip()
    if not cleaned:
        return None

    tokens = [t for t in cleaned.split() if t]
    if not tokens:
        return None

    parts: list[str] = []
    for tok in tokens:
        safe = tok.replace('"', "")
        if not safe:
            continue
        if safe.upper() in _FTS_RESERVED and len(tokens) == 1:
            parts.append(f'"{safe}"')
        elif use_prefix:
            parts.append(f'"{safe}"*')
        else:
            parts.append(f'"{safe}"')

    return " ".join(parts) if parts else None


# ---------------------------------------------------------------------------
# Safe Local + Session State Persistence (never breaks read-only Cloud DB)
# ---------------------------------------------------------------------------

def _default_user_state() -> dict[str, Any]:
    return {
        "vocab_srs": {},       # str(card_id) -> {repetitions, interval_days, ease_factor, next_review_at}
        "saved_vocab": {},     # str(card_id) -> bool
        "session_attempts": [],  # list of completed exam/drill summaries
        "session_mistakes": {},  # str(question_id) -> {mistake_count, consecutive_correct, graduated, last_wrong_at}
    }


def _load_local_state_file() -> dict[str, Any]:
    base = _default_user_state()
    if LOCAL_STATE_PATH.is_file():
        try:
            loaded = json.loads(LOCAL_STATE_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for k in base:
                    if k in loaded and type(loaded[k]) is type(base[k]):
                        base[k] = loaded[k]
        except Exception:
            pass
    return base


def _persist_local_state_file(state: dict[str, Any]) -> None:
    """Best-effort write to local JSON state; silently stays in session_state on read-only Cloud."""
    try:
        LOCAL_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        LOCAL_STATE_PATH.write_text(
            json.dumps(state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        # Read-only or ephemeral filesystem on Streamlit Cloud — safely rely on session_state
        pass


def init_user_state() -> dict[str, Any]:
    """Ensure user progress state exists in st.session_state."""
    if "user_progress" not in st.session_state:
        st.session_state["user_progress"] = _load_local_state_file()
    return st.session_state["user_progress"]


def persist_user_state() -> None:
    state = init_user_state()
    _persist_local_state_file(state)


def utc_now_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def utc_plus_days_str(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")


def apply_flashcard_rating(card_id: int, quality: int, current_reps: int = 0, current_interval: int = 0, current_ef: float = 2.5) -> dict[str, Any]:
    """Apply SM-2 update to a flashcard and store in session_state (+ best-effort local file)."""
    state = init_user_state()
    prev = state["vocab_srs"].get(str(card_id))
    reps = int(prev["srs_repetitions"]) if prev else int(current_reps or 0)
    interval = int(prev["srs_interval_days"]) if prev else int(current_interval or 0)
    ef = float(prev["srs_ease_factor"]) if prev else float(current_ef or 2.5)

    q = max(0, min(5, int(quality)))
    ef = max(1.3, round(ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)), 4))

    if q < 3:
        reps = 0
        interval = 1
    elif q == 3:
        # "Lơ mơ" -> bucket 1
        reps = 1
        interval = 1
    else:
        if reps == 0:
            interval = 1
            reps = 2 if q >= 5 else 1
        elif reps == 1:
            interval = 6
            reps = 2
        else:
            interval = max(1, round(interval * ef))
            reps += 1

    updated = {
        "srs_repetitions": reps,
        "srs_interval_days": interval,
        "srs_ease_factor": ef,
        "srs_next_review_at": utc_plus_days_str(interval),
    }
    state["vocab_srs"][str(card_id)] = updated
    persist_user_state()
    return updated


def toggle_saved_vocab(card_id: int, current_saved: bool) -> bool:
    state = init_user_state()
    new_val = not bool(current_saved)
    state["saved_vocab"][str(card_id)] = new_val
    persist_user_state()
    return new_val


def record_session_mistakes(question_ids: list[int]) -> None:
    if not question_ids:
        return
    state = init_user_state()
    now = utc_now_str()
    for qid in question_ids:
        k = str(int(qid))
        existing = state["session_mistakes"].get(k)
        if existing:
            existing["mistake_count"] = int(existing.get("mistake_count", 1)) + 1
            existing["consecutive_correct"] = 0
            existing["graduated"] = False
            existing["last_wrong_at"] = now
        else:
            state["session_mistakes"][k] = {
                "question_id": int(qid),
                "mistake_count": 1,
                "consecutive_correct": 0,
                "graduated": False,
                "last_wrong_at": now,
            }
    persist_user_state()


def review_session_mistake(question_id: int, is_correct: bool) -> dict[str, Any]:
    state = init_user_state()
    k = str(int(question_id))
    now = utc_now_str()
    entry = state["session_mistakes"].get(
        k,
        {
            "question_id": int(question_id),
            "mistake_count": 1,
            "consecutive_correct": 0,
            "graduated": False,
            "last_wrong_at": now,
        },
    )
    if is_correct:
        entry["consecutive_correct"] = int(entry.get("consecutive_correct", 0)) + 1
        if entry["consecutive_correct"] >= 2:
            entry["graduated"] = True
    else:
        entry["consecutive_correct"] = 0
        entry["mistake_count"] = int(entry.get("mistake_count", 0)) + 1
        entry["graduated"] = False
        entry["last_wrong_at"] = now

    state["session_mistakes"][k] = entry
    persist_user_state()
    return entry


def record_session_attempt(summary: dict[str, Any]) -> None:
    state = init_user_state()
    state["session_attempts"].insert(0, summary)
    state["session_attempts"] = state["session_attempts"][:30]
    persist_user_state()


# ---------------------------------------------------------------------------
# Exam Queries (cached read-only)
# ---------------------------------------------------------------------------

@st.cache_data(ttl=600, show_spinner=False)
def load_all_exams() -> list[dict[str, Any]]:
    conn = get_cached_conn()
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

    # Batch-fetch all sections with active question counts
    sec_rows = conn.execute(
        """
        SELECT
            s.id,
            s.exam_id,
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
        ORDER BY s.exam_id ASC, s.order_index ASC, s.id ASC
        """
    ).fetchall()

    secs_by_exam: dict[int, list[dict[str, Any]]] = {}
    for sr in sec_rows:
        eid = int(sr["exam_id"])
        secs_by_exam.setdefault(eid, []).append(
            {
                "id": int(sr["id"]),
                "section_code": sr["section_code"],
                "title": sr["title"],
                "time_limit_sec": int(sr["time_limit_sec"]),
                "order_index": int(sr["order_index"]),
                "question_count": int(sr["question_count"]),
            }
        )

    out: list[dict[str, Any]] = []
    for er in exam_rows:
        eid = int(er["id"])
        sections = secs_by_exam.get(eid, [])
        mc = er["mock_category"] if "mock_category" in er.keys() else ""
        out.append(
            {
                "id": eid,
                "title": er["title"],
                "exam_type": er["exam_type"],
                "mock_category": mc or "",
                "is_official_format": bool(er["is_official_format"]),
                "description": er["description"] or "",
                "sections": sections,
                "total_questions": sum(s["question_count"] for s in sections),
                "total_duration_sec": sum(s["time_limit_sec"] for s in sections),
            }
        )
    return out


@st.cache_data(ttl=600, show_spinner=False)
def load_exam_payload(exam_id: int) -> dict[str, Any]:
    """Load an exam with all sections, passages, and active questions."""
    conn = get_cached_conn()
    er = conn.execute("SELECT * FROM exams WHERE id = ?", (exam_id,)).fetchone()
    if er is None:
        raise ValueError(f"Không tìm thấy đề thi #{exam_id}")

    sec_rows = conn.execute(
        "SELECT * FROM sections WHERE exam_id = ? ORDER BY order_index ASC, id ASC",
        (exam_id,),
    ).fetchall()

    sections_data: list[dict[str, Any]] = []
    for sr in sec_rows:
        sid = int(sr["id"])
        has_esq = (
            conn.execute(
                "SELECT 1 FROM exam_section_questions WHERE section_id = ? LIMIT 1",
                (sid,),
            ).fetchone()
            is not None
        )

        if has_esq:
            q_rows = conn.execute(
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
                (sid,),
            ).fetchall()
            p_rows = conn.execute(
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
                (sid,),
            ).fetchall()
        else:
            q_rows = conn.execute(
                """
                SELECT q.*, s.section_code AS section_code
                FROM questions q
                JOIN sections s ON s.id = q.section_id
                WHERE q.section_id = ? AND q.status = 'active'
                ORDER BY q.mondai_number ASC, q.question_number ASC, q.id ASC
                """,
                (sid,),
            ).fetchall()
            p_rows = conn.execute(
                "SELECT * FROM passages WHERE section_id = ? ORDER BY mondai_number ASC, id ASC",
                (sid,),
            ).fetchall()

        passages = {}
        for pr in p_rows:
            passages[int(pr["id"])] = {
                "id": int(pr["id"]),
                "mondai_number": int(pr["mondai_number"]),
                "title": pr["title"] or "",
                "content_ja": pr["content_ja"] or "",
                "content_furigana_html": pr["content_furigana_html"] or "",
                "translation_vi": pr["translation_vi"] or "",
                "media_image_path": pr["media_image_path"],
                "transcript_ja": pr["transcript_ja"] or "",
                "transcript_vi": pr["transcript_vi"] or "",
            }

        questions = []
        for idx, qr in enumerate(q_rows, start=1):
            disp_num = (
                int(qr["display_question_number"])
                if "display_question_number" in qr.keys() and qr["display_question_number"] is not None
                else int(qr["question_number"] or idx)
            )
            raw_opts = [str(x) for x in parse_json_list(qr["options_json"])]
            breakdown_raw = qr["option_breakdown_json"] if "option_breakdown_json" in qr.keys() else "[]"
            questions.append(
                {
                    "id": int(qr["id"]),
                    "section_code": sr["section_code"],
                    "passage_id": int(qr["passage_id"]) if qr["passage_id"] is not None else None,
                    "skill_domain": qr["skill_domain"],
                    "mondai_number": int(qr["mondai_number"]),
                    "question_number": disp_num,
                    "stem_ja": qr["stem_ja"] or "",
                    "stem_furigana_html": qr["stem_furigana_html"] or "",
                    "options": raw_opts,
                    "hide_option_text_in_exam": bool(qr["hide_option_text_in_exam"]),
                    "star_target_index": int(qr["star_target_index"]) if qr["star_target_index"] is not None else None,
                    "star_correct_order": parse_json_int_list(qr["star_correct_order_json"]),
                    "correct_option": int(qr["correct_option"]) if qr["correct_option"] is not None else None,
                    "explanation_vi": qr["explanation_vi"] or "",
                    "option_breakdown": parse_json_list(breakdown_raw),
                    "evidence_quote_ja": qr["evidence_quote_ja"] or "",
                    "audio_path": qr["audio_path"],
                    "image_path": qr["image_path"],
                    "tags": [str(t) for t in parse_json_list(qr["tags_json"])],
                }
            )

        sections_data.append(
            {
                "id": sid,
                "section_code": sr["section_code"],
                "title": sr["title"],
                "time_limit_sec": int(sr["time_limit_sec"]),
                "order_index": int(sr["order_index"]),
                "passages": passages,
                "questions": questions,
            }
        )

    return {
        "id": int(er["id"]),
        "title": er["title"],
        "exam_type": er["exam_type"],
        "mock_category": er["mock_category"] if "mock_category" in er.keys() else "",
        "is_official_format": bool(er["is_official_format"]),
        "description": er["description"] or "",
        "sections": sections_data,
    }


# ---------------------------------------------------------------------------
# Vocabulary / FlashCard Queries
# ---------------------------------------------------------------------------

VOCAB_DECKS: list[dict[str, str]] = [
    {"id": "all", "name": "Tất cả từ vựng N3", "subtitle": "Toàn bộ kho từ vựng cốt lõi", "filter_type": "all", "tag": ""},
    {"id": "bosung", "name": "N3 Bổ sung", "subtitle": "Từ vựng N3 bổ sung có âm thanh & ví dụ", "filter_type": "tag", "tag": "N3_BoSung"},
    {"id": "hanviet", "name": "Hán Việt", "subtitle": "Từ ghép Kanji dễ nhớ qua âm Hán Việt", "filter_type": "tag", "tag": "Hán Việt"},
    {"id": "thuannhat", "name": "Thuần Nhật", "subtitle": "Động từ · Tính từ · Từ gốc Nhật (Wago)", "filter_type": "tag", "tag": "Thuần Nhật"},
    {"id": "katakana", "name": "Katakana", "subtitle": "Từ mượn ngoại lai thường gặp trong JLPT", "filter_type": "tag", "tag": "Katakana"},
    {"id": "photu", "name": "Phó từ", "subtitle": "Phó từ hay bẫy trong đề Moji·Goi & Ngữ pháp", "filter_type": "tag", "tag": "Phó từ"},
    {"id": "tulay", "name": "Từ láy", "subtitle": "Từ tượng thanh · tượng hình (Onomatopoeia)", "filter_type": "tag", "tag": "Từ láy"},
    {"id": "saved", "name": "Sổ tay đã lưu", "subtitle": "Các từ bạn đã đánh dấu để ôn riêng", "filter_type": "saved", "tag": ""},
]


def _format_vocab_row(row: sqlite3.Row, state: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    cid = int(row["id"])
    reps = int(row["srs_repetitions"] or 0)
    interval = int(row["srs_interval_days"] or 0)
    ef = float(row["srs_ease_factor"] or 2.5)
    next_rev = row["srs_next_review_at"]
    saved = bool(row["is_user_saved"])

    if state:
        ov = state.get("vocab_srs", {}).get(str(cid))
        if ov:
            reps = int(ov.get("srs_repetitions", reps))
            interval = int(ov.get("srs_interval_days", interval))
            ef = float(ov.get("srs_ease_factor", ef))
            next_rev = ov.get("srs_next_review_at", next_rev)
        if str(cid) in state.get("saved_vocab", {}):
            saved = bool(state["saved_vocab"][str(cid)])

    return {
        "id": cid,
        "word_ja": row["word_ja"] or "",
        "reading_kana": row["reading_kana"] or "",
        "romaji": row["romaji"] or "",
        "han_viet": row["han_viet"] or "",
        "meaning_vi": row["meaning_vi"] or "",
        "meaning_en": row["meaning_en"] or "",
        "example_ja": row["example_ja"] or "",
        "example_vi": row["example_vi"] or "",
        "pos_tags": row["pos_tags"] or "",
        "category_tags": row["category_tags"] or "",
        "audio_path": row["audio_path"],
        "example_audio_path": row["example_audio_path"],
        "jlpt_level": row["jlpt_level"] or "N3",
        "srs_repetitions": reps,
        "srs_interval_days": interval,
        "srs_ease_factor": ef,
        "srs_next_review_at": next_rev,
        "is_user_saved": saved,
    }


@st.cache_data(ttl=600, show_spinner=False)
def _load_base_vocab_summary() -> dict[str, Any]:
    conn = get_cached_conn()
    row = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN is_user_saved = 1 THEN 1 ELSE 0 END) AS saved_count,
            SUM(CASE WHEN COALESCE(srs_repetitions, 0) = 0 THEN 1 ELSE 0 END) AS unlearned,
            SUM(CASE WHEN COALESCE(srs_repetitions, 0) = 1 THEN 1 ELSE 0 END) AS fuzzy,
            SUM(CASE WHEN COALESCE(srs_repetitions, 0) = 2 THEN 1 ELSE 0 END) AS familiar,
            SUM(CASE WHEN COALESCE(srs_repetitions, 0) >= 3 THEN 1 ELSE 0 END) AS mastered
        FROM vocab_cards
        """
    ).fetchone()

    deck_counts: dict[str, int] = {"all": int(row["total"] or 0), "saved": int(row["saved_count"] or 0)}
    for d in VOCAB_DECKS:
        if d["filter_type"] == "tag":
            cnt = int(
                conn.execute(
                    "SELECT COUNT(*) FROM vocab_cards WHERE category_tags LIKE '%' || ? || '%'",
                    (d["tag"],),
                ).fetchone()[0]
            )
            deck_counts[d["id"]] = cnt

    return {
        "total": int(row["total"] or 0),
        "saved_count": int(row["saved_count"] or 0),
        "buckets": {
            "unlearned": int(row["unlearned"] or 0),
            "fuzzy": int(row["fuzzy"] or 0),
            "familiar": int(row["familiar"] or 0),
            "mastered": int(row["mastered"] or 0),
        },
        "deck_counts": deck_counts,
    }


def _bucket_of(reps: int) -> str:
    if reps <= 0:
        return "unlearned"
    if reps == 1:
        return "fuzzy"
    if reps == 2:
        return "familiar"
    return "mastered"


def get_vocab_summary() -> dict[str, Any]:
    """Compute live mastery buckets & deck counts merging DB baseline with user progress overrides."""
    base = _load_base_vocab_summary()
    state = init_user_state()

    buckets = dict(base["buckets"])
    deck_counts = dict(base["deck_counts"])
    saved_count = int(base["saved_count"])

    conn = get_cached_conn()
    srs_overrides = state.get("vocab_srs", {})
    if srs_overrides:
        ids = [int(k) for k in srs_overrides.keys() if k.isdigit()]
        if ids:
            placeholders = ",".join("?" for _ in ids)
            rows = conn.execute(
                f"SELECT id, COALESCE(srs_repetitions, 0) AS reps FROM vocab_cards WHERE id IN ({placeholders})",
                ids,
            ).fetchall()
            for r in rows:
                old_b = _bucket_of(int(r["reps"]))
                new_b = _bucket_of(int(srs_overrides[str(r["id"])].get("srs_repetitions", 0)))
                if old_b != new_b:
                    buckets[old_b] = max(0, buckets[old_b] - 1)
                    buckets[new_b] += 1

    saved_overrides = state.get("saved_vocab", {})
    if saved_overrides:
        ids = [int(k) for k in saved_overrides.keys() if k.isdigit()]
        if ids:
            placeholders = ",".join("?" for _ in ids)
            rows = conn.execute(
                f"SELECT id, is_user_saved FROM vocab_cards WHERE id IN ({placeholders})",
                ids,
            ).fetchall()
            for r in rows:
                old_s = bool(r["is_user_saved"])
                new_s = bool(saved_overrides[str(r["id"])])
                if old_s != new_s:
                    saved_count += 1 if new_s else -1
    deck_counts["saved"] = max(0, saved_count)

    return {
        "total": base["total"],
        "saved_count": max(0, saved_count),
        "buckets": buckets,
        "deck_counts": deck_counts,
    }


def fetch_vocab_cards(
    *,
    deck_id: str = "all",
    mastery: str = "all",
    query: str = "",
    limit: int = 30,
    offset: int = 0,
) -> tuple[int, list[dict[str, Any]]]:
    conn = get_cached_conn()
    state = init_user_state()
    deck_map = {d["id"]: d for d in VOCAB_DECKS}
    deck = deck_map.get(deck_id, deck_map["all"])

    where_clauses: list[str] = ["1=1"]
    params: list[Any] = []

    if deck["filter_type"] == "tag" and deck["tag"]:
        where_clauses.append("v.category_tags LIKE '%' || ? || '%'")
        params.append(deck["tag"])
    elif deck["filter_type"] == "saved":
        saved_true = [int(k) for k, val in state.get("saved_vocab", {}).items() if val and k.isdigit()]
        saved_false = [int(k) for k, val in state.get("saved_vocab", {}).items() if not val and k.isdigit()]
        if saved_true:
            ph = ",".join("?" for _ in saved_true)
            where_clauses.append(f"(v.is_user_saved = 1 OR v.id IN ({ph}))")
            params.extend(saved_true)
        else:
            where_clauses.append("v.is_user_saved = 1")
        if saved_false:
            ph = ",".join("?" for _ in saved_false)
            where_clauses.append(f"v.id NOT IN ({ph})")
            params.extend(saved_false)

    if query and query.strip():
        q_clean = query.strip()
        q_ascii = strip_vi_accents(q_clean).lower()
        fts_q = build_fts_query(q_clean, use_prefix=True)
        if fts_q:
            where_clauses.append(
                "(v.id IN (SELECT vocab_id FROM dict_vocab_fts WHERE dict_vocab_fts MATCH ?) "
                "OR v.word_ja LIKE '%' || ? || '%' OR LOWER(v.han_viet_ascii) LIKE '%' || ? || '%')"
            )
            params.extend([fts_q, q_clean, q_ascii])
        else:
            where_clauses.append(
                "(v.word_ja LIKE '%' || ? || '%' OR v.reading_kana LIKE '%' || ? || '%' "
                "OR LOWER(v.han_viet_ascii) LIKE '%' || ? || '%')"
            )
            params.extend([q_clean, q_clean, q_ascii])

    where_sql = " AND ".join(where_clauses)

    # When mastery filter is active, evaluate against session overrides cleanly
    if mastery != "all":
        rows = conn.execute(
            f"""
            SELECT v.* FROM vocab_cards v
            WHERE {where_sql}
            ORDER BY (v.example_ja != '') DESC, (v.audio_path IS NOT NULL) DESC, v.id ASC
            LIMIT 2000
            """,
            params,
        ).fetchall()
        matched = [
            card for card in (_format_vocab_row(r, state) for r in rows)
            if _bucket_of(card["srs_repetitions"]) == mastery
        ]
        return len(matched), matched[offset : offset + limit]

    total = int(
        conn.execute(f"SELECT COUNT(*) FROM vocab_cards v WHERE {where_sql}", params).fetchone()[0]
    )
    rows = conn.execute(
        f"""
        SELECT v.* FROM vocab_cards v
        WHERE {where_sql}
        ORDER BY (v.example_ja != '') DESC, (v.audio_path IS NOT NULL) DESC, v.id ASC
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()
    return total, [_format_vocab_row(r, state) for r in rows]


# ---------------------------------------------------------------------------
# Dictionary Search (Vocab 23,710 + Kanji 10,348 + Grammar 415)
# ---------------------------------------------------------------------------

def _format_kanji_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "literal": row["literal"] or "",
        "han_viet": row["han_viet"] or "",
        "onyomi": [str(x) for x in parse_json_list(row["onyomi_json"])],
        "kunyomi": [str(x) for x in parse_json_list(row["kunyomi_json"])],
        "radical": row["radical"] or "",
        "stroke_count": int(row["stroke_count"] or 0),
        "jlpt_level": row["jlpt_level"] or "",
        "meaning_vi": row["meaning_vi"] or "",
        "meaning_en": row["meaning_en"] or "",
        "svg_paths": [str(x) for x in parse_json_list(row["svg_paths_json"])],
    }


def _format_grammar_row(row: sqlite3.Row) -> dict[str, Any]:
    raw_ex = parse_json_list(row["examples_json"])
    examples = [
        {"ja": str(ex.get("ja", "")), "vi": str(ex.get("vi", ""))}
        for ex in raw_ex
        if isinstance(ex, dict)
    ]
    return {
        "id": int(row["id"]),
        "pattern_ja": row["pattern_ja"] or "",
        "reading_kana": row["reading_kana"] or "",
        "meaning_vi": row["meaning_vi"] or "",
        "formation_rule": row["formation_rule"] or "",
        "explanation_vi": row["explanation_vi"] or "",
        "examples": examples,
        "jlpt_level": row["jlpt_level"] or "N3",
    }


@st.cache_data(ttl=600, show_spinner=False)
def search_dictionary_cached(query: str, limit: int = 25) -> dict[str, list[dict[str, Any]]]:
    conn = get_cached_conn()
    q_clean = query.strip()
    if not q_clean:
        return {"vocab": [], "kanji": [], "grammar": []}

    q_ascii = strip_vi_accents(q_clean).lower()
    has_jp = bool(_HAS_JP_RE.search(q_clean))

    # --- 1. Vocab ---
    v_seen: dict[int, dict[str, Any]] = {}
    if has_jp:
        for r in conn.execute(
            """
            SELECT * FROM vocab_cards
            WHERE word_ja = ? OR reading_kana = ?
            ORDER BY (example_ja != '') DESC, (audio_path IS NOT NULL) DESC, id ASC
            LIMIT ?
            """,
            (q_clean, q_clean, limit),
        ).fetchall():
            v_seen[int(r["id"])] = _format_vocab_row(r)

        if len(v_seen) < limit:
            for r in conn.execute(
                """
                SELECT * FROM vocab_cards
                WHERE word_ja LIKE ? || '%' OR reading_kana LIKE ? || '%'
                ORDER BY length(word_ja) ASC, id ASC
                LIMIT ?
                """,
                (q_clean, q_clean, limit),
            ).fetchall():
                if int(r["id"]) not in v_seen:
                    v_seen[int(r["id"])] = _format_vocab_row(r)
                if len(v_seen) >= limit:
                    break

    if len(v_seen) < limit:
        for use_prefix in (False, True):
            if len(v_seen) >= limit:
                break
            fts_q = build_fts_query(q_clean, use_prefix=use_prefix)
            if not fts_q:
                continue
            try:
                for r in conn.execute(
                    """
                    SELECT v.* FROM dict_vocab_fts f
                    JOIN vocab_cards v ON v.id = f.vocab_id
                    WHERE dict_vocab_fts MATCH ?
                    ORDER BY bm25(dict_vocab_fts) ASC
                    LIMIT ?
                    """,
                    (fts_q, limit * 2),
                ).fetchall():
                    if int(r["id"]) not in v_seen:
                        v_seen[int(r["id"])] = _format_vocab_row(r)
                    if len(v_seen) >= limit:
                        break
            except sqlite3.OperationalError:
                pass

    if len(v_seen) < limit and has_jp:
        for r in conn.execute(
            """
            SELECT * FROM vocab_cards
            WHERE word_ja LIKE '%' || ? || '%' OR reading_kana LIKE '%' || ? || '%'
            ORDER BY length(word_ja) ASC, id ASC
            LIMIT ?
            """,
            (q_clean, q_clean, limit),
        ).fetchall():
            if int(r["id"]) not in v_seen:
                v_seen[int(r["id"])] = _format_vocab_row(r)
            if len(v_seen) >= limit:
                break

    # --- 2. Kanji ---
    k_seen: dict[int, dict[str, Any]] = {}
    kanji_chars = list(dict.fromkeys(_KANJI_RE.findall(q_clean)))
    if kanji_chars:
        ph = ",".join("?" for _ in kanji_chars)
        rows = conn.execute(
            f"SELECT * FROM kanji_entries WHERE literal IN ({ph})",
            kanji_chars,
        ).fetchall()
        by_lit = {r["literal"]: r for r in rows}
        for ch in kanji_chars:
            if ch in by_lit:
                r = by_lit[ch]
                k_seen[int(r["id"])] = _format_kanji_row(r)

    if len(k_seen) < limit and q_ascii:
        for r in conn.execute(
            """
            SELECT * FROM kanji_entries
            WHERE LOWER(han_viet_ascii) = ?
               OR LOWER(han_viet_ascii) LIKE ? || ',%'
               OR LOWER(han_viet_ascii) LIKE '%, ' || ?
            ORDER BY (jlpt_level != '') DESC, stroke_count ASC
            LIMIT ?
            """,
            (q_ascii, q_ascii, q_ascii, limit),
        ).fetchall():
            if int(r["id"]) not in k_seen:
                k_seen[int(r["id"])] = _format_kanji_row(r)

    if len(k_seen) < limit:
        fts_q = build_fts_query(q_clean, use_prefix=True)
        if fts_q:
            try:
                for r in conn.execute(
                    """
                    SELECT k.* FROM dict_kanji_fts f
                    JOIN kanji_entries k ON k.id = f.kanji_id
                    WHERE dict_kanji_fts MATCH ?
                    ORDER BY bm25(dict_kanji_fts) ASC
                    LIMIT ?
                    """,
                    (fts_q, limit * 2),
                ).fetchall():
                    if int(r["id"]) not in k_seen:
                        k_seen[int(r["id"])] = _format_kanji_row(r)
                    if len(k_seen) >= limit:
                        break
            except sqlite3.OperationalError:
                pass

    if len(k_seen) < limit and " " in q_ascii:
        tokens = [t for t in q_ascii.split() if len(t) >= 2]
        if tokens:
            or_q = " OR ".join(f'"{t}"*' for t in tokens[:4])
            try:
                for r in conn.execute(
                    """
                    SELECT k.* FROM dict_kanji_fts f
                    JOIN kanji_entries k ON k.id = f.kanji_id
                    WHERE dict_kanji_fts MATCH ?
                    ORDER BY bm25(dict_kanji_fts) ASC
                    LIMIT ?
                    """,
                    (or_q, limit),
                ).fetchall():
                    if int(r["id"]) not in k_seen:
                        k_seen[int(r["id"])] = _format_kanji_row(r)
                    if len(k_seen) >= limit:
                        break
            except sqlite3.OperationalError:
                pass

    # --- 3. Grammar ---
    g_seen: dict[int, dict[str, Any]] = {}
    for r in conn.execute(
        """
        SELECT * FROM grammar_points
        WHERE pattern_ja LIKE '%' || ? || '%' OR reading_kana LIKE '%' || ? || '%'
        ORDER BY length(pattern_ja) ASC, id ASC
        LIMIT ?
        """,
        (q_clean, q_clean, limit),
    ).fetchall():
        g_seen[int(r["id"])] = _format_grammar_row(r)

    if len(g_seen) < limit:
        fts_q = build_fts_query(q_clean, use_prefix=True)
        if fts_q:
            try:
                for r in conn.execute(
                    """
                    SELECT g.* FROM dict_grammar_fts f
                    JOIN grammar_points g ON g.id = f.grammar_id
                    WHERE dict_grammar_fts MATCH ?
                    ORDER BY bm25(dict_grammar_fts) ASC
                    LIMIT ?
                    """,
                    (fts_q, limit * 2),
                ).fetchall():
                    if int(r["id"]) not in g_seen:
                        g_seen[int(r["id"])] = _format_grammar_row(r)
                    if len(g_seen) >= limit:
                        break
            except sqlite3.OperationalError:
                pass

    return {
        "vocab": list(v_seen.values())[:limit],
        "kanji": list(k_seen.values())[:limit],
        "grammar": list(g_seen.values())[:limit],
    }


@st.cache_data(ttl=600, show_spinner=False)
def load_related_vocab_for_kanji(literal: str, limit: int = 12) -> list[dict[str, Any]]:
    if not literal:
        return []
    conn = get_cached_conn()
    rows = conn.execute(
        """
        SELECT * FROM vocab_cards
        WHERE word_ja LIKE '%' || ? || '%'
        ORDER BY (jlpt_level = 'N3') DESC, (example_ja != '') DESC, length(word_ja) ASC
        LIMIT ?
        """,
        (literal[0], limit),
    ).fetchall()
    return [_format_vocab_row(r) for r in rows]


@st.cache_data(ttl=600, show_spinner=False)
def load_sample_grammar_points(limit: int = 25) -> list[dict[str, Any]]:
    conn = get_cached_conn()
    rows = conn.execute("SELECT * FROM grammar_points ORDER BY id ASC LIMIT ?", (limit,)).fetchall()
    return [_format_grammar_row(r) for r in rows]


@st.cache_data(ttl=600, show_spinner=False)
def load_db_overview_stats() -> dict[str, Any]:
    conn = get_cached_conn()
    exam_counts = {
        r["exam_type"]: int(r["cnt"])
        for r in conn.execute("SELECT exam_type, COUNT(*) AS cnt FROM exams GROUP BY exam_type").fetchall()
    }
    q_active = int(conn.execute("SELECT COUNT(*) FROM questions WHERE status = 'active'").fetchone()[0])
    vocab_cnt = int(conn.execute("SELECT COUNT(*) FROM vocab_cards").fetchone()[0])
    kanji_cnt = int(conn.execute("SELECT COUNT(*) FROM kanji_entries").fetchone()[0])
    grammar_cnt = int(conn.execute("SELECT COUNT(*) FROM grammar_points").fetchone()[0])
    listening_cnt = int(
        conn.execute("SELECT COUNT(*) FROM questions WHERE audio_path IS NOT NULL AND status = 'active'").fetchone()[0]
    )
    by_skill = {
        r["skill_domain"]: int(r["cnt"])
        for r in conn.execute(
            "SELECT skill_domain, COUNT(*) AS cnt FROM questions WHERE status = 'active' GROUP BY skill_domain"
        ).fetchall()
    }
    return {
        "total_exams": sum(exam_counts.values()),
        "full_mocks": exam_counts.get("full_mock", 0),
        "section_packs": exam_counts.get("section_pack", 0),
        "skill_drills": exam_counts.get("skill_drill", 0),
        "active_questions": q_active,
        "vocab_cards": vocab_cnt,
        "kanji_entries": kanji_cnt,
        "grammar_points": grammar_cnt,
        "listening_clips": listening_cnt,
        "by_skill": by_skill,
    }


def load_drill_questions(skill_domain: str, limit: int = 10, seed: Optional[int] = None) -> tuple[list[dict[str, Any]], dict[int, dict[str, Any]]]:
    """Generate a skill drill question set with its associated passages."""
    import random

    conn = get_cached_conn()
    if skill_domain == "star_puzzle":
        rows = conn.execute(
            """
            SELECT q.*, s.section_code
            FROM questions q JOIN sections s ON s.id = q.section_id
            WHERE q.status = 'active' AND q.skill_domain = 'grammar' AND q.mondai_number = 2
            """
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT q.*, s.section_code
            FROM questions q JOIN sections s ON s.id = q.section_id
            WHERE q.status = 'active' AND q.skill_domain = ?
            """,
            (skill_domain,),
        ).fetchall()

    pool = list(rows)
    rng = random.Random(seed)
    rng.shuffle(pool)
    chosen = pool[:limit]

    questions = []
    passage_ids = set()
    for idx, qr in enumerate(chosen, start=1):
        if qr["passage_id"] is not None:
            passage_ids.add(int(qr["passage_id"]))
        breakdown_raw = qr["option_breakdown_json"] if "option_breakdown_json" in qr.keys() else "[]"
        questions.append(
            {
                "id": int(qr["id"]),
                "section_code": qr["section_code"],
                "passage_id": int(qr["passage_id"]) if qr["passage_id"] is not None else None,
                "skill_domain": qr["skill_domain"],
                "mondai_number": int(qr["mondai_number"]),
                "question_number": idx,
                "stem_ja": qr["stem_ja"] or "",
                "options": [str(x) for x in parse_json_list(qr["options_json"])],
                "hide_option_text_in_exam": bool(qr["hide_option_text_in_exam"]),
                "star_target_index": int(qr["star_target_index"]) if qr["star_target_index"] is not None else None,
                "star_correct_order": parse_json_int_list(qr["star_correct_order_json"]),
                "correct_option": int(qr["correct_option"]) if qr["correct_option"] is not None else None,
                "explanation_vi": qr["explanation_vi"] or "",
                "option_breakdown": parse_json_list(breakdown_raw),
                "evidence_quote_ja": qr["evidence_quote_ja"] or "",
                "audio_path": qr["audio_path"],
                "image_path": qr["image_path"],
            }
        )

    passages: dict[int, dict[str, Any]] = {}
    if passage_ids:
        ph = ",".join("?" for _ in passage_ids)
        for pr in conn.execute(f"SELECT * FROM passages WHERE id IN ({ph})", list(passage_ids)).fetchall():
            passages[int(pr["id"])] = {
                "id": int(pr["id"]),
                "mondai_number": int(pr["mondai_number"]),
                "title": pr["title"] or "",
                "content_ja": pr["content_ja"] or "",
                "translation_vi": pr["translation_vi"] or "",
                "media_image_path": pr["media_image_path"],
                "transcript_ja": pr["transcript_ja"] or "",
                "transcript_vi": pr["transcript_vi"] or "",
            }

    return questions, passages


def load_mistake_items() -> list[dict[str, Any]]:
    """Combine DB mistake_srs items with current session mistakes."""
    conn = get_cached_conn()
    state = init_user_state()

    db_rows = conn.execute(
        """
        SELECT m.question_id, m.mistake_count, m.consecutive_correct, m.graduated, m.last_wrong_at
        FROM mistake_srs m
        WHERE m.graduated = 0
        ORDER BY m.last_wrong_at DESC
        LIMIT 60
        """
    ).fetchall()

    merged: dict[int, dict[str, Any]] = {}
    for r in db_rows:
        qid = int(r["question_id"])
        merged[qid] = {
            "question_id": qid,
            "mistake_count": int(r["mistake_count"]),
            "consecutive_correct": int(r["consecutive_correct"]),
            "graduated": bool(r["graduated"]),
            "last_wrong_at": r["last_wrong_at"] or "",
            "source": "db",
        }

    for k, entry in state.get("session_mistakes", {}).items():
        if not k.isdigit():
            continue
        qid = int(k)
        if entry.get("graduated"):
            merged.pop(qid, None)
        else:
            merged[qid] = {
                "question_id": qid,
                "mistake_count": int(entry.get("mistake_count", 1)),
                "consecutive_correct": int(entry.get("consecutive_correct", 0)),
                "graduated": False,
                "last_wrong_at": entry.get("last_wrong_at", ""),
                "source": "session",
            }

    if not merged:
        return []

    qids = list(merged.keys())
    ph = ",".join("?" for _ in qids)
    q_rows = conn.execute(
        f"""
        SELECT q.*, s.section_code
        FROM questions q JOIN sections s ON s.id = q.section_id
        WHERE q.id IN ({ph}) AND q.status = 'active'
        """,
        qids,
    ).fetchall()

    by_qid = {int(r["id"]): r for r in q_rows}
    out = []
    for qid, meta in sorted(merged.items(), key=lambda kv: kv[1].get("last_wrong_at", ""), reverse=True):
        qr = by_qid.get(qid)
        if qr is None:
            continue
        breakdown_raw = qr["option_breakdown_json"] if "option_breakdown_json" in qr.keys() else "[]"
        out.append(
            {
                **meta,
                "question": {
                    "id": qid,
                    "section_code": qr["section_code"],
                    "skill_domain": qr["skill_domain"],
                    "mondai_number": int(qr["mondai_number"]),
                    "stem_ja": qr["stem_ja"] or "",
                    "options": [str(x) for x in parse_json_list(qr["options_json"])],
                    "correct_option": int(qr["correct_option"]) if qr["correct_option"] is not None else None,
                    "explanation_vi": qr["explanation_vi"] or "",
                    "option_breakdown": parse_json_list(breakdown_raw),
                    "audio_path": qr["audio_path"],
                    "image_path": qr["image_path"],
                },
            }
        )
    return out


def load_recent_db_attempts(limit: int = 10) -> list[dict[str, Any]]:
    conn = get_cached_conn()
    rows = conn.execute(
        """
        SELECT
            a.id AS attempt_id,
            e.title AS exam_title,
            a.mode,
            a.status,
            a.started_at,
            a.completed_at,
            a.col1_score,
            a.col2_score,
            a.col3_score,
            a.total_score,
            a.passed
        FROM attempts a
        LEFT JOIN exams e ON e.id = a.exam_id
        WHERE a.status = 'completed'
        ORDER BY a.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [
        {
            "title": r["exam_title"] or "Bài luyện tập N3",
            "mode": r["mode"],
            "completed_at": r["completed_at"] or r["started_at"] or "",
            "col1_score": r["col1_score"],
            "col2_score": r["col2_score"],
            "col3_score": r["col3_score"],
            "total_score": r["total_score"],
            "passed": bool(r["passed"]) if r["passed"] is not None else None,
            "source": "db",
        }
        for r in rows
    ]
