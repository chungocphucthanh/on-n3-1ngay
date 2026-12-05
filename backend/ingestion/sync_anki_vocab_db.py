"""Idempotent sync of verified Anki CSVs (incl. Anki_N3_BoSung_With_Audio.csv) into n3_exam_hub.db.

Strictly READ-ONLY on `C:\\Users\\THANH\\Documents\\Study\\02_TiengNhat_JLPT\\anki\\`.
Upserts supplementary cards + audio paths into `vocab_cards`, updates clean Hán-Việt readings,
and refreshes `dict_vocab_fts` for sub-10ms Mazii search.
"""
from __future__ import annotations

import csv
import json
import re
import sqlite3
from pathlib import Path

import pykakasi

from backend.config import ANKI_AUDIO_DIR, DB_PATH
from backend.ingestion.local_pdf_exams import sha256_file
from backend.services.dictionary import strip_vi_accents

ANKI_DIR = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\anki")
BOSUNG_CSV = ANKI_DIR / "Anki_N3_BoSung_With_Audio.csv"
EXISTING_AUDIO_CSVS = [
    ANKI_DIR / "Anki_N3_Vocab_With_Audio.csv",
    ANKI_DIR / "Anki_Kanji_With_Audio.csv",
    ANKI_DIR / "Anki_PhoTu_With_Audio.csv",
    ANKI_DIR / "Anki_TuLay_With_Audio.csv",
]

_SOUND_RE = re.compile(r"\[sound:([^\]]+)\]")
_EX_SPLIT_RE = re.compile(r"^(.*?)\(([^()]+)\)\s*$")
_KKS = pykakasi.kakasi()


def _to_romaji(text: str) -> str:
    if not text:
        return ""
    return "".join(p.get("hepburn", "") for p in _KKS.convert(text)).strip()


def _extract_sound(field: str) -> str | None:
    m = _SOUND_RE.search(field or "")
    if not m:
        return None
    fname = m.group(1).strip()
    if (ANKI_AUDIO_DIR / fname).is_file():
        return f"/media/anki/{fname}"
    return None


def _split_example(raw: str) -> tuple[str, str]:
    s = (raw or "").strip()
    if not s:
        return "", ""
    m = _EX_SPLIT_RE.match(s)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return s, ""


def _tag_to_han_viet_and_cat(tag: str, meaning: str) -> tuple[str, str]:
    t = (tag or "").strip()
    cats: list[str] = []
    han_viet = ""
    if t == "hiragana":
        cats.append("Thuần Nhật")
    elif t == "katakana":
        cats.append("Katakana")
    elif t:
        han_viet = " ".join(w.capitalize() for w in t.split())
        cats.append("Hán Việt")
    if "[Phó từ]" in meaning:
        cats.append("Phó từ")
    if "Từ láy" in meaning or "[Từ láy]" in meaning:
        cats.append("Từ láy")
    cats.append("N3_BoSung")
    return han_viet, ", ".join(dict.fromkeys(cats))


def _upsert_source(conn: sqlite3.Connection, path: Path, source_type: str) -> int:
    pstr = str(path)
    sha = sha256_file(path)
    row = conn.execute("SELECT id FROM sources WHERE path_or_url = ?", (pstr,)).fetchone()
    if row is not None:
        conn.execute(
            "UPDATE sources SET sha256 = ?, source_type = ? WHERE id = ?",
            (sha, source_type, int(row["id"])),
        )
        return int(row["id"])
    cur = conn.execute(
        "INSERT INTO sources (path_or_url, sha256, source_type, meta_json) VALUES (?, ?, ?, '{}')",
        (pstr, sha, source_type),
    )
    return int(cur.lastrowid)


def sync_anki_vocab() -> dict[str, int]:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")

    inserted = 0
    updated_bosung = 0
    updated_hv_existing = 0

    try:
        # 1. Sync Anki_N3_BoSung_With_Audio.csv (656 cards + 1,312 audio files)
        if BOSUNG_CSV.is_file():
            src_id = _upsert_source(conn, BOSUNG_CSV, "local_csv_vocab_bosung")
            with open(BOSUNG_CSV, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    word = (row.get("Kanji") or "").strip()
                    reading = (row.get("Reading") or "").strip()
                    meaning = (row.get("Meaning") or "").strip()
                    example_raw = (row.get("Example") or "").strip()
                    tag = (row.get("Tag") or "").strip()
                    if not word:
                        continue
                    ex_ja, ex_vi = _split_example(example_raw)
                    han_viet, cat_tags = _tag_to_han_viet_and_cat(tag, meaning)
                    hv_ascii = strip_vi_accents(han_viet)
                    romaji = _to_romaji(reading or word)
                    w_audio = _extract_sound(row.get("WordAudio") or "")
                    e_audio = _extract_sound(row.get("ExampleAudio") or "")

                    existing = conn.execute(
                        "SELECT id, category_tags, audio_path, example_audio_path, han_viet, meaning_vi, example_ja FROM vocab_cards WHERE word_ja = ? AND reading_kana = ?",
                        (word, reading),
                    ).fetchone()
                    if existing is None:
                        cur = conn.execute(
                            """
                            INSERT INTO vocab_cards (
                                word_ja, reading_kana, romaji, han_viet, han_viet_ascii,
                                meaning_vi, meaning_en, example_ja, example_vi,
                                pos_tags, category_tags, audio_path, example_audio_path,
                                jlpt_level, source_id
                            )
                            VALUES (?, ?, ?, ?, ?, ?, '', ?, ?, '', ?, ?, ?, 'N3', ?)
                            """,
                            (
                                word, reading, romaji, han_viet, hv_ascii,
                                meaning, ex_ja, ex_vi,
                                cat_tags, w_audio, e_audio, src_id,
                            ),
                        )
                        vid = int(cur.lastrowid)
                        conn.execute(
                            """
                            INSERT INTO dict_vocab_fts (
                                vocab_id, word_ja, reading_kana, romaji,
                                han_viet, han_viet_ascii, meaning_vi, meaning_en
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, '')
                            """,
                            (vid, word, reading, romaji, han_viet, hv_ascii, meaning),
                        )
                        inserted += 1
                    else:
                        vid = int(existing["id"])
                        merged_cats = existing["category_tags"] or ""
                        for ct in cat_tags.split(", "):
                            if ct and ct not in merged_cats:
                                merged_cats = f"{merged_cats}, {ct}".strip(", ")
                        new_hv = han_viet or (existing["han_viet"] or "")
                        new_hv_ascii = strip_vi_accents(new_hv)
                        new_meaning = meaning if meaning and not (existing["meaning_vi"] or "").strip() else (existing["meaning_vi"] or meaning)
                        new_ex_ja = ex_ja if ex_ja and not (existing["example_ja"] or "").strip() else (existing["example_ja"] or ex_ja)
                        new_ex_vi = ex_vi if ex_vi and not (existing["example_ja"] or "").strip() else ex_vi
                        new_wa = existing["audio_path"] or w_audio
                        new_ea = existing["example_audio_path"] or e_audio
                        conn.execute(
                            """
                            UPDATE vocab_cards
                            SET han_viet = ?, han_viet_ascii = ?, meaning_vi = ?,
                                example_ja = ?, example_vi = COALESCE(NULLIF(example_vi, ''), ?),
                                category_tags = ?, audio_path = ?, example_audio_path = ?,
                                jlpt_level = 'N3'
                            WHERE id = ?
                            """,
                            (new_hv, new_hv_ascii, new_meaning, new_ex_ja, new_ex_vi, merged_cats, new_wa, new_ea, vid),
                        )
                        conn.execute("DELETE FROM dict_vocab_fts WHERE vocab_id = ?", (vid,))
                        vrow = conn.execute("SELECT * FROM vocab_cards WHERE id = ?", (vid,)).fetchone()
                        conn.execute(
                            """
                            INSERT INTO dict_vocab_fts (
                                vocab_id, word_ja, reading_kana, romaji,
                                han_viet, han_viet_ascii, meaning_vi, meaning_en
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                vid, vrow["word_ja"], vrow["reading_kana"], vrow["romaji"],
                                vrow["han_viet"], vrow["han_viet_ascii"], vrow["meaning_vi"], vrow["meaning_en"],
                            ),
                        )
                        updated_bosung += 1

        # 2. Refresh Hán-Việt from updated existing Anki CSVs (clean verified tags)
        for csv_path in EXISTING_AUDIO_CSVS:
            if not csv_path.is_file():
                continue
            with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    word = (row.get("Kanji") or "").strip()
                    reading = (row.get("Reading") or "").strip()
                    tag = (row.get("Tag") or "").strip()
                    if not word or tag in ("", "hiragana", "katakana"):
                        continue
                    hv = " ".join(w.capitalize() for w in tag.split())
                    hv_ascii = strip_vi_accents(hv)
                    existing = conn.execute(
                        "SELECT id, han_viet FROM vocab_cards WHERE word_ja = ? AND reading_kana = ?",
                        (word, reading),
                    ).fetchone()
                    if existing is not None:
                        old_hv = (existing["han_viet"] or "").strip()
                        if not old_hv or "hiragana" in old_hv.lower() or "katakana" in old_hv.lower() or old_hv.lower() != hv.lower():
                            vid = int(existing["id"])
                            conn.execute(
                                "UPDATE vocab_cards SET han_viet = ?, han_viet_ascii = ? WHERE id = ?",
                                (hv, hv_ascii, vid),
                            )
                            conn.execute("DELETE FROM dict_vocab_fts WHERE vocab_id = ?", (vid,))
                            vrow = conn.execute("SELECT * FROM vocab_cards WHERE id = ?", (vid,)).fetchone()
                            conn.execute(
                                """
                                INSERT INTO dict_vocab_fts (
                                    vocab_id, word_ja, reading_kana, romaji,
                                    han_viet, han_viet_ascii, meaning_vi, meaning_en
                                )
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    vid, vrow["word_ja"], vrow["reading_kana"], vrow["romaji"],
                                    vrow["han_viet"], vrow["han_viet_ascii"], vrow["meaning_vi"], vrow["meaning_en"],
                                ),
                            )
                            updated_hv_existing += 1

        conn.commit()
    finally:
        conn.close()

    stats = {
        "bosung_inserted": inserted,
        "bosung_merged_existing": updated_bosung,
        "existing_han_viet_refreshed": updated_hv_existing,
    }
    print("[ANKI SYNC OK]", json.dumps(stats, ensure_ascii=False))
    return stats


if __name__ == "__main__":
    sync_anki_vocab()
