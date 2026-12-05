"""Local CSV/XLSX Vocab & Kanji Ingestion, Smart Reflex Drills, and Riki Choukai Pipeline.

Strictly READ-ONLY on user files in `C:\\Users\\THANH\\Documents\\Study\\02_TiengNhat_JLPT` and
`C:\\Users\\THANH\\Downloads`. Writes ONLY to:
  - `data/staging/local_vocab_audio/`
  - `data/processed_audio/riki_test1/`, `riki_test2/`, `riki_drills/`
  - `data/processed_media/images/`
Never writes to `data/n3_exam_hub.db`.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from datetime import datetime, timezone
import gc
import hashlib
import io
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import unicodedata
from typing import Any

import numpy as np
import openpyxl
import pykakasi
import pymupdf
from pydub import AudioSegment
from faster_whisper import WhisperModel

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STAGING_DIR = PROJECT_ROOT / "data" / "staging" / "local_vocab_audio"
AUDIO_TEST1_DIR = PROJECT_ROOT / "data" / "processed_audio" / "riki_test1"
AUDIO_TEST2_DIR = PROJECT_ROOT / "data" / "processed_audio" / "riki_test2"
AUDIO_DRILLS_DIR = PROJECT_ROOT / "data" / "processed_audio" / "riki_drills"
IMAGES_DIR = PROJECT_ROOT / "data" / "processed_media" / "images"

# Strictly read-only source paths
ANKI_N3_CSV = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\anki\Anki_N3_Vocab_With_Audio.csv")
ANKI_KANJI_CSV = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\anki\Anki_Kanji_With_Audio.csv")
ANKI_AUDIO_DIR = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\anki\anki_audio_temp")
QUIZLET_PHOTU_CSV = Path(r"C:\Users\THANH\Downloads\JLPT_PhoTu_Quizlet_All.csv")
ANKI_FLASHCARDS_CSV = Path(r"C:\Users\THANH\Downloads\anki_flashcards_full.csv")
XLSX_N3 = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\N3.xlsx")
XLSX_TU_LAY = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\từ-láy.xlsx")
XLSX_FUKUSHI = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\副詞.xlsx")

RIKI_DIR = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\riki")
RIKI_NH_PDF = RIKI_DIR / "N3CB_NH.pdf"
RIKI_DA_PDF = RIKI_DIR / "N3CB_NH_Đáp án.pdf"
RIKI_AUDIO_DIR = RIKI_DIR / "N3 file nghe"
KANJI_MERGED_JSON = PROJECT_ROOT / "data" / "staging" / "web_research" / "kanji_merged.json"

_KKS = pykakasi.kakasi()
_WHISPER_MODEL: WhisperModel | None = None
_WHISPER_DEVICE: str = "uninitialized"

_KANJI_RE = re.compile(r"[\u4e00-\u9faf\u3400-\u4dbf々]")
_KATAKANA_RE = re.compile(r"^[\u30a0-\u30ffー・\s]+$")
_HIRAGANA_RE = re.compile(r"^[\u3040-\u309fー・\s]+$")
_SOUND_RE = re.compile(r"\[sound:([^\]]+)\]")
_JP_NUM_TO_INT = {
    "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
    "六": 6, "七": 7, "八": 8, "九": 9, "十": 10,
    "十一": 11, "十二": 12, "十三": 13, "十四": 14, "十五": 15,
}


# ---------------------------------------------------------------------------
# General Helpers
# ---------------------------------------------------------------------------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_digits_punct(text: str) -> str:
    out = []
    for ch in text:
        code = ord(ch)
        if 0xFF10 <= code <= 0xFF19:
            out.append(chr(code - 0xFF10 + ord("0")))
        elif 0xFF21 <= code <= 0xFF3A:
            out.append(chr(code - 0xFF21 + ord("A")))
        elif 0xFF41 <= code <= 0xFF5A:
            out.append(chr(code - 0xFF41 + ord("a")))
        elif ch == "．":
            out.append(".")
        elif ch == "（":
            out.append("(")
        elif ch == "）":
            out.append(")")
        elif ch == "\u3000":
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def clean_spaces(text: str) -> str:
    return re.sub(r"[ \t\u3000]+", " ", text).strip()


def strip_vi_accents(text: str) -> str:
    if not text:
        return ""
    text = text.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def to_romaji(text: str) -> str:
    if not text:
        return ""
    parts = _KKS.convert(text)
    return "".join(item.get("hepburn", "") for item in parts).strip()


def to_hiragana(text: str) -> str:
    if not text:
        return ""
    parts = _KKS.convert(text)
    return "".join(item.get("hira", "") for item in parts).strip()


def compute_content_hash(skill_domain: str, mondai_number: int, stem_ja: str, options: list[str]) -> str:
    norm_stem = re.sub(r"</?u>", "", stem_ja)
    norm_stem = re.sub(r"\s+", "", normalize_digits_punct(norm_stem))
    norm_opts = [re.sub(r"\s+", "", normalize_digits_punct(o)) for o in options]
    payload = f"{skill_domain}|{mondai_number}|{norm_stem}|{'||'.join(norm_opts)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def is_kanji_char(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9faf" or "\u3400" <= ch <= "\u4dbf"


def extract_kanji_chars(text: str) -> list[str]:
    return [ch for ch in text if is_kanji_char(ch)]


def count_mora(kana: str) -> int:
    small = set("ゃゅょぁぃぅぇぉャュョァィゥェォ")
    cleaned = re.sub(r"[^ぁ-んァ-ンー]", "", kana)
    return sum(1 for ch in cleaned if ch not in small)


def is_onomatopoeia(word: str, reading: str) -> bool:
    """Detect Japanese mimetic / reduplicative words (Từ láy)."""
    cand = reading or word
    cand = re.sub(r"[（）()\s〜~]", "", cand)
    if len(cand) == 4 and cand[:2] == cand[2:]:
        return True
    if re.fullmatch(r"[\u3040-\u309f]{1}[っん][\u3040-\u309f]{1}り", cand):
        return True
    if re.fullmatch(r"[\u30a0-\u30ff]{1}[ッン][\u30a0-\u30ff]{1}リ", cand):
        return True
    return False


def check_anki_audio(sound_str: str) -> str | None:
    if not sound_str:
        return None
    m = _SOUND_RE.search(sound_str.strip())
    if not m:
        return None
    fname = m.group(1).strip()
    if not fname:
        return None
    if (ANKI_AUDIO_DIR / fname).exists():
        return f"/media/anki/{fname}"
    return None


def load_kanji_hv_lookup() -> dict[str, dict[str, Any]]:
    """Read-only lookup from `kanji_merged.json` to enrich Hán Việt with proper diacritics."""
    if not KANJI_MERGED_JSON.exists():
        return {}
    data = json.loads(KANJI_MERGED_JSON.read_text(encoding="utf-8"))
    lookup: dict[str, dict[str, Any]] = {}
    for entry in data:
        lit = entry.get("literal", "")
        if lit:
            lookup[lit] = entry
    return lookup


def derive_han_viet_for_word(word_ja: str, kanji_hv: dict[str, dict[str, Any]]) -> str:
    kanjis = extract_kanji_chars(word_ja)
    if not kanjis:
        return ""
    parts: list[str] = []
    for k in kanjis:
        info = kanji_hv.get(k)
        if not info or not info.get("han_viet"):
            return ""
        first_hv = info["han_viet"].split(",")[0].strip()
        if first_hv:
            parts.append(first_hv.title())
    return " ".join(parts) if len(parts) == len(kanjis) else ""


def parse_example_split(raw_ex: str) -> tuple[str, str]:
    """Split '日本語の例文。(Vietnamese translation)' into (example_ja, example_vi)."""
    ex = clean_spaces(raw_ex)
    if not ex:
        return "", ""
    # Match trailing parenthetical translation
    m = re.match(r"^(.*?)\(([^()]+)\)\s*[.。]?$", ex)
    if m and not _KANJI_RE.search(m.group(2)) and not re.search(r"[\u3040-\u30ff]", m.group(2)):
        return m.group(1).strip(), m.group(2).strip()
    return ex, ""


def parse_pos_and_meaning(raw_meaning: str) -> tuple[str, str]:
    """Extract leading [Pos: ...] tags and clean Vietnamese meaning."""
    text = clean_spaces(raw_meaning)
    pos_list: list[str] = []
    while text.startswith("["):
        end_idx = text.find("]")
        if end_idx == -1:
            break
        tag = text[1:end_idx].strip()
        pos_list.append(tag)
        text = text[end_idx + 1:].strip()
    return "; ".join(pos_list), text


def classify_category_tags(
    word_ja: str,
    reading_kana: str,
    han_viet: str,
    pos_tags: str,
    meaning_vi: str,
    existing_tags: list[str],
) -> str:
    tags: list[str] = []

    def add_tag(t: str) -> None:
        t = t.strip()
        if t and t not in tags:
            tags.append(t)

    clean_word = re.sub(r"[（）()〜~・\s]", "", word_ja)
    has_kanji = bool(_KANJI_RE.search(clean_word))
    is_kata = bool(clean_word) and bool(_KATAKANA_RE.match(clean_word))
    is_hira = bool(clean_word) and bool(_HIRAGANA_RE.match(clean_word))

    if is_kata:
        add_tag("Katakana")
    if is_onomatopoeia(clean_word, reading_kana) or "source:xlsx_tu_lay" in existing_tags:
        add_tag("Từ láy")
    if (
        "Phó từ" in pos_tags
        or "source:quizlet_photu" in existing_tags
        or "source:xlsx_fukushi" in existing_tags
        or "phó từ" in meaning_vi.lower()
    ):
        add_tag("Phó từ")

    if has_kanji:
        # Pure kanji compound (kango) or explicit Hán Việt -> Hán Việt; kanji+okurigana -> Thuần Nhật (+ Hán Việt if compound/explicit)
        only_kanji = all(is_kanji_char(c) or c == "々" for c in clean_word)
        if only_kanji or han_viet:
            add_tag("Hán Việt")
        if not only_kanji:
            add_tag("Thuần Nhật")
    elif not is_kata and is_hira:
        add_tag("Thuần Nhật")

    for t in existing_tags:
        add_tag(t)

    return ", ".join(tags)


# ---------------------------------------------------------------------------
# Task 1: Parse CSV & XLSX Vocab + Kanji
# ---------------------------------------------------------------------------

def ingest_vocab_and_kanji() -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    kanji_hv_lookup = load_kanji_hv_lookup()
    vocab_map: dict[tuple[str, str], dict[str, Any]] = {}
    kanji_map: dict[str, dict[str, Any]] = {}
    stats: dict[str, Any] = {
        "files_parsed": {},
    }

    def upsert_vocab(
        word_ja: str,
        reading_kana: str,
        han_viet: str,
        meaning_vi: str,
        meaning_en: str,
        example_ja: str,
        example_vi: str,
        pos_tags: str,
        raw_tags: list[str],
        audio_path: str | None,
        example_audio_path: str | None,
        jlpt_level: str = "N3",
        source_file: str = "",
    ) -> None:
        w = clean_spaces(word_ja)
        r = clean_spaces(reading_kana)
        if not w:
            return
        if not r:
            r = to_hiragana(w) if not _KATAKANA_RE.match(w) else w
        key = (w, r)

        hv = clean_spaces(han_viet)
        if not hv and _KANJI_RE.search(w):
            hv = derive_han_viet_for_word(w, kanji_hv_lookup)

        existing = vocab_map.get(key)
        if existing is None:
            romaji = to_romaji(r or w)
            hv_ascii = strip_vi_accents(hv)
            cat_tags = classify_category_tags(w, r, hv, pos_tags, meaning_vi, raw_tags)
            vocab_map[key] = {
                "word_ja": w,
                "reading_kana": r,
                "romaji": romaji,
                "han_viet": hv,
                "han_viet_ascii": hv_ascii,
                "meaning_vi": clean_spaces(meaning_vi),
                "meaning_en": clean_spaces(meaning_en),
                "example_ja": clean_spaces(example_ja),
                "example_vi": clean_spaces(example_vi),
                "pos_tags": clean_spaces(pos_tags),
                "category_tags": cat_tags,
                "audio_path": audio_path,
                "example_audio_path": example_audio_path,
                "jlpt_level": jlpt_level,
                "sources": [source_file] if source_file else [],
            }
        else:
            if hv and not existing["han_viet"]:
                existing["han_viet"] = hv
                existing["han_viet_ascii"] = strip_vi_accents(hv)
            if meaning_vi and (not existing["meaning_vi"] or len(meaning_vi) > len(existing["meaning_vi"])):
                existing["meaning_vi"] = clean_spaces(meaning_vi)
            if meaning_en and not existing["meaning_en"]:
                existing["meaning_en"] = clean_spaces(meaning_en)
            if example_ja and not existing["example_ja"]:
                existing["example_ja"] = clean_spaces(example_ja)
            if example_vi and not existing["example_vi"]:
                existing["example_vi"] = clean_spaces(example_vi)
            if pos_tags and not existing["pos_tags"]:
                existing["pos_tags"] = clean_spaces(pos_tags)
            if audio_path and not existing["audio_path"]:
                existing["audio_path"] = audio_path
            if example_audio_path and not existing["example_audio_path"]:
                existing["example_audio_path"] = example_audio_path
            old_tags = [t.strip() for t in existing["category_tags"].split(",") if t.strip()]
            existing["category_tags"] = classify_category_tags(
                w, r, existing["han_viet"], existing["pos_tags"], existing["meaning_vi"], old_tags + raw_tags
            )
            if source_file and source_file not in existing["sources"]:
                existing["sources"].append(source_file)

    def upsert_kanji(
        literal: str,
        han_viet: str = "",
        onyomi: list[str] | None = None,
        kunyomi: list[str] | None = None,
        meaning_vi: str = "",
        meaning_en: str = "",
        example: dict[str, str] | None = None,
        source_file: str = "",
    ) -> None:
        if not literal or not is_kanji_char(literal[0]):
            return
        lit = literal[0]
        base_info = kanji_hv_lookup.get(lit, {})
        hv = clean_spaces(han_viet) or clean_spaces(base_info.get("han_viet", ""))
        entry = kanji_map.get(lit)
        if entry is None:
            entry = {
                "literal": lit,
                "han_viet": hv,
                "han_viet_ascii": strip_vi_accents(hv),
                "onyomi": list(onyomi or base_info.get("onyomi", [])),
                "kunyomi": list(kunyomi or base_info.get("kunyomi", [])),
                "radical": base_info.get("radical", ""),
                "stroke_count": int(base_info.get("stroke_count", 0) or 0),
                "jlpt_level": base_info.get("jlpt_level", "") or "N3",
                "meaning_vi": clean_spaces(meaning_vi) or clean_spaces(base_info.get("meaning_vi", "")),
                "meaning_en": clean_spaces(meaning_en) or clean_spaces(base_info.get("meaning_en", "")),
                "svg_paths": list(base_info.get("svg_paths", [])),
                "examples": [],
                "sources": [source_file] if source_file else [],
            }
            kanji_map[lit] = entry
        else:
            if hv and not entry["han_viet"]:
                entry["han_viet"] = hv
                entry["han_viet_ascii"] = strip_vi_accents(hv)
            for on in (onyomi or []):
                if on and on not in entry["onyomi"]:
                    entry["onyomi"].append(on)
            for kun in (kunyomi or []):
                if kun and kun not in entry["kunyomi"]:
                    entry["kunyomi"].append(kun)
            if meaning_vi and not entry["meaning_vi"]:
                entry["meaning_vi"] = clean_spaces(meaning_vi)
            if meaning_en and not entry["meaning_en"]:
                entry["meaning_en"] = clean_spaces(meaning_en)
            if source_file and source_file not in entry["sources"]:
                entry["sources"].append(source_file)
        if example and example not in entry["examples"]:
            entry["examples"].append(example)

    # 1. Anki_N3_Vocab_With_Audio.csv
    cnt_anki_n3 = 0
    cnt_anki_n3_audio = 0
    with open(ANKI_N3_CSV, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            cnt_anki_n3 += 1
            word_ja = row.get("Kanji", "").strip()
            reading = row.get("Reading", "").strip()
            pos_tags, meaning_vi = parse_pos_and_meaning(row.get("Meaning", ""))
            ex_ja, ex_vi = parse_example_split(row.get("Example", ""))
            raw_tag_tokens = [t for t in row.get("Tag", "").split() if t]
            # Last underscore token in Anki N3 is often ASCII Hán Việt like Hy_Vong
            ascii_hv_hint = ""
            if raw_tag_tokens and not raw_tag_tokens[-1].startswith("N3_"):
                ascii_hv_hint = raw_tag_tokens[-1].replace("_", " ")
            hv = derive_han_viet_for_word(word_ja, kanji_hv_lookup) or ascii_hv_hint
            wa = check_anki_audio(row.get("WordAudio", ""))
            ea = check_anki_audio(row.get("ExampleAudio", ""))
            if wa:
                cnt_anki_n3_audio += 1
            upsert_vocab(
                word_ja=word_ja,
                reading_kana=reading,
                han_viet=hv,
                meaning_vi=meaning_vi,
                meaning_en="",
                example_ja=ex_ja,
                example_vi=ex_vi,
                pos_tags=pos_tags,
                raw_tags=["source:anki_n3"] + raw_tag_tokens,
                audio_path=wa,
                example_audio_path=ea,
                jlpt_level="N3",
                source_file=str(ANKI_N3_CSV),
            )
    stats["files_parsed"]["Anki_N3_Vocab_With_Audio.csv"] = {"rows": cnt_anki_n3, "with_word_audio": cnt_anki_n3_audio}

    # 2. Anki_Kanji_With_Audio.csv
    cnt_anki_kanji = 0
    cnt_anki_kanji_audio = 0
    with open(ANKI_KANJI_CSV, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            cnt_anki_kanji += 1
            word_ja = row.get("Kanji", "").strip()
            reading = row.get("Reading", "").strip()
            pos_tags, meaning_vi = parse_pos_and_meaning(row.get("Meaning", ""))
            ex_ja, ex_vi = parse_example_split(row.get("Example", ""))
            tag_str = row.get("Tag", "").strip()
            wa = check_anki_audio(row.get("WordAudio", ""))
            ea = check_anki_audio(row.get("ExampleAudio", ""))
            if wa:
                cnt_anki_kanji_audio += 1

            kanji_lit = ""
            hv_from_tag = ""
            if "_" in tag_str:
                parts = tag_str.split("_", 1)
                kanji_lit = parts[0].strip()
                hv_from_tag = parts[1].strip().title()
            elif tag_str and is_kanji_char(tag_str[0]):
                kanji_lit = tag_str[0]

            hv = derive_han_viet_for_word(word_ja, kanji_hv_lookup) or hv_from_tag
            upsert_vocab(
                word_ja=word_ja,
                reading_kana=reading,
                han_viet=hv,
                meaning_vi=meaning_vi,
                meaning_en="",
                example_ja=ex_ja,
                example_vi=ex_vi,
                pos_tags=pos_tags,
                raw_tags=["source:anki_kanji", tag_str] if tag_str else ["source:anki_kanji"],
                audio_path=wa,
                example_audio_path=ea,
                jlpt_level="N3",
                source_file=str(ANKI_KANJI_CSV),
            )
            if kanji_lit:
                upsert_kanji(
                    literal=kanji_lit,
                    han_viet=hv_from_tag,
                    example={
                        "word": word_ja,
                        "reading": reading,
                        "meaning": meaning_vi,
                        "audio_path": wa or "",
                    },
                    source_file=str(ANKI_KANJI_CSV),
                )
    stats["files_parsed"]["Anki_Kanji_With_Audio.csv"] = {"rows": cnt_anki_kanji, "with_word_audio": cnt_anki_kanji_audio}

    # 3. JLPT_PhoTu_Quizlet_All.csv
    cnt_photu = 0
    with open(QUIZLET_PHOTU_CSV, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            cnt_photu += 1
            term = clean_spaces(row.get("Term (Mặt trước - Nhật)", ""))
            defn = clean_spaces(row.get("Definition (Mặt sau - Việt + Ngữ cảnh Cloze + Mẹo)", ""))
            if not term:
                continue
            m_term = re.match(r"^(.+?)[（(]([^（）()]+)[）)]\s*$", term)
            if m_term:
                word_ja = m_term.group(1).strip()
                reading = m_term.group(2).strip()
            else:
                word_ja = term
                reading = term if (_HIRAGANA_RE.match(term) or _KATAKANA_RE.match(term)) else to_hiragana(term)

            # Extract VD cloze sentence & Vietnamese meaning
            ex_cloze = ""
            ex_vi = ""
            meaning_part = defn
            if "▸ VD:" in defn:
                before_vd, after_vd = defn.split("▸ VD:", 1)
                meaning_part = before_vd.strip()
                vd_main = after_vd.split("▸", 1)[0].strip()
                ex_cloze, ex_vi = parse_example_split(vd_main)
            meaning_clean = meaning_part.replace("⭐ TRỌNG TÂM |", "").strip()
            ex_filled = ex_cloze.replace("（＿＿）", word_ja).replace("(＿＿)", word_ja) if ex_cloze else ""

            upsert_vocab(
                word_ja=word_ja,
                reading_kana=reading,
                han_viet="",
                meaning_vi=meaning_clean,
                meaning_en="",
                example_ja=ex_filled,
                example_vi=ex_vi,
                pos_tags="Phó từ",
                raw_tags=["Phó từ", "source:quizlet_photu"],
                audio_path=None,
                example_audio_path=None,
                jlpt_level="N3",
                source_file=str(QUIZLET_PHOTU_CSV),
            )
            # Attach raw cloze metadata directly if newly created or missing
            key = (word_ja, reading)
            if ex_cloze and key in vocab_map:
                vocab_map[key]["cloze_ja"] = ex_cloze
                vocab_map[key]["tip_vi"] = defn
    stats["files_parsed"]["JLPT_PhoTu_Quizlet_All.csv"] = {"rows": cnt_photu}

    # 4. anki_flashcards_full.csv (no header, 262 rows)
    cnt_fc = 0
    cnt_fc_kanji = 0
    cnt_fc_vocab = 0
    with open(ANKI_FLASHCARDS_CSV, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if not row or not row[0].strip():
                continue
            cnt_fc += 1
            col0 = clean_spaces(row[0])
            col1 = clean_spaces(row[1]) if len(row) > 1 else ""
            col2 = clean_spaces(row[2]) if len(row) > 2 else ""
            col3 = clean_spaces(row[3]) if len(row) > 3 else ""

            if len(col0) == 1 and is_kanji_char(col0):
                cnt_fc_kanji += 1
                onyomi: list[str] = []
                kunyomi: list[str] = []
                m_on = re.search(r"On:\s*([^|]+)", col1)
                m_kun = re.search(r"Kun:\s*([^|(]+)", col1)
                if m_on:
                    onyomi = [x.strip() for x in m_on.group(1).split(",") if x.strip()]
                if m_kun:
                    kunyomi = [x.strip() for x in m_kun.group(1).split(",") if x.strip()]
                ex_obj = {"word": col3, "reading": "", "meaning": col2} if col3 else None
                upsert_kanji(
                    literal=col0,
                    onyomi=onyomi,
                    kunyomi=kunyomi,
                    meaning_vi=col2 if re.search(r"[àáạảãâăđêôơư]", col2.lower()) else "",
                    meaning_en=col2,
                    example=ex_obj,
                    source_file=str(ANKI_FLASHCARDS_CSV),
                )
            else:
                cnt_fc_vocab += 1
                upsert_vocab(
                    word_ja=col0,
                    reading_kana=col1,
                    han_viet="",
                    meaning_vi=col2,
                    meaning_en="",
                    example_ja=col3,
                    example_vi="",
                    pos_tags="",
                    raw_tags=["source:anki_flashcards"],
                    audio_path=None,
                    example_audio_path=None,
                    jlpt_level="N3",
                    source_file=str(ANKI_FLASHCARDS_CSV),
                )
    stats["files_parsed"]["anki_flashcards_full.csv"] = {
        "rows": cnt_fc,
        "single_kanji": cnt_fc_kanji,
        "vocab_rows": cnt_fc_vocab,
    }

    # 5. N3.xlsx (828 rows)
    cnt_n3x = 0
    wb = openpyxl.load_workbook(XLSX_N3, read_only=True, data_only=True)
    for r in wb["Sheet1"].iter_rows(values_only=True):
        vals = [clean_spaces(str(c)) if c is not None else "" for c in r]
        if not any(vals[:4]):
            continue
        cnt_n3x += 1
        w, reading, hv, meaning_vi = vals[0], vals[1], vals[2], vals[3]
        upsert_vocab(
            word_ja=w,
            reading_kana=reading,
            han_viet=hv,
            meaning_vi=meaning_vi,
            meaning_en="",
            example_ja="",
            example_vi="",
            pos_tags="",
            raw_tags=["source:xlsx_n3"],
            audio_path=None,
            example_audio_path=None,
            jlpt_level="N3",
            source_file=str(XLSX_N3),
        )
    wb.close()
    stats["files_parsed"]["N3.xlsx"] = {"rows": cnt_n3x}

    # 6. từ-láy.xlsx (58 rows)
    cnt_tl = 0
    wb = openpyxl.load_workbook(XLSX_TU_LAY, read_only=True, data_only=True)
    for r in wb["Sheet1"].iter_rows(values_only=True):
        vals = [clean_spaces(str(c)) if c is not None else "" for c in r]
        if not any(vals[:4]):
            continue
        cnt_tl += 1
        w = vals[1] or vals[2]
        reading = vals[2] or vals[1]
        meaning_vi = vals[3]
        upsert_vocab(
            word_ja=w,
            reading_kana=reading,
            han_viet="",
            meaning_vi=meaning_vi,
            meaning_en="",
            example_ja="",
            example_vi="",
            pos_tags="Từ láy",
            raw_tags=["Từ láy", "source:xlsx_tu_lay"],
            audio_path=None,
            example_audio_path=None,
            jlpt_level="N3",
            source_file=str(XLSX_TU_LAY),
        )
    wb.close()
    stats["files_parsed"]["từ-láy.xlsx"] = {"rows": cnt_tl}

    # 7. 副詞.xlsx (189 rows)
    cnt_fk = 0
    wb = openpyxl.load_workbook(XLSX_FUKUSHI, read_only=True, data_only=True)
    for r in wb["Sheet1"].iter_rows(values_only=True):
        vals = [clean_spaces(str(c)) if c is not None else "" for c in r]
        if not any(vals[:4]):
            continue
        cnt_fk += 1
        w = re.sub(r"（.*?）", "", vals[1]).strip() or vals[1]
        reading = vals[2] or to_hiragana(w)
        meaning_vi = vals[3]
        upsert_vocab(
            word_ja=w,
            reading_kana=reading,
            han_viet="",
            meaning_vi=meaning_vi,
            meaning_en="",
            example_ja="",
            example_vi="",
            pos_tags="Phó từ",
            raw_tags=["Phó từ", "source:xlsx_fukushi"],
            audio_path=None,
            example_audio_path=None,
            jlpt_level="N3",
            source_file=str(XLSX_FUKUSHI),
        )
    wb.close()
    stats["files_parsed"]["副詞.xlsx"] = {"rows": cnt_fk}

    # Ensure every Kanji encountered in Anki_Kanji_With_Audio & flashcards has complete fields
    vocab_list = list(vocab_map.values())
    kanji_list = sorted(kanji_map.values(), key=lambda x: x["literal"])

    stats["vocab_unique_count"] = len(vocab_list)
    stats["vocab_with_audio"] = sum(1 for v in vocab_list if v.get("audio_path"))
    stats["kanji_unique_count"] = len(kanji_list)
    return vocab_list, kanji_list, stats


# ---------------------------------------------------------------------------
# Task 2: Smart Reflex Drills from Real User Vocab
# ---------------------------------------------------------------------------

def _pick_distractors(
    target_val: str,
    pool: list[str],
    rng: random.Random,
    k: int = 3,
) -> list[str]:
    candidates = [x for x in pool if x and x != target_val]
    deduped = list(dict.fromkeys(candidates))
    if len(deduped) < k:
        return []
    return rng.sample(deduped, k)


def _place_options_seeded(
    correct_text: str,
    distractors: list[str],
    seed_key: str,
) -> tuple[list[str], int]:
    rng = random.Random(hashlib.sha256(seed_key.encode("utf-8")).hexdigest())
    opts = [correct_text] + distractors[:3]
    rng.shuffle(opts)
    return opts, opts.index(correct_text) + 1


def generate_vocab_kanji_drills(vocab_cards: list[dict[str, Any]]) -> dict[str, Any]:
    """Generate ~600+ intelligent reflex drills (`kanji` M1/M2, `vocab` M3/M4) from user vocab."""
    rng = random.Random(20261204)
    seen_hashes: set[str] = set()

    # Build intelligent indices for distractor selection
    by_first_kanji: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_mora: dict[int, list[dict[str, Any]]] = defaultdict(list)
    by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_hv_first: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for v in vocab_cards:
        w = v["word_ja"]
        r = v["reading_kana"]
        kanjis = extract_kanji_chars(w)
        for ch in kanjis:
            by_first_kanji[ch].append(v)
        m_cnt = count_mora(r)
        if m_cnt:
            by_mora[m_cnt].append(v)
        for tag in ("Phó từ", "Từ láy", "Katakana", "Hán Việt", "Thuần Nhật"):
            if tag in v["category_tags"]:
                by_cat[tag].append(v)
        if v["han_viet_ascii"]:
            hv0 = v["han_viet_ascii"].split()[0].lower()
            by_hv_first[hv0].append(v)

    def gather_related(card: dict[str, Any], attr: str, limit_pool: int = 30) -> list[str]:
        pool: list[str] = []
        w = card["word_ja"]
        r = card["reading_kana"]
        target = card[attr]
        # 1. Shared Kanji character
        for ch in extract_kanji_chars(w):
            for peer in by_first_kanji[ch]:
                if peer[attr] and peer[attr] != target:
                    pool.append(peer[attr])
        # 2. Same Hán Việt initial syllable
        if card["han_viet_ascii"]:
            hv0 = card["han_viet_ascii"].split()[0].lower()
            for peer in by_hv_first[hv0]:
                if peer[attr] and peer[attr] != target:
                    pool.append(peer[attr])
        # 3. Same category + similar mora count
        m_cnt = count_mora(r)
        for tag in ("Phó từ", "Từ láy", "Katakana", "Hán Việt", "Thuần Nhật"):
            if tag in card["category_tags"]:
                for peer in by_cat[tag]:
                    if peer[attr] and peer[attr] != target and abs(count_mora(peer["reading_kana"]) - m_cnt) <= 1:
                        pool.append(peer[attr])
                        if len(pool) >= limit_pool:
                            break
        # 4. Same mora count fallback
        for peer in by_mora.get(m_cnt, []):
            if peer[attr] and peer[attr] != target:
                pool.append(peer[attr])
                if len(pool) >= limit_pool:
                    break
        # 5. Global fallback from same category
        for tag in ("Phó từ", "Từ láy", "Katakana", "Hán Việt", "Thuần Nhật"):
            if tag in card["category_tags"]:
                for peer in by_cat[tag][:80]:
                    if peer[attr] and peer[attr] != target:
                        pool.append(peer[attr])
        return pool

    def make_explanation(card: dict[str, Any], extra: str = "") -> str:
        hv_part = f" [Hán Việt: {card['han_viet']}]" if card["han_viet"] else ""
        ex_part = f" | VD: {card['example_ja']} ({card['example_vi']})" if card["example_ja"] and card["example_vi"] else ""
        base = f"{card['word_ja']}（{card['reading_kana']}）{hv_part}: {card['meaning_vi']}{ex_part}"
        return f"{base} | {extra}".strip(" |") if extra else base

    exams = [
        {
            "exam_key": "local_kanji_m1_reading",
            "title": "Smart Reflex Drill: Kanji Reading (Mondai 1)",
            "exam_type": "skill_drill",
            "is_official_format": 0,
            "description": "Auto-generated Kanji reading drills from user Anki N3/Kanji decks with shared-Kanji & same-mora distractors.",
            "source_path": str(ANKI_N3_CSV),
            "sections": [{"section_code": "moji_goi", "title": "Kanji Reading Reflex", "time_limit_sec": 3600, "order_index": 1}],
        },
        {
            "exam_key": "local_kanji_m2_orthography",
            "title": "Smart Reflex Drill: Kanji Orthography (Mondai 2)",
            "exam_type": "skill_drill",
            "is_official_format": 0,
            "description": "Auto-generated Kanji writing/orthography drills from user N3 example sentences.",
            "source_path": str(ANKI_N3_CSV),
            "sections": [{"section_code": "moji_goi", "title": "Kanji Orthography Reflex", "time_limit_sec": 3600, "order_index": 1}],
        },
        {
            "exam_key": "local_vocab_m3_context",
            "title": "Smart Reflex Drill: Context Cloze (Mondai 3)",
            "exam_type": "skill_drill",
            "is_official_format": 0,
            "description": "Context fill-in-the-blank drills from real N3 & Phó từ/Từ láy sentences.",
            "source_path": str(ANKI_N3_CSV),
            "sections": [{"section_code": "moji_goi", "title": "Vocab Context Reflex", "time_limit_sec": 3600, "order_index": 1}],
        },
        {
            "exam_key": "local_vocab_m4_meaning",
            "title": "Smart Reflex Drill: Meaning & Phó từ / Từ láy (Mondai 4)",
            "exam_type": "skill_drill",
            "is_official_format": 0,
            "description": "Fast meaning & synonym reflex drills across Hán Việt, Phó từ, Từ láy, and Katakana.",
            "source_path": str(ANKI_N3_CSV),
            "sections": [{"section_code": "moji_goi", "title": "Meaning & Synonym Reflex", "time_limit_sec": 3600, "order_index": 1}],
        },
    ]

    questions: list[dict[str, Any]] = []
    q_counts = {"kanji_m1": 0, "kanji_m2": 0, "vocab_m3": 0, "vocab_m4": 0}

    # Candidate sentences with Kanji word appearing cleanly in example_ja
    sentence_cards = [
        c for c in vocab_cards
        if c["example_ja"] and c["word_ja"] in c["example_ja"] and c["reading_kana"] and c["meaning_vi"]
    ]
    rng.shuffle(sentence_cards)

    # 1. Kanji M1 (Reading, target=200)
    for card in sentence_cards:
        if q_counts["kanji_m1"] >= 200:
            break
        w = card["word_ja"]
        r = card["reading_kana"]
        if not _KANJI_RE.search(w) or not _HIRAGANA_RE.match(r):
            continue
        stem = card["example_ja"].replace(w, f"<u>{w}</u>", 1)
        pool = gather_related(card, "reading_kana")
        # Also synthesize plausible phonetic near-miss if needed (e.g. voicing/long vowel)
        dists = _pick_distractors(r, [x for x in pool if _HIRAGANA_RE.match(x)], rng, 3)
        if len(dists) < 3:
            continue
        opts, corr = _place_options_seeded(r, dists, f"m1|{w}|{r}")
        chash = compute_content_hash("kanji", 1, stem, opts)
        if chash in seen_hashes:
            continue
        seen_hashes.add(chash)
        q_counts["kanji_m1"] += 1
        questions.append({
            "exam_key": "local_kanji_m1_reading",
            "section_code": "moji_goi",
            "passage_key": None,
            "source_path": ANKI_N3_CSV.name,
            "skill_domain": "kanji",
            "mondai_number": 1,
            "question_number": q_counts["kanji_m1"],
            "stem_ja": stem,
            "stem_furigana_html": stem,
            "options": opts,
            "hide_option_text_in_exam": False,
            "star_target_index": None,
            "star_correct_order": None,
            "correct_option": corr,
            "weight": 1.0,
            "explanation_vi": make_explanation(card, "Chọn cách đọc Hiragana đúng của từ Kanji gạch chân."),
            "evidence_quote_ja": card["example_ja"],
            "audio_path": None,
            "image_path": None,
            "tags": ["drill:local_kanji_m1", "reflex_drill"] + [t.strip() for t in card["category_tags"].split(",") if t.strip()][:3],
            "status": "active",
            "content_hash": chash,
        })

    # 2. Kanji M2 (Orthography: kana -> kanji, target=160)
    for card in sentence_cards:
        if q_counts["kanji_m2"] >= 160:
            break
        w = card["word_ja"]
        r = card["reading_kana"]
        if len(extract_kanji_chars(w)) < 1 or not _HIRAGANA_RE.match(r):
            continue
        stem = card["example_ja"].replace(w, f"<u>{r}</u>", 1)
        pool = [x for x in gather_related(card, "word_ja") if _KANJI_RE.search(x)]
        dists = _pick_distractors(w, pool, rng, 3)
        if len(dists) < 3:
            continue
        opts, corr = _place_options_seeded(w, dists, f"m2|{w}|{r}")
        chash = compute_content_hash("kanji", 2, stem, opts)
        if chash in seen_hashes:
            continue
        seen_hashes.add(chash)
        q_counts["kanji_m2"] += 1
        questions.append({
            "exam_key": "local_kanji_m2_orthography",
            "section_code": "moji_goi",
            "passage_key": None,
            "source_path": ANKI_N3_CSV.name,
            "skill_domain": "kanji",
            "mondai_number": 2,
            "question_number": q_counts["kanji_m2"],
            "stem_ja": stem,
            "stem_furigana_html": stem,
            "options": opts,
            "hide_option_text_in_exam": False,
            "star_target_index": None,
            "star_correct_order": None,
            "correct_option": corr,
            "weight": 1.0,
            "explanation_vi": make_explanation(card, "Chọn chữ Hán đúng cho phần đọc Hiragana gạch chân."),
            "evidence_quote_ja": card["example_ja"],
            "audio_path": None,
            "image_path": None,
            "tags": ["drill:local_kanji_m2", "reflex_drill"] + [t.strip() for t in card["category_tags"].split(",") if t.strip()][:3],
            "status": "active",
            "content_hash": chash,
        })

    # 3. Vocab M3 (Context Cloze, target=200, prioritizing Quizlet Phó từ cloze + Anki sentences)
    cloze_cards = [c for c in vocab_cards if c.get("cloze_ja") and c["word_ja"]] + sentence_cards
    for card in cloze_cards:
        if q_counts["vocab_m3"] >= 200:
            break
        w = card["word_ja"]
        if card.get("cloze_ja"):
            stem = card["cloze_ja"].replace("（＿＿）", "（　　　）").replace("(＿＿)", "（　　　）")
        else:
            stem = card["example_ja"].replace(w, "（　　　）", 1)
        if "（　　　）" not in stem:
            continue
        pool = gather_related(card, "word_ja")
        dists = _pick_distractors(w, pool, rng, 3)
        if len(dists) < 3:
            continue
        opts, corr = _place_options_seeded(w, dists, f"m3|{w}|{stem[:20]}")
        chash = compute_content_hash("vocab", 3, stem, opts)
        if chash in seen_hashes:
            continue
        seen_hashes.add(chash)
        q_counts["vocab_m3"] += 1
        questions.append({
            "exam_key": "local_vocab_m3_context",
            "section_code": "moji_goi",
            "passage_key": None,
            "source_path": QUIZLET_PHOTU_CSV.name if card.get("cloze_ja") else ANKI_N3_CSV.name,
            "skill_domain": "vocab",
            "mondai_number": 3,
            "question_number": q_counts["vocab_m3"],
            "stem_ja": stem,
            "stem_furigana_html": stem,
            "options": opts,
            "hide_option_text_in_exam": False,
            "star_target_index": None,
            "star_correct_order": None,
            "correct_option": corr,
            "weight": 1.0,
            "explanation_vi": make_explanation(card, "Điền từ thích hợp nhất theo ngữ cảnh."),
            "evidence_quote_ja": card.get("example_ja", stem),
            "audio_path": None,
            "image_path": None,
            "tags": ["drill:local_vocab_m3", "reflex_drill"] + [t.strip() for t in card["category_tags"].split(",") if t.strip()][:3],
            "status": "active",
            "content_hash": chash,
        })

    # 4. Vocab M4 (Meaning / Reflex across Phó từ, Từ láy, Katakana, N3 core, target=160)
    priority_m4 = by_cat["Từ láy"] + by_cat["Phó từ"] + by_cat["Katakana"] + vocab_cards
    seen_m4_words: set[str] = set()
    for card in priority_m4:
        if q_counts["vocab_m4"] >= 160:
            break
        w = card["word_ja"]
        if w in seen_m4_words or not card["meaning_vi"]:
            continue
        seen_m4_words.add(w)
        # Clean concise Vietnamese meaning (strip synonym/collocation noise after '|')
        short_vi = card["meaning_vi"].split("|")[0].split("▸")[0].strip()
        if len(short_vi) < 2 or len(short_vi) > 90:
            continue
        pool_cards = gather_related(card, "meaning_vi")
        clean_pool = [p.split("|")[0].split("▸")[0].strip() for p in pool_cards]
        clean_pool = [p for p in clean_pool if 2 <= len(p) <= 90 and p != short_vi]
        dists = _pick_distractors(short_vi, clean_pool, rng, 3)
        if len(dists) < 3:
            continue
        if card["example_ja"] and w in card["example_ja"]:
            stem = f"{card['example_ja'].replace(w, f'<u>{w}</u>', 1)} （「{w}」の意味は？）"
        else:
            stem = f"次の言葉の意味として最もよいものを一つ選びなさい：<u>{w}</u>（{card['reading_kana']}）"
        opts, corr = _place_options_seeded(short_vi, dists, f"m4|{w}|{short_vi[:16]}")
        chash = compute_content_hash("vocab", 4, stem, opts)
        if chash in seen_hashes:
            continue
        seen_hashes.add(chash)
        q_counts["vocab_m4"] += 1
        questions.append({
            "exam_key": "local_vocab_m4_meaning",
            "section_code": "moji_goi",
            "passage_key": None,
            "source_path": ANKI_N3_CSV.name,
            "skill_domain": "vocab",
            "mondai_number": 4,
            "question_number": q_counts["vocab_m4"],
            "stem_ja": stem,
            "stem_furigana_html": stem,
            "options": opts,
            "hide_option_text_in_exam": False,
            "star_target_index": None,
            "star_correct_order": None,
            "correct_option": corr,
            "weight": 1.0,
            "explanation_vi": make_explanation(card),
            "evidence_quote_ja": card.get("example_ja", w),
            "audio_path": None,
            "image_path": None,
            "tags": ["drill:local_vocab_m4", "reflex_drill"] + [t.strip() for t in card["category_tags"].split(",") if t.strip()][:3],
            "status": "active",
            "content_hash": chash,
        })

    return {
        "sources": [
            {"path_or_url": str(ANKI_N3_CSV), "sha256": sha256_file(ANKI_N3_CSV), "source_type": "local_csv_vocab"},
            {"path_or_url": str(ANKI_KANJI_CSV), "sha256": sha256_file(ANKI_KANJI_CSV), "source_type": "local_csv_kanji"},
            {"path_or_url": str(QUIZLET_PHOTU_CSV), "sha256": sha256_file(QUIZLET_PHOTU_CSV), "source_type": "local_csv_photu"},
        ],
        "exams": exams,
        "passages": [],
        "questions": questions,
        "stats": q_counts,
    }


# ---------------------------------------------------------------------------
# Audio & Faster-Whisper Singleton Helpers
# ---------------------------------------------------------------------------

def get_whisper_model() -> tuple[WhisperModel, str]:
    global _WHISPER_MODEL, _WHISPER_DEVICE
    if _WHISPER_MODEL is not None:
        return _WHISPER_MODEL, _WHISPER_DEVICE

    model: WhisperModel | None = None
    try:
        model = WhisperModel("base", device="cuda", compute_type="float16")
        dummy = np.zeros(16000, dtype=np.float32)
        segs, _ = model.transcribe(dummy, language="ja", word_timestamps=True)
        list(segs)
        _WHISPER_MODEL = model
        _WHISPER_DEVICE = "cuda:float16"
    except Exception:
        if model is not None:
            del model
            gc.collect()
        _WHISPER_MODEL = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=8)
        _WHISPER_DEVICE = "cpu:int8"
    return _WHISPER_MODEL, _WHISPER_DEVICE


def decode_ffmpeg_f32(path: Path, max_seconds: float | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)]
    if max_seconds is not None:
        cmd.extend(["-t", str(max_seconds)])
    cmd.extend(["-ar", "16000", "-ac", "1", "-f", "f32le", "pipe:1"])
    proc = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


def load_audio_pydub(path: Path) -> AudioSegment:
    """Decode any audio file via ffmpeg WAV pipe (no ffprobe dependency)."""
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "wav", "pipe:1"],
        capture_output=True,
        check=True,
    )
    return AudioSegment.from_wav(io.BytesIO(proc.stdout))


def _parse_ban_marker(text: str) -> int | None:
    """Match standalone JLPT question header like `1番`, `一番`, `2番`, `二番` (not `一番好き`)."""
    norm = normalize_digits_punct(text.strip())
    m = re.match(r"^([1-9]\d?|[一二三四五六七八九十]+)\s*番(?:\s|$|[.．。、])", norm)
    if not m:
        return None
    # Reject false positives like `一番いい` / `一番の`
    rest = norm[m.end():].strip()
    if rest and re.match(r"^(?:の|いい|良|好|目|最初|最後|大事|上|下)", rest):
        return None
    tok = m.group(1)
    return int(tok) if tok.isdigit() else _JP_NUM_TO_INT.get(tok)


def _parse_digit_marker(text: str) -> int | None:
    norm = normalize_digits_punct(text.strip())
    m2 = re.match(r"^([1-9]|1[0-5]|[一二三四五六七八九十])[.．。、]?$", norm)
    if m2:
        tok = m2.group(1)
        return int(tok) if tok.isdigit() else _JP_NUM_TO_INT.get(tok)
    return None


def split_long_choukai_audio(
    audio_path: Path,
    out_dir: Path,
    prefix: str,
) -> list[dict[str, Any]]:
    """Detect question boundaries (`一番`, `二番`, `1番`, `2番`...) via faster-whisper word_timestamps
    and slice multi-question tracks into individual `.mp3` clips using `pydub`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    model, _ = get_whisper_model()
    arr = decode_ffmpeg_f32(audio_path)
    seg_iter, _ = model.transcribe(arr, language="ja", word_timestamps=True)
    segments = list(seg_iter)
    seg_audio = load_audio_pydub(audio_path)
    total_dur_sec = len(seg_audio) / 1000.0

    # 1. Detect explicit `N番` question boundaries (strictly spaced >= 15s and monotonic after start)
    boundaries: list[tuple[float, int, str]] = []
    for seg in segments:
        t = seg.text.strip()
        qnum = _parse_ban_marker(t)
        if qnum is not None:
            start_t = float(seg.start)
            if seg.words:
                start_t = float(seg.words[0].start)
            if not boundaries:
                boundaries.append((start_t, qnum, t))
            elif (start_t - boundaries[-1][0]) >= 15.0 and qnum > boundaries[-1][1]:
                boundaries.append((start_t, qnum, t))

    # 2. Fallback for long multi-question drill tracks (>120s) without `番` suffix (e.g. `1`, `2`, `3`...)
    if not boundaries and total_dur_sec > 120.0:
        for seg in segments:
            t = seg.text.strip()
            qnum = _parse_digit_marker(t)
            if qnum is not None:
                start_t = float(seg.start)
                if seg.words:
                    start_t = float(seg.words[0].start)
                if not boundaries and qnum == 1:
                    boundaries.append((start_t, qnum, t))
                elif boundaries and (start_t - boundaries[-1][0]) >= 15.0 and qnum == boundaries[-1][1] + 1:
                    boundaries.append((start_t, qnum, t))

    clips: list[dict[str, Any]] = []
    if len(boundaries) >= 2:
        for idx, (start_sec, qnum, marker) in enumerate(boundaries):
            start_ms = max(0, int((start_sec - 0.25) * 1000)) if idx > 0 else 0
            if idx + 1 < len(boundaries):
                end_sec = boundaries[idx + 1][0]
                end_ms = max(start_ms + 500, int((end_sec - 0.15) * 1000))
            else:
                end_ms = len(seg_audio)
            slice_seg = seg_audio[start_ms:end_ms]
            clip_name = f"{prefix}_q{idx + 1}.mp3"
            clip_path = out_dir / clip_name
            slice_seg.export(clip_path, format="mp3", bitrate="128k")
            seg_txt = " ".join(
                s.text.strip() for s in segments
                if s.start >= (start_ms / 1000.0 - 0.2) and s.end <= (end_ms / 1000.0 + 0.5)
            )
            clips.append({
                "clip_path": clip_path,
                "clip_name": clip_name,
                "start_sec": round(start_ms / 1000.0, 2),
                "end_sec": round(end_ms / 1000.0, 2),
                "duration_sec": round(len(slice_seg) / 1000.0, 2),
                "marker": marker,
                "detected_qnum": qnum,
                "transcript_ja": seg_txt,
            })
    else:
        clip_name = f"{prefix}.mp3"
        clip_path = out_dir / clip_name
        shutil.copy2(audio_path, clip_path)
        full_txt = " ".join(s.text.strip() for s in segments)
        clips.append({
            "clip_path": clip_path,
            "clip_name": clip_name,
            "start_sec": 0.0,
            "end_sec": round(total_dur_sec, 2),
            "duration_sec": round(total_dur_sec, 2),
            "marker": boundaries[0][2] if boundaries else "",
            "detected_qnum": boundaries[0][1] if boundaries else 1,
            "transcript_ja": full_txt,
        })

    return clips


# ---------------------------------------------------------------------------
# Task 3: Riki Choukai PDF + Images + Audio Ingestion
# ---------------------------------------------------------------------------

def extract_clean_pdf_lines(page: pymupdf.Page, min_font_size: float = 8.0) -> list[str]:
    """Extract clean Japanese lines from PDF while stripping small ruby furigana & page footers."""
    pdict = page.get_text("dict")
    raw_lines: list[tuple[float, float, float, str]] = []
    for block in pdict.get("blocks", []):
        for line in block.get("lines", []):
            spans = line.get("spans", [])
            kept: list[str] = []
            max_sz = 0.0
            for sp in spans:
                sz = float(sp.get("size", 0.0))
                txt = sp.get("text", "")
                if sz >= min_font_size:
                    kept.append(txt)
                    max_sz = max(max_sz, sz)
            joined = "".join(kept).strip()
            if not joined:
                continue
            y0 = float(line["bbox"][1])
            x0 = float(line["bbox"][0])
            x1 = float(line["bbox"][2])
            # Filter footer page numbers
            if y0 > 740 and max_sz <= 11.5 and joined.isdigit():
                continue
            raw_lines.append((round(y0, 1), round(x0, 1), round(x1, 1), joined))

    def join_parts(parts: list[tuple[float, float, str]]) -> str:
        parts.sort(key=lambda p: p[0])
        buf = [parts[0][2]]
        prev_x1 = parts[0][1]
        for x0, x1, txt in parts[1:]:
            gap = x0 - prev_x1
            buf.append((" " if gap >= 3.0 else "") + txt)
            prev_x1 = max(prev_x1, x1)
        return "".join(buf).strip()

    # Group spans on virtually the same y coordinate (within 3pt) into one line
    raw_lines.sort(key=lambda item: (item[0], item[1]))
    merged: list[str] = []
    cur_y: float | None = None
    cur_parts: list[tuple[float, float, str]] = []
    for y, x0, x1, txt in raw_lines:
        if cur_y is None or abs(y - cur_y) <= 3.0:
            if cur_y is None:
                cur_y = y
            cur_parts.append((x0, x1, txt))
        else:
            merged.append(join_parts(cur_parts))
            cur_y = y
            cur_parts = [(x0, x1, txt)]
    if cur_parts:
        merged.append(join_parts(cur_parts))
    return merged


def _parse_nh_questions_with_options(pages: list[pymupdf.Page]) -> dict[int, dict[str, Any]]:
    """Parse printed question numbers and 4 options from N3CB_NH.pdf pages."""
    lines: list[str] = []
    for p in pages:
        lines.extend(extract_clean_pdf_lines(p))

    out: dict[int, dict[str, Any]] = {}
    cur_q: int | None = None
    opts: dict[int, str] = {}

    def flush() -> None:
        nonlocal cur_q, opts
        if cur_q is not None:
            out[cur_q] = {
                "options": [opts.get(i, str(i)) for i in (1, 2, 3, 4)],
                "has_text_options": any(opts.get(i, "").strip() for i in (1, 2, 3, 4)),
            }
        cur_q = None
        opts = {}

    for line in lines:
        norm = normalize_digits_punct(line)
        if norm.startswith("問題"):
            continue
        m_q = re.match(r"^(\d{1,2})\s*番\s*$", norm)
        if m_q:
            flush()
            cur_q = int(m_q.group(1))
            continue
        if cur_q is None:
            continue
        # Lines may contain two options on one row: `1. foo 2. bar`
        matches = list(re.finditer(r"([1-4])\s*[.．]\s*", norm))
        if matches:
            for idx, m in enumerate(matches):
                opt_num = int(m.group(1))
                start = m.end()
                end = matches[idx + 1].start() if idx + 1 < len(matches) else len(norm)
                val = clean_spaces(norm[start:end])
                if val:
                    opts[opt_num] = val
    flush()
    return out


def _parse_da_questions(pages: list[pymupdf.Page], expected_opts: int) -> dict[int, dict[str, Any]]:
    """Parse `N番（正答：K）`, transcript, stem, and option texts (for M3/M4/M5) from Đáp án PDF."""
    lines: list[str] = []
    for p in pages:
        lines.extend(extract_clean_pdf_lines(p))

    out: dict[int, dict[str, Any]] = {}
    cur_q: int | None = None
    cur_ans: int | None = None
    cur_lines: list[str] = []

    q_hdr_re = re.compile(r"^(\d{1,2})\s*番\s*[（(]\s*正答\s*[:：]\s*([1-4])\s*[）)]")

    def finalize_one(qnum: int, ans: int | None, q_lines: list[str]) -> None:
        # Clean out section banners & split inline trailing speaker+option markers (e.g. `...か。F: 1`)
        raw_body = [
            l for l in q_lines
            if not re.match(r"^(?:SCRIPT|Luyện tập|テスト|問題\s*[1-5]|それから|読む時間|問題用紙|一つ選んで)", normalize_digits_punct(l))
        ]
        body: list[str] = []
        for l in raw_body:
            norm_l = normalize_digits_punct(l)
            m_tail = re.match(r"^(.+?[。？?])\s*([FM男女]\s*[:：]\s*[1-4](?:\s+.*)?)$", norm_l)
            if m_tail:
                body.append(m_tail.group(1).strip())
                body.append(m_tail.group(2).strip())
            else:
                body.append(l)
        transcript_ja = "\n".join(body).strip()

        # Extract options when printed in Đáp án (M3: 4 options at end; M4: after F:/M:; M5: after speaker)
        options: list[str] = []
        stem_ja = ""

        # Find option block: lines containing numbered 1..expected_opts
        # Note: sometimes speaker prefix `F: 1 ...` or `M: 1 ...` appears on the line of option 1
        opt_map: dict[int, str] = {}
        first_opt_line_idx: int | None = None
        for idx, raw_l in enumerate(body):
            norm_l = normalize_digits_punct(raw_l)
            # Strip speaker prefix before option 1 (e.g. `F: 1 ...` or `M： 1 ...`)
            norm_clean = re.sub(r"^[FM男女]\s*[:：]\s*", "", norm_l).strip()
            # Check if line starts with option digit 1..expected_opts (with or without inline text)
            m_opt = re.match(r"^([1-4])(?:\s+(.*))?$", norm_clean)
            if m_opt:
                onum = int(m_opt.group(1))
                if onum <= expected_opts and onum not in opt_map:
                    if first_opt_line_idx is None:
                        first_opt_line_idx = idx
                    opt_map[onum] = clean_spaces(m_opt.group(2) or "")
            elif opt_map and len(opt_map) <= expected_opts:
                # Continuation of previous option if not a new speaker or question
                last_k = max(opt_map.keys())
                if not re.match(r"^[FM男女]\s*[:：]", norm_l) and (len(opt_map) < expected_opts or not opt_map[last_k]):
                    opt_map[last_k] = clean_spaces((opt_map[last_k] + " " + norm_l).strip())

        if len(opt_map) == expected_opts:
            options = [opt_map[i] for i in range(1, expected_opts + 1)]

        # Extract stem_ja
        if expected_opts == 3 and first_opt_line_idx is not None:
            # M4 or M5: stem is lines before options (for M5, it's the prompt utterance `M：...`)
            stem_lines = body[:first_opt_line_idx]
            stem_ja = " ".join(clean_spaces(l) for l in stem_lines if clean_spaces(l))
        else:
            # M1, M2, M3: find question sentence ending in `か。` or `か?`
            q_cands = [
                clean_spaces(l) for l in body[: (first_opt_line_idx if first_opt_line_idx is not None else len(body))]
                if re.search(r"(?:か[。？?]?|何ですか[。？?]?|どうしますか[。？?]?)$", clean_spaces(l))
                and not re.match(r"^[FM男女]\s*[:：]", normalize_digits_punct(l))
            ]
            if q_cands:
                stem_ja = q_cands[-1]
            elif body:
                stem_ja = clean_spaces(body[0])

        out[qnum] = {
            "correct_option": ans,
            "stem_ja": stem_ja,
            "options": options,
            "transcript_ja": transcript_ja,
        }

    for line in lines:
        norm = normalize_digits_punct(line)
        m = q_hdr_re.match(norm)
        if m:
            if cur_q is not None:
                finalize_one(cur_q, cur_ans, cur_lines)
            cur_q = int(m.group(1))
            cur_ans = int(m.group(2))
            rest = norm[m.end():].strip()
            cur_lines = [rest] if rest else []
        elif cur_q is not None:
            cur_lines.append(line)

    if cur_q is not None:
        finalize_one(cur_q, cur_ans, cur_lines)

    return out


def _render_pdf_clip(page: pymupdf.Page, rect: pymupdf.Rect, out_path: Path, dpi: int = 200) -> str:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scale = dpi / 72.0
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), clip=rect, alpha=False)
    pix.save(str(out_path))
    return f"/media/images/{out_path.name}"


def _extract_riki_images(nh_doc: pymupdf.Document) -> dict[str, str]:
    """Crop question illustrations at 200 DPI into `data/processed_media/images/`."""
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    img_map: dict[str, str] = {}

    # 1. Test 1 Mondai 1 Q1, Q2 (NH p75), Q3 (NH p76)
    p75 = nh_doc[74]
    img_map["t1_m1_q1"] = _render_pdf_clip(p75, pymupdf.Rect(35, 118, 520, 382), IMAGES_DIR / "riki_t1_m1_q1.png")
    img_map["t1_m1_q2"] = _render_pdf_clip(p75, pymupdf.Rect(35, 442, 520, 666), IMAGES_DIR / "riki_t1_m1_q2.png")
    p76 = nh_doc[75]
    img_map["t1_m1_q3"] = _render_pdf_clip(p76, pymupdf.Rect(35, 68, 520, 290), IMAGES_DIR / "riki_t1_m1_q3.png")

    # 2. Test 1 Mondai 4 Q1..Q4 (NH p80) -> 4 illustrations on right
    p80 = nh_doc[79]
    p80_imgs = sorted(p80.get_image_info(xrefs=True), key=lambda x: x["bbox"][1])
    for idx, info in enumerate(p80_imgs[:4], start=1):
        b = info["bbox"]
        rect = pymupdf.Rect(b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4)
        img_map[f"t1_m4_q{idx}"] = _render_pdf_clip(p80, rect, IMAGES_DIR / f"riki_t1_m4_q{idx}.png")

    # 3. Test 2 Mondai 1 Q5, Q6 (NH p84)
    p84 = nh_doc[83]
    img_map["t2_m1_q5"] = _render_pdf_clip(p84, pymupdf.Rect(35, 68, 540, 295), IMAGES_DIR / "riki_t2_m1_q5.png")
    img_map["t2_m1_q6"] = _render_pdf_clip(p84, pymupdf.Rect(35, 358, 500, 568), IMAGES_DIR / "riki_t2_m1_q6.png")

    # 4. Test 2 Mondai 4 Q1..Q4 (NH p88) -> 4 illustrations on right
    p88 = nh_doc[87]
    p88_imgs = sorted(p88.get_image_info(xrefs=True), key=lambda x: x["bbox"][1])
    for idx, info in enumerate(p88_imgs[:4], start=1):
        b = info["bbox"]
        rect = pymupdf.Rect(b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4)
        img_map[f"t2_m4_q{idx}"] = _render_pdf_clip(p88, rect, IMAGES_DIR / f"riki_t2_m4_q{idx}.png")

    # 5. Bài 14 Drill Mondai 1 Q1 (NH p63), Q7 (NH p64)
    p63 = nh_doc[62]
    img_map["drill_m1_q1"] = _render_pdf_clip(p63, pymupdf.Rect(55, 122, 520, 312), IMAGES_DIR / "riki_drill_m1_q1.png")
    p64 = nh_doc[63]
    img_map["drill_m1_q7"] = _render_pdf_clip(p64, pymupdf.Rect(55, 188, 525, 405), IMAGES_DIR / "riki_drill_m1_q7.png")

    # 6. Bài 17 Drill Mondai 4 Q1..Q10 (NH p69: 3, p70: 3, p71: 4)
    q_idx = 1
    for pno in (69, 70, 71):
        pg = nh_doc[pno - 1]
        imgs = sorted(pg.get_image_info(xrefs=True), key=lambda x: x["bbox"][1])
        for info in imgs:
            b = info["bbox"]
            rect = pymupdf.Rect(b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4)
            img_map[f"drill_m4_q{q_idx}"] = _render_pdf_clip(pg, rect, IMAGES_DIR / f"riki_drill_m4_q{q_idx}.png")
            q_idx += 1

    return img_map


def _is_intro_or_example_track(mp3_path: Path) -> tuple[bool, str]:
    """Use faster-whisper on the opening 22 seconds to reliably skip intro / `例` example tracks."""
    model, _ = get_whisper_model()
    arr = decode_ffmpeg_f32(mp3_path, max_seconds=22.0)
    segs, _ = model.transcribe(arr, language="ja", word_timestamps=True)
    opening = " ".join(s.text.strip() for s in segs)
    norm = normalize_digits_punct(opening)
    # Question tracks begin with `N番` (e.g., `1番`, `一番`, `2番`, `二番`...)
    has_q_marker = bool(re.search(r"(?:^|\s)[1-9一二三四五六七八九]\s*番", norm))
    is_intro = (
        (
            "試験を始めます" in norm
            or "メモを取っても" in norm
            or "問題用紙を開けて" in norm
            or "能力試験" in norm
        )
        or (
            not has_q_marker
            and (
                re.search(r"(?:問題|モン第|もん大|モン代)\s*[1-5一二三四五語]", norm) is not None
                or "何も印刷されていません" in norm
                or "まず質問を聞いてください" in norm
                or "まず話を聞いてください" in norm
                or "まず文を聞いてください" in norm
                or "まず、文を聞いてください" in norm
                or "絵を見ながら質問を聞いてください" in norm
                or "正しい答えを" in norm
            )
        )
    )
    return is_intro, opening


def _natural_num_key(p: Path) -> tuple[int, str]:
    nums = re.findall(r"\d+", p.stem)
    return (int(nums[-1]) if nums else 0, p.name)


def ingest_riki_choukai() -> dict[str, Any]:
    AUDIO_TEST1_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_TEST2_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DRILLS_DIR.mkdir(parents=True, exist_ok=True)
    for stale in AUDIO_DRILLS_DIR.glob("*.mp3"):
        stale.unlink()

    nh_doc = pymupdf.open(RIKI_NH_PDF)
    da_doc = pymupdf.open(RIKI_DA_PDF)
    img_map = _extract_riki_images(nh_doc)

    exams = [
        {
            "exam_key": "riki_choukai_test1",
            "title": "Riki JLPT N3 Choukai Mock Test 1 (Bài 19)",
            "exam_type": "section_pack",
            "is_official_format": 1,
            "description": "Full Riki JLPT N3 Choukai Mock Test 1 (Mondai 1-5, 28 questions) with real audio, cropped illustrations, and full transcripts.",
            "source_path": str(RIKI_NH_PDF),
            "sections": [{"section_code": "choukai", "title": "聴解 (Riki Test 1)", "time_limit_sec": 2400, "order_index": 1}],
        },
        {
            "exam_key": "riki_choukai_test2",
            "title": "Riki JLPT N3 Choukai Mock Test 2 (Bài 20)",
            "exam_type": "section_pack",
            "is_official_format": 1,
            "description": "Full Riki JLPT N3 Choukai Mock Test 2 (Mondai 1-5, 28 questions) with real audio, cropped illustrations, and full transcripts.",
            "source_path": str(RIKI_NH_PDF),
            "sections": [{"section_code": "choukai", "title": "聴解 (Riki Test 2)", "time_limit_sec": 2400, "order_index": 1}],
        },
        {
            "exam_key": "riki_choukai_drills",
            "title": "Riki JLPT N3 Choukai Luyện Tập (Bài 14–18)",
            "exam_type": "skill_drill",
            "is_official_format": 0,
            "description": "Riki N3CB_NH Luyện tập Mondai 1-5 (Bài 14-18) with faster-whisper verified audio clips and transcripts.",
            "source_path": str(RIKI_NH_PDF),
            "sections": [{"section_code": "choukai", "title": "聴解練習 (Bài 14–18)", "time_limit_sec": 2700, "order_index": 1}],
        },
    ]

    passages: list[dict[str, Any]] = []
    questions: list[dict[str, Any]] = []
    skipped_tracks: list[dict[str, str]] = []

    # ---- Test 1 & Test 2 Configuration ----
    test_specs = [
        {
            "exam_key": "riki_choukai_test1",
            "tag": "riki_test1",
            "img_prefix": "t1",
            "audio_src": RIKI_AUDIO_DIR / "Bài 19 File nghe thi thử lần 1",
            "audio_dst": AUDIO_TEST1_DIR,
            "media_prefix": "/media/audio/riki_test1",
            "mondai": {
                1: {"nh_pages": [75, 76], "da_pages": range(103, 108), "expected_q": 6, "exp_opts": 4},
                2: {"nh_pages": [77, 78], "da_pages": range(108, 112), "expected_q": 6, "exp_opts": 4},
                3: {"nh_pages": [79],     "da_pages": range(112, 115), "expected_q": 3, "exp_opts": 4},
                4: {"nh_pages": [80],     "da_pages": range(115, 117), "expected_q": 4, "exp_opts": 3},
                5: {"nh_pages": [81],     "da_pages": range(117, 120), "expected_q": 9, "exp_opts": 3},
            },
        },
        {
            "exam_key": "riki_choukai_test2",
            "tag": "riki_test2",
            "img_prefix": "t2",
            "audio_src": RIKI_AUDIO_DIR / "Bài 20 File nghe thi thử lần",
            "audio_dst": AUDIO_TEST2_DIR,
            "media_prefix": "/media/audio/riki_test2",
            "mondai": {
                1: {"nh_pages": [83, 84], "da_pages": range(121, 126), "expected_q": 6, "exp_opts": 4},
                2: {"nh_pages": [85, 86], "da_pages": range(126, 130), "expected_q": 6, "exp_opts": 4},
                3: {"nh_pages": [87],     "da_pages": range(130, 133), "expected_q": 3, "exp_opts": 4},
                4: {"nh_pages": [88],     "da_pages": range(133, 135), "expected_q": 4, "exp_opts": 3},
                5: {"nh_pages": [89],     "da_pages": range(135, 139), "expected_q": 9, "exp_opts": 3},
            },
        },
    ]

    for spec in test_specs:
        for m_num, m_cfg in spec["mondai"].items():
            nh_parsed = _parse_nh_questions_with_options([nh_doc[p - 1] for p in m_cfg["nh_pages"]])
            da_parsed = _parse_da_questions([da_doc[p - 1] for p in m_cfg["da_pages"]], m_cfg["exp_opts"])

            mondai_dir = spec["audio_src"] / f"Mondai {m_num}"
            tracks = sorted(mondai_dir.glob("*.mp3"), key=lambda p: p.name)
            valid_tracks: list[Path] = []
            for tr in tracks:
                is_intro, opening = _is_intro_or_example_track(tr)
                if is_intro:
                    skipped_tracks.append({"test": spec["tag"], "mondai": f"M{m_num}", "file": tr.name, "opening": opening[:80]})
                else:
                    valid_tracks.append(tr)

            if len(valid_tracks) != m_cfg["expected_q"]:
                raise RuntimeError(
                    f"{spec['tag']} M{m_num}: expected {m_cfg['expected_q']} question tracks, found {len(valid_tracks)}"
                )

            for q_num, tr in enumerate(valid_tracks, start=1):
                dst_name = f"{spec['tag']}_m{m_num}_q{q_num}.mp3"
                dst_path = spec["audio_dst"] / dst_name
                shutil.copy2(tr, dst_path)
                dur_sec = round(len(load_audio_pydub(dst_path)) / 1000.0, 2)

                da_q = da_parsed.get(q_num, {})
                nh_q = nh_parsed.get(q_num, {})
                correct_opt = da_q.get("correct_option")
                transcript_ja = da_q.get("transcript_ja", "")
                stem_ja = da_q.get("stem_ja", "") or f"問題{m_num} {q_num}番"

                if m_num in (4, 5):
                    options = da_q.get("options", [])
                    hide_opt = True
                    if len(options) != 3:
                        raise RuntimeError(f"{spec['tag']} M{m_num} Q{q_num} expected 3 options, got {options}")
                else:
                    hide_opt = False
                    if m_num == 3:
                        options = da_q.get("options", [])
                    elif nh_q.get("has_text_options"):
                        options = nh_q["options"]
                    else:
                        # Picture question (M1 Q1..3 in T1, M1 Q5..6 in T2): options are 1..4 in illustration
                        options = ["1", "2", "3", "4"]
                    if len(options) != 4:
                        raise RuntimeError(f"{spec['tag']} M{m_num} Q{q_num} expected 4 options, got {options}")

                img_key = f"{spec['img_prefix']}_m{m_num}_q{q_num}"
                img_path = img_map.get(img_key)
                passage_key = f"{spec['tag']}_m{m_num}_q{q_num}"
                passages.append({
                    "passage_key": passage_key,
                    "exam_key": spec["exam_key"],
                    "section_code": "choukai",
                    "mondai_number": m_num,
                    "title": f"{spec['exam_key']} - Mondai {m_num} Q{q_num}",
                    "content_ja": "",
                    "content_furigana_html": "",
                    "translation_vi": "",
                    "media_image_path": img_path,
                    "transcript_ja": transcript_ja,
                    "transcript_vi": "",
                })

                chash = compute_content_hash("listening", m_num, f"{spec['tag']}|M{m_num}|Q{q_num}|{stem_ja}", options)
                questions.append({
                    "exam_key": spec["exam_key"],
                    "section_code": "choukai",
                    "passage_key": passage_key,
                    "source_path": str(RIKI_NH_PDF),
                    "skill_domain": "listening",
                    "mondai_number": m_num,
                    "question_number": q_num,
                    "stem_ja": stem_ja,
                    "stem_furigana_html": stem_ja,
                    "options": options,
                    "hide_option_text_in_exam": hide_opt,
                    "star_target_index": None,
                    "star_correct_order": None,
                    "correct_option": correct_opt,
                    "weight": 1.0,
                    "explanation_vi": f"Đáp án đúng: {correct_opt}. Xem transcript ở phần giải thích nghe." if correct_opt else "",
                    "evidence_quote_ja": transcript_ja.splitlines()[1] if len(transcript_ja.splitlines()) > 1 else stem_ja,
                    "audio_path": f"{spec['media_prefix']}/{dst_name}",
                    "audio_duration_sec": dur_sec,
                    "image_path": img_path,
                    "transcript_ja": transcript_ja,
                    "tags": ["riki", spec["tag"], f"mondai_{m_num}"],
                    "status": "active" if correct_opt is not None else "quarantine",
                    "content_hash": chash,
                })

    # ---- Drills: Bài 14..18 (with split_long_choukai_audio) ----
    drill_specs = [
        {"bai": "Bài 14", "mondai": 1, "nh_pages": [63, 64], "da_pages": range(68, 76), "expected_q": 8, "exp_opts": 4},
        {"bai": "Bài 15", "mondai": 2, "nh_pages": [65, 66], "da_pages": range(77, 82), "expected_q": 6, "exp_opts": 4},
        {"bai": "Bài 16", "mondai": 3, "nh_pages": [67, 68], "da_pages": range(83, 92), "expected_q": 8, "exp_opts": 4},
        {"bai": "Bài 17", "mondai": 4, "nh_pages": [69, 70, 71], "da_pages": range(93, 97), "expected_q": 10, "exp_opts": 3},
        {"bai": "Bài 18", "mondai": 5, "nh_pages": [72, 73], "da_pages": range(98, 102), "expected_q": 15, "exp_opts": 3},
    ]

    drill_clips_generated = 0
    for dspec in drill_specs:
        m_num = dspec["mondai"]
        nh_parsed = _parse_nh_questions_with_options([nh_doc[p - 1] for p in dspec["nh_pages"]])
        da_parsed = _parse_da_questions([da_doc[p - 1] for p in dspec["da_pages"]], dspec["exp_opts"])

        bai_dir = RIKI_AUDIO_DIR / dspec["bai"]
        mp3s = sorted(bai_dir.glob("*.mp3"), key=_natural_num_key)
        # Process via split_long_choukai_audio() into data/processed_audio/riki_drills/
        matched_clips: list[dict[str, Any]] = []
        for idx, mp3 in enumerate(mp3s, start=1):
            prefix = f"riki_b{13 + m_num}_m{m_num}_{idx}"
            clips = split_long_choukai_audio(mp3, AUDIO_DRILLS_DIR, prefix)
            drill_clips_generated += len(clips)
            matched_clips.extend(clips)

        # Match first expected_q clips to PDF questions 1..expected_q
        for q_num in range(1, dspec["expected_q"] + 1):
            clip = matched_clips[q_num - 1]
            da_q = da_parsed.get(q_num, {})
            nh_q = nh_parsed.get(q_num, {})
            correct_opt = da_q.get("correct_option")
            transcript_ja = da_q.get("transcript_ja", "") or clip["transcript_ja"]
            stem_ja = da_q.get("stem_ja", "") or f"{dspec['bai']} 問題{m_num} {q_num}番"

            if m_num in (4, 5):
                options = da_q.get("options", [])
                hide_opt = True
                if len(options) != 3:
                    raise RuntimeError(f"Drill {dspec['bai']} M{m_num} Q{q_num} expected 3 options, got {options}")
            else:
                hide_opt = False
                if m_num == 3:
                    options = da_q.get("options", [])
                elif nh_q.get("has_text_options"):
                    options = nh_q["options"]
                else:
                    options = ["1", "2", "3", "4"]
                if len(options) != 4:
                    raise RuntimeError(f"Drill {dspec['bai']} M{m_num} Q{q_num} expected 4 options, got {options}")

            img_key = f"drill_m{m_num}_q{q_num}"
            img_path = img_map.get(img_key)
            passage_key = f"riki_drill_m{m_num}_q{q_num}"
            passages.append({
                "passage_key": passage_key,
                "exam_key": "riki_choukai_drills",
                "section_code": "choukai",
                "mondai_number": m_num,
                "title": f"Riki {dspec['bai']} - Mondai {m_num} Q{q_num}",
                "content_ja": "",
                "content_furigana_html": "",
                "translation_vi": "",
                "media_image_path": img_path,
                "transcript_ja": transcript_ja,
                "transcript_vi": "",
            })

            chash = compute_content_hash("listening", m_num, f"riki_drill|{dspec['bai']}|Q{q_num}|{stem_ja}", options)
            questions.append({
                "exam_key": "riki_choukai_drills",
                "section_code": "choukai",
                "passage_key": passage_key,
                "source_path": str(RIKI_NH_PDF),
                "skill_domain": "listening",
                "mondai_number": m_num,
                "question_number": q_num,
                "stem_ja": stem_ja,
                "stem_furigana_html": stem_ja,
                "options": options,
                "hide_option_text_in_exam": hide_opt,
                "star_target_index": None,
                "star_correct_order": None,
                "correct_option": correct_opt,
                "weight": 1.0,
                "explanation_vi": f"Đáp án đúng: {correct_opt}." if correct_opt else "",
                "evidence_quote_ja": transcript_ja.splitlines()[1] if len(transcript_ja.splitlines()) > 1 else stem_ja,
                "audio_path": f"/media/audio/riki_drills/{clip['clip_name']}",
                "audio_duration_sec": clip["duration_sec"],
                "image_path": img_path,
                "transcript_ja": transcript_ja,
                "tags": ["riki", "riki_drill", dspec["bai"], f"mondai_{m_num}"],
                "status": "active" if correct_opt is not None else "quarantine",
                "content_hash": chash,
            })

    # Also verify split_long_choukai_audio() on a genuine multi-question track (`Bài 5/Sl 17_LT1.mp3`)
    multi_test_src = RIKI_AUDIO_DIR / "Bài 5" / "Sl 17_LT1.mp3"
    multi_split_verification: dict[str, Any] = {}
    if multi_test_src.exists():
        multi_clips = split_long_choukai_audio(multi_test_src, AUDIO_DRILLS_DIR, "verify_b5_sl17_lt1")
        multi_split_verification = {
            "source": str(multi_test_src),
            "clips_count": len(multi_clips),
            "clips": [
                {
                    "clip_name": c["clip_name"],
                    "start_sec": c["start_sec"],
                    "end_sec": c["end_sec"],
                    "duration_sec": c["duration_sec"],
                    "marker": c["marker"],
                }
                for c in multi_clips
            ],
        }

    nh_doc.close()
    da_doc.close()

    return {
        "sources": [
            {"path_or_url": str(RIKI_NH_PDF), "sha256": sha256_file(RIKI_NH_PDF), "source_type": "local_pdf_riki_nh"},
            {"path_or_url": str(RIKI_DA_PDF), "sha256": sha256_file(RIKI_DA_PDF), "source_type": "local_pdf_riki_da"},
        ],
        "exams": exams,
        "passages": passages,
        "questions": questions,
        "meta": {
            "whisper_device": _WHISPER_DEVICE,
            "skipped_intro_example_tracks": skipped_tracks,
            "images_extracted": len(img_map),
            "drill_clips_generated": drill_clips_generated,
            "multi_question_split_verification": multi_split_verification,
        },
    }


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest local CSV/XLSX vocab, smart drills, and Riki Choukai.")
    parser.add_argument("--skip-riki", action="store_true", help="Skip Riki Choukai audio/PDF ingestion.")
    args = parser.parse_args()

    STAGING_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Vocab & Kanji
    vocab_cards, kanji_local, vk_stats = ingest_vocab_and_kanji()
    (STAGING_DIR / "vocab_cards.json").write_text(
        json.dumps(vocab_cards, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (STAGING_DIR / "kanji_local.json").write_text(
        json.dumps(kanji_local, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 2. Smart Reflex Drills
    drills_data = generate_vocab_kanji_drills(vocab_cards)
    (STAGING_DIR / "vocab_kanji_drills.json").write_text(
        json.dumps(drills_data, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 3. Riki Choukai
    riki_data: dict[str, Any] = {}
    if not args.skip_riki:
        riki_data = ingest_riki_choukai()
        (STAGING_DIR / "riki_choukai.json").write_text(
            json.dumps(riki_data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # 4. Manifest
    riki_qs = riki_data.get("questions", [])
    manifest = {
        "worker": "local_vocab_audio",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "staging_dir": str(STAGING_DIR),
        "vocab_kanji": vk_stats,
        "vocab_kanji_drills": {
            "total_questions": len(drills_data["questions"]),
            "active_questions": sum(1 for q in drills_data["questions"] if q["status"] == "active"),
            "by_mondai": drills_data["stats"],
        },
        "riki_choukai": {
            "exams_count": len(riki_data.get("exams", [])),
            "passages_count": len(riki_data.get("passages", [])),
            "total_questions": len(riki_qs),
            "active_questions": sum(1 for q in riki_qs if q["status"] == "active"),
            "quarantine_questions": sum(1 for q in riki_qs if q["status"] == "quarantine"),
            "by_exam": {
                ek: sum(1 for q in riki_qs if q["exam_key"] == ek)
                for ek in ("riki_choukai_test1", "riki_choukai_test2", "riki_choukai_drills")
            },
            "m4_m5_rule_verified": all(
                len(q["options"]) == 3 and q["hide_option_text_in_exam"] is True
                for q in riki_qs if q["mondai_number"] in (4, 5)
            ),
            "m1_m3_rule_verified": all(
                len(q["options"]) == 4 and q["hide_option_text_in_exam"] is False
                for q in riki_qs if q["mondai_number"] in (1, 2, 3)
            ),
            "meta": riki_data.get("meta", {}),
        },
    }
    (STAGING_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
