"""Tier 2 Single Gatekeeper: normalizes, validates, deduplicates, enriches, and loads
all staging shards into data/n3_exam_hub.db, then emits data/ingestion_report.json.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator
from rapidfuzz import fuzz

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STAGING_DIR = PROJECT_ROOT / "data" / "staging"
SCHEMA_PATH = PROJECT_ROOT / "backend" / "database" / "schema.sql"
DB_PATH = PROJECT_ROOT / "data" / "n3_exam_hub.db"
REPORT_PATH = PROJECT_ROOT / "data" / "ingestion_report.json"

VI_ACCENT_MAP = str.maketrans(
    "àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ"
    "ÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬĐÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴ",
    "aaaaaaaaaaaaaaaaadeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyy"
    "AAAAAAAAAAAAAAAAADEEEEEEEEEEEIIIIIOOOOOOOOOOOOOOOOOUUUUUUUUUUUYYYYY",
)


def nfkc(text: Any) -> str:
    if text is None:
        return ""
    return unicodedata.normalize("NFKC", str(text)).strip()


def strip_vi_accents(text: str) -> str:
    return nfkc(text).translate(VI_ACCENT_MAP).lower()


def compute_weight(section_code: str, skill_domain: str, mondai_number: int) -> float:
    if section_code == "moji_goi" or skill_domain in ("kanji", "vocab"):
        return 1.5 if mondai_number == 5 else 1.0
    if section_code == "bunpou_dokkai":
        if skill_domain == "grammar" or mondai_number in (1, 2, 3):
            return 1.5 if mondai_number == 3 else 1.0
        if skill_domain == "reading" or mondai_number >= 4:
            return {4: 2.0, 5: 3.0, 6: 4.0, 7: 3.0}.get(mondai_number, 2.0)
    if section_code == "choukai" or skill_domain == "listening":
        return 2.0 if mondai_number in (1, 2, 3) else 1.0
    return 1.0


class StagedQuestionModel(BaseModel):
    exam_key: str
    section_code: str
    passage_key: str | None = None
    source_path: str = "local_staging"
    skill_domain: str
    mondai_number: int = Field(ge=1, le=10)
    question_number: int = Field(ge=1, default=1)
    stem_ja: str
    stem_furigana_html: str = ""
    options: list[str]
    hide_option_text_in_exam: bool = False
    star_target_index: int | None = None
    star_correct_order: list[int] | None = None
    correct_option: int | None = None
    weight: float = 1.0
    explanation_vi: str = ""
    evidence_quote_ja: str = ""
    audio_path: str | None = None
    audio_start_sec: float | None = None
    audio_end_sec: float | None = None
    image_path: str | None = None
    tags: list[str] = Field(default_factory=list)
    status: str = "active"
    content_hash: str = ""

    @field_validator("section_code")
    @classmethod
    def check_section(cls, v: str) -> str:
        if v not in ("moji_goi", "bunpou_dokkai", "choukai"):
            raise ValueError(f"Invalid section_code: {v}")
        return v

    @field_validator("skill_domain")
    @classmethod
    def check_skill(cls, v: str) -> str:
        if v not in ("kanji", "vocab", "grammar", "reading", "listening", "speaking"):
            raise ValueError(f"Invalid skill_domain: {v}")
        return v


def validate_and_normalize_question(raw: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """Validate with Pydantic & enforce Quarantine Gate rules (never guess correct_option=1)."""
    q = dict(raw)
    q["stem_ja"] = nfkc(q.get("stem_ja", ""))
    q["stem_furigana_html"] = nfkc(q.get("stem_furigana_html", ""))
    q["explanation_vi"] = nfkc(q.get("explanation_vi", ""))
    q["evidence_quote_ja"] = nfkc(q.get("evidence_quote_ja", ""))
    opts = [nfkc(o) for o in (q.get("options") or [])]

    mondai = int(q.get("mondai_number") or 1)
    sec = nfkc(q.get("section_code", ""))
    skill = nfkc(q.get("skill_domain", ""))

    # Enforce Choukai Mondai 4 & 5 3-option rule
    if sec == "choukai" and mondai in (4, 5):
        if len(opts) > 3:
            opts = opts[:3]
        elif len(opts) < 3:
            while len(opts) < 3:
                opts.append(str(len(opts) + 1))
        q["hide_option_text_in_exam"] = True
    else:
        if len(opts) not in (3, 4):
            if len(opts) > 4:
                opts = opts[:4]
            elif len(opts) < 3:
                return None, "invalid_options_count"

    q["options"] = opts
    q["weight"] = compute_weight(sec, skill, mondai)

    corr = q.get("correct_option")
    try:
        corr_int = int(corr) if corr is not None else None
    except (TypeError, ValueError):
        corr_int = None

    status = nfkc(q.get("status") or "active")
    if corr_int is None or not (1 <= corr_int <= len(opts)):
        corr_int = None
        status = "quarantine"

    if not q["stem_ja"] or len(q["stem_ja"]) < 2:
        if sec != "choukai":
            return None, "empty_stem"
        q["stem_ja"] = f"問題{mondai} - {q.get('question_number', 1)}番"

    # Check broken options
    if sum(1 for o in opts if not o) > 1 and not (sec == "choukai" and mondai in (1, 4, 5)):
        status = "quarantine"
        corr_int = None

    q["correct_option"] = corr_int
    q["status"] = "quarantine" if status == "quarantine" else "active"
    if not q.get("content_hash"):
        sig = f"{sec}|{skill}|{mondai}|{q['stem_ja']}|{'|'.join(opts)}"
        q["content_hash"] = hashlib.sha256(sig.encode("utf-8")).hexdigest()[:24]

    try:
        validated = StagedQuestionModel(**q)
        return validated.model_dump(), None
    except Exception as exc:
        return None, str(exc)


def deduplicate_questions(questions: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    """Deduplicate within (skill_domain, mondai_number) using exact hash + rapidfuzz >= 92."""
    kept: list[dict[str, Any]] = []
    seen_hashes: dict[str, int] = {}
    buckets: dict[tuple[str, int], list[tuple[str, int]]] = defaultdict(list)
    dedup_count = 0

    def richness_score(item: dict[str, Any]) -> tuple[int, int, int, int]:
        return (
            1 if item["status"] == "active" else 0,
            1 if item.get("audio_path") else 0,
            len(item.get("explanation_vi") or ""),
            len(item.get("stem_furigana_html") or ""),
        )

    for q in questions:
        # Never dedup across official 26DE / mock exam sections that belong to distinct exams
        # unless exact same exam_key, OR within drill banks!
        is_mock_exam = str(q["exam_key"]).startswith(("26de_", "riki_choukai_test", "tts_choukai_", "de_n3_"))
        ch = q["content_hash"]
        if ch in seen_hashes and not is_mock_exam:
            idx = seen_hashes[ch]
            if richness_score(q) > richness_score(kept[idx]):
                kept[idx] = q
            dedup_count += 1
            continue

        key = (q["skill_domain"], q["mondai_number"])
        norm_text = f"{q['stem_ja']} || {' | '.join(q['options'])}"

        matched_idx = None
        if not is_mock_exam and len(norm_text) >= 12:
            for prev_text, k_idx in buckets[key]:
                if abs(len(prev_text) - len(norm_text)) > 25:
                    continue
                if fuzz.ratio(prev_text, norm_text) >= 92.0:
                    matched_idx = k_idx
                    break

        if matched_idx is not None:
            if richness_score(q) > richness_score(kept[matched_idx]):
                kept[matched_idx] = q
            dedup_count += 1
            continue

        new_idx = len(kept)
        kept.append(q)
        if not is_mock_exam:
            seen_hashes[ch] = new_idx
            buckets[key].append((norm_text, new_idx))

    return kept, dedup_count


def build_vocab_lookup(vocab_list: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    lut: dict[str, dict[str, Any]] = {}
    for v in vocab_list:
        w = v.get("word_ja", "")
        if w and w not in lut:
            lut[w] = v
    return lut


def enrich_explanation(q: dict[str, Any], passage_map: dict[str, dict[str, Any]], vocab_lut: dict[str, dict[str, Any]]) -> None:
    if q.get("explanation_vi"):
        return
    if q["status"] != "active" or not q.get("correct_option"):
        return
    opts = q["options"]
    ans_idx = q["correct_option"] - 1
    ans_text = opts[ans_idx] if 0 <= ans_idx < len(opts) else ""
    skill = q["skill_domain"]
    mondai = q["mondai_number"]

    # Try dictionary match on answer or underlined target
    info_hint = ""
    for cand in [ans_text]:
        if cand in vocab_lut:
            v = vocab_lut[cand]
            hv = f" [Hán Việt: {v['han_viet']}]" if v.get("han_viet") else ""
            mv = v.get("meaning_vi") or v.get("meaning_en") or ""
            if mv:
                info_hint = f" ({cand}{hv}: {mv[:120]})"
            break

    if skill == "kanji" and mondai == 1:
        q["explanation_vi"] = f"Đáp án đúng là ({q['correct_option']}) {ans_text}{info_hint}. Chú ý phân biệt trường âm, âm đục và biến âm Kanji."
    elif skill == "kanji" and mondai == 2:
        q["explanation_vi"] = f"Đáp án đúng là ({q['correct_option']}) {ans_text}{info_hint}. Kiểm tra chính xác bộ thủ và nghĩa Hán tự phù hợp ngữ cảnh."
    elif skill == "vocab" and mondai == 3:
        q["explanation_vi"] = f"Từ cần điền đúng ngữ cảnh là ({q['correct_option']}) {ans_text}{info_hint}."
    elif skill == "vocab" and mondai == 4:
        q["explanation_vi"] = f"Từ đồng nghĩa chính xác là ({q['correct_option']}) {ans_text}{info_hint}."
    elif skill == "vocab" and mondai == 5:
        q["explanation_vi"] = f"Câu dùng từ tự nhiên và đúng kết hợp từ (collocation) là ({q['correct_option']}) {ans_text}."
    elif skill == "grammar" and mondai == 2:
        q["explanation_vi"] = f"Mảnh đứng tại vị trí ★ là ({q['correct_option']}) {ans_text}. Kiểm tra trật tự bổ nghĩa danh từ và trợ từ nối trong câu."
    elif skill == "grammar":
        q["explanation_vi"] = f"Cấu trúc ngữ pháp phù hợp nhất là ({q['correct_option']}) {ans_text}."
    elif skill == "reading":
        ev = q.get("evidence_quote_ja") or ""
        if ev:
            q["explanation_vi"] = f"Đáp án đúng là ({q['correct_option']}) {ans_text}. Dẫn chứng trong bài: 「{ev[:120]}」"
        else:
            q["explanation_vi"] = f"Đáp án đúng là ({q['correct_option']}) {ans_text} (đối chiếu nội dung bài đọc)."
    elif skill == "listening":
        q["explanation_vi"] = f"Đáp án đúng là ({q['correct_option']}) {ans_text}. Nghe kỹ phần kịch bản hội thoại và từ khóa chuyển ý."


def load_all_staging() -> dict[str, Any]:
    sources: dict[str, dict[str, Any]] = {}
    exams_by_key: dict[str, dict[str, Any]] = {}
    passages_by_key: dict[str, dict[str, Any]] = {}
    raw_questions: list[dict[str, Any]] = []

    def add_source(path_or_url: str, sha256: str = "", source_type: str = "local_file", meta: dict | None = None) -> None:
        key = nfkc(path_or_url)
        if key and key not in sources:
            sources[key] = {
                "path_or_url": key,
                "sha256": sha256 or "",
                "source_type": source_type or "local_file",
                "meta_json": json.dumps(meta or {}, ensure_ascii=False),
            }

    # 1. Load local_exams/*.json
    for fname in ["exams_26de.json", "exams_other_and_ocr.json", "vdj_drills.json"]:
        fpath = STAGING_DIR / "local_exams" / fname
        if not fpath.exists():
            continue
        data = json.loads(fpath.read_text(encoding="utf-8"))
        if "source" in data and isinstance(data["source"], dict):
            s = data["source"]
            add_source(s.get("path_or_url", fname), s.get("sha256", ""), s.get("source_type", "pdf_text"))
        for s in data.get("sources", []):
            add_source(s.get("path_or_url", fname), s.get("sha256", ""), s.get("source_type", "pdf_text"))
        for ex in data.get("exams", []):
            ek = nfkc(ex["exam_key"])
            ex_copy = dict(ex)
            ex_copy["exam_key"] = ek
            exams_by_key[ek] = ex_copy
        for p in data.get("passages", []):
            pk = nfkc(p["passage_key"])
            p_copy = dict(p)
            p_copy["passage_key"] = pk
            p_copy["exam_key"] = nfkc(p["exam_key"])
            passages_by_key[pk] = p_copy
        raw_questions.extend(data.get("questions", []))

    # 2. Load local_vocab_audio/vocab_kanji_drills.json & riki_choukai.json
    for fname in ["vocab_kanji_drills.json", "riki_choukai.json"]:
        fpath = STAGING_DIR / "local_vocab_audio" / fname
        if not fpath.exists():
            continue
        data = json.loads(fpath.read_text(encoding="utf-8"))
        for s in data.get("sources", []):
            add_source(s.get("path_or_url", fname), s.get("sha256", ""), s.get("source_type", "local"))
        for ex in data.get("exams", []):
            ek = nfkc(ex["exam_key"])
            ex_copy = dict(ex)
            ex_copy["exam_key"] = ek
            exams_by_key[ek] = ex_copy
        for p in data.get("passages", []):
            pk = nfkc(p["passage_key"])
            p_copy = dict(p)
            p_copy["passage_key"] = pk
            p_copy["exam_key"] = nfkc(p["exam_key"])
            passages_by_key[pk] = p_copy
        raw_questions.extend(data.get("questions", []))

    # 3. Load web_research/tts_choukai_mocks.json
    tts_path = STAGING_DIR / "web_research" / "tts_choukai_mocks.json"
    if tts_path.exists():
        add_source("edge-tts://n3-choukai-synthesized", "", "tts_synthesized")
        tts_mocks = json.loads(tts_path.read_text(encoding="utf-8"))
        for idx, mock in enumerate(tts_mocks, start=1):
            ek = f"tts_choukai_mock_{idx}"
            exams_by_key[ek] = {
                "exam_key": ek,
                "title": nfkc(mock["exam_title"]),
                "exam_type": "section_pack",
                "is_official_format": 1,
                "description": nfkc(mock.get("description", "")),
                "source_path": "edge-tts://n3-choukai-synthesized",
                "sections": [
                    {
                        "section_code": "choukai",
                        "title": "聴解 (Nghe hiểu)",
                        "time_limit_sec": int(mock.get("time_limit_sec", 2400)),
                        "order_index": 3,
                    }
                ],
            }
            for q in mock.get("questions", []):
                pk = f"{ek}_m{q['mondai_number']}_q{q['question_number']}"
                passages_by_key[pk] = {
                    "passage_key": pk,
                    "exam_key": ek,
                    "section_code": "choukai",
                    "mondai_number": int(q["mondai_number"]),
                    "title": f"Mondai {q['mondai_number']} - Câu {q['question_number']}",
                    "content_ja": "",
                    "content_furigana_html": "",
                    "translation_vi": "",
                    "media_image_path": None,
                    "transcript_ja": nfkc(q.get("transcript_ja", "")),
                    "transcript_vi": nfkc(q.get("transcript_vi", "")),
                }
                q_copy = dict(q)
                q_copy["exam_key"] = ek
                q_copy["passage_key"] = pk
                q_copy["source_path"] = "edge-tts://n3-choukai-synthesized"
                raw_questions.append(q_copy)

    # 4. Load Vocab, Kanji, Grammar
    local_vocab = json.loads((STAGING_DIR / "local_vocab_audio" / "vocab_cards.json").read_text(encoding="utf-8"))
    jmdict_vocab = json.loads((STAGING_DIR / "web_research" / "jmdict_vocab.json").read_text(encoding="utf-8"))
    kanji_merged = json.loads((STAGING_DIR / "web_research" / "kanji_merged.json").read_text(encoding="utf-8"))
    kanji_local = json.loads((STAGING_DIR / "local_vocab_audio" / "kanji_local.json").read_text(encoding="utf-8"))
    grammar_web = json.loads((STAGING_DIR / "web_research" / "grammar_n3_web.json").read_text(encoding="utf-8"))
    grammar_local = json.loads((STAGING_DIR / "local_exams" / "grammar_local.json").read_text(encoding="utf-8")).get("grammar_points", [])

    add_source("https://github.com/scriptin/jmdict-simplified", "", "web_dataset")
    add_source("https://github.com/trungnt2910/KanjiDictVN", "", "web_dataset")
    add_source("https://github.com/KanjiVG/kanjivg", "", "web_dataset")
    add_source("https://raw.githubusercontent.com/jamsinclair/open-anki-jlpt-decks/main/src/n3.csv", "", "web_dataset")

    return {
        "sources": sources,
        "exams_by_key": exams_by_key,
        "passages_by_key": passages_by_key,
        "raw_questions": raw_questions,
        "local_vocab": local_vocab,
        "jmdict_vocab": jmdict_vocab,
        "kanji_merged": kanji_merged,
        "kanji_local": kanji_local,
        "grammar_web": grammar_web,
        "grammar_local": grammar_local,
    }


def merge_vocab(local_vocab: list[dict], jmdict_vocab: list[dict]) -> list[dict]:
    merged: dict[tuple[str, str], dict] = {}
    for v in local_vocab:
        w = nfkc(v.get("word_ja", ""))
        r = nfkc(v.get("reading_kana", "")) or w
        if not w:
            continue
        hv = nfkc(v.get("han_viet", ""))
        merged[(w, r)] = {
            "word_ja": w,
            "reading_kana": r,
            "romaji": nfkc(v.get("romaji", "")),
            "han_viet": hv,
            "han_viet_ascii": nfkc(v.get("han_viet_ascii", "")) or strip_vi_accents(hv),
            "meaning_vi": nfkc(v.get("meaning_vi", "")),
            "meaning_en": nfkc(v.get("meaning_en", "")),
            "example_ja": nfkc(v.get("example_ja", "")),
            "example_vi": nfkc(v.get("example_vi", "")),
            "pos_tags": nfkc(v.get("pos_tags", "")),
            "category_tags": nfkc(v.get("category_tags", "")),
            "audio_path": v.get("audio_path"),
            "example_audio_path": v.get("example_audio_path"),
            "jlpt_level": nfkc(v.get("jlpt_level", "N3")) or "N3",
        }

    for v in jmdict_vocab:
        w = nfkc(v.get("word_ja", ""))
        r = nfkc(v.get("reading_kana", "")) or w
        if not w:
            continue
        key = (w, r)
        if key in merged:
            if not merged[key]["meaning_en"]:
                merged[key]["meaning_en"] = nfkc(v.get("meaning_en", ""))
            if not merged[key]["pos_tags"]:
                merged[key]["pos_tags"] = nfkc(v.get("pos_tags", ""))
            if not merged[key]["romaji"]:
                merged[key]["romaji"] = nfkc(v.get("romaji", ""))
        else:
            merged[key] = {
                "word_ja": w,
                "reading_kana": r,
                "romaji": nfkc(v.get("romaji", "")),
                "han_viet": "",
                "han_viet_ascii": "",
                "meaning_vi": "",
                "meaning_en": nfkc(v.get("meaning_en", "")),
                "example_ja": "",
                "example_vi": "",
                "pos_tags": nfkc(v.get("pos_tags", "")),
                "category_tags": nfkc(v.get("category_tags", "")),
                "audio_path": None,
                "example_audio_path": None,
                "jlpt_level": nfkc(v.get("jlpt_level", "")),
            }
    return list(merged.values())


def merge_kanji(kanji_merged: list[dict], kanji_local: list[dict]) -> list[dict]:
    by_lit: dict[str, dict] = {}
    for k in kanji_merged:
        lit = nfkc(k.get("literal", ""))
        if not lit:
            continue
        hv = nfkc(k.get("han_viet", ""))
        by_lit[lit] = {
            "literal": lit,
            "han_viet": hv,
            "han_viet_ascii": nfkc(k.get("han_viet_ascii", "")) or strip_vi_accents(hv),
            "onyomi": [nfkc(x) for x in (k.get("onyomi") or [])],
            "kunyomi": [nfkc(x) for x in (k.get("kunyomi") or [])],
            "radical": nfkc(k.get("radical", "")),
            "stroke_count": int(k.get("stroke_count") or 0),
            "jlpt_level": nfkc(k.get("jlpt_level", "")),
            "meaning_vi": nfkc(k.get("meaning_vi", "")),
            "meaning_en": nfkc(k.get("meaning_en", "")),
            "svg_paths": list(k.get("svg_paths") or []),
            "examples": list(k.get("examples") or []),
        }
    for kl in kanji_local:
        lit = nfkc(kl.get("literal", ""))
        if not lit:
            continue
        if lit in by_lit:
            cur = by_lit[lit]
            if not cur["han_viet"] and kl.get("han_viet"):
                cur["han_viet"] = nfkc(kl["han_viet"])
                cur["han_viet_ascii"] = strip_vi_accents(cur["han_viet"])
            if not cur["meaning_vi"] and kl.get("meaning_vi"):
                cur["meaning_vi"] = nfkc(kl["meaning_vi"])
            if not cur["examples"] and kl.get("examples"):
                cur["examples"] = kl["examples"][:6]
        else:
            hv = nfkc(kl.get("han_viet", ""))
            by_lit[lit] = {
                "literal": lit,
                "han_viet": hv,
                "han_viet_ascii": strip_vi_accents(hv),
                "onyomi": kl.get("onyomi") or [],
                "kunyomi": kl.get("kunyomi") or [],
                "radical": nfkc(kl.get("radical", "")),
                "stroke_count": int(kl.get("stroke_count") or 0),
                "jlpt_level": nfkc(kl.get("jlpt_level", "N3")),
                "meaning_vi": nfkc(kl.get("meaning_vi", "")),
                "meaning_en": nfkc(kl.get("meaning_en", "")),
                "svg_paths": [],
                "examples": kl.get("examples") or [],
            }
    return list(by_lit.values())


def merge_grammar(grammar_web: list[dict], grammar_local: list[dict]) -> list[dict]:
    by_pat: dict[str, dict] = {}
    for g in grammar_web + grammar_local:
        pat = nfkc(g.get("pattern_ja", ""))
        if not pat:
            continue
        if pat not in by_pat:
            by_pat[pat] = {
                "pattern_ja": pat,
                "reading_kana": nfkc(g.get("reading_kana", "")),
                "meaning_vi": nfkc(g.get("meaning_vi", "")),
                "formation_rule": nfkc(g.get("formation_rule", "")),
                "explanation_vi": nfkc(g.get("explanation_vi", "")),
                "examples": g.get("examples") or [],
                "jlpt_level": nfkc(g.get("jlpt_level", "N3")) or "N3",
            }
        else:
            cur = by_pat[pat]
            if len(nfkc(g.get("explanation_vi", ""))) > len(cur["explanation_vi"]):
                cur["explanation_vi"] = nfkc(g.get("explanation_vi", ""))
            if len(g.get("examples") or []) > len(cur["examples"]):
                cur["examples"] = g["examples"]
    return list(by_pat.values())


def assemble_full_mocks(
    exams_by_key: dict[str, dict],
    passages_by_key: dict[str, dict],
    questions: list[dict],
) -> tuple[dict[str, dict], dict[str, dict], list[dict]]:
    """Pair 4 clean 26DE written exams with 4 real Choukai listening packs into 4 Full Mock N3 exams."""
    pairings = [
        ("full_mock_01", "JLPT N3 Full Mock #01 (Đề 12 + Riki Nghe Test 1)", "26de_n3-12", "riki_choukai_test1"),
        ("full_mock_02", "JLPT N3 Full Mock #02 (Đề 23 + Riki Nghe Test 2)", "26de_n3-23", "riki_choukai_test2"),
        ("full_mock_03", "JLPT N3 Full Mock #03 (Đề 10 + Choukai Audio A)", "26de_n3-10", "tts_choukai_mock_1"),
        ("full_mock_04", "JLPT N3 Full Mock #04 (Đề 09 + Choukai Audio B)", "26de_n3-9", "tts_choukai_mock_2"),
    ]
    consumed_keys: set[str] = set()
    q_by_exam: dict[str, list[dict]] = defaultdict(list)
    for q in questions:
        q_by_exam[q["exam_key"]].append(q)

    for full_key, full_title, written_key, listen_key in pairings:
        if written_key not in exams_by_key or listen_key not in exams_by_key:
            continue
        consumed_keys.add(written_key)
        consumed_keys.add(listen_key)

        exams_by_key[full_key] = {
            "exam_key": full_key,
            "title": full_title,
            "exam_type": "full_mock",
            "is_official_format": 1,
            "description": f"Đề thi thử JLPT N3 chuẩn 3 phần (140 phút): {written_key} + {listen_key}",
            "source_path": exams_by_key[written_key].get("source_path", "local_staging"),
            "sections": [
                {"section_code": "moji_goi", "title": "言語知識（文字・語彙）", "time_limit_sec": 1800, "order_index": 1},
                {"section_code": "bunpou_dokkai", "title": "言語知識（文法）・読解", "time_limit_sec": 4200, "order_index": 2},
                {"section_code": "choukai", "title": "聴解 (Nghe hiểu)", "time_limit_sec": 2400, "order_index": 3},
            ],
        }

        # Re-point passages and questions from the pair into full_key (avoiding duplicating section packs)
        for pk, p in list(passages_by_key.items()):
            if p["exam_key"] in (written_key, listen_key):
                p["exam_key"] = full_key
        for q in q_by_exam[written_key] + q_by_exam[listen_key]:
            q["exam_key"] = full_key

    # Remove consumed raw exam shells so only clean full_mocks + remaining section_packs/skill_drills remain
    for ck in consumed_keys:
        exams_by_key.pop(ck, None)

    # Downgrade any non-paired 2-section or audio-less exam to 'section_pack'
    # so 'full_mock' strictly means 3 full active sections (written + playable audio listening).
    paired_keys = {k for k, _, _, _ in pairings}
    for ek, ex in exams_by_key.items():
        if ek not in paired_keys and ex.get("exam_type") == "full_mock":
            ex["exam_type"] = "section_pack"

    return exams_by_key, passages_by_key, questions


def main() -> None:
    print("Gatekeeper: loading all staging shards...")
    staged = load_all_staging()

    valid_questions: list[dict] = []
    rejected_reasons: dict[str, int] = defaultdict(int)
    for rq in staged["raw_questions"]:
        vq, err = validate_and_normalize_question(rq)
        if vq is None:
            rejected_reasons[err or "unknown"] += 1
        else:
            valid_questions.append(vq)

    deduped_questions, dedup_count = deduplicate_questions(valid_questions)
    merged_vocab = merge_vocab(staged["local_vocab"], staged["jmdict_vocab"])
    merged_kanji = merge_kanji(staged["kanji_merged"], staged["kanji_local"])
    merged_grammar = merge_grammar(staged["grammar_web"], staged["grammar_local"])

    vocab_lut = build_vocab_lookup(merged_vocab)
    for q in deduped_questions:
        enrich_explanation(q, staged["passages_by_key"], vocab_lut)

    exams_by_key, passages_by_key, final_questions = assemble_full_mocks(
        staged["exams_by_key"], staged["passages_by_key"], deduped_questions
    )

    # Ensure every question's exam_key & section exists
    q_per_exam_sec: dict[tuple[str, str], int] = defaultdict(int)
    for q in final_questions:
        q_per_exam_sec[(q["exam_key"], q["section_code"])] += 1

    # Rebuild SQLite DB cleanly inside single Gatekeeper transaction
    if DB_PATH.exists():
        DB_PATH.unlink()
    for wal_ext in ("-wal", "-shm"):
        wp = Path(str(DB_PATH) + wal_ext)
        if wp.exists():
            wp.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    with conn:
        # 1. Sources
        source_id_map: dict[str, int] = {}
        for sp, sdata in staged["sources"].items():
            cur = conn.execute(
                "INSERT INTO sources (path_or_url, sha256, source_type, meta_json) VALUES (?, ?, ?, ?)",
                (sdata["path_or_url"], sdata["sha256"], sdata["source_type"], sdata["meta_json"]),
            )
            source_id_map[sp] = cur.lastrowid

        # 2. Exams & Sections
        exam_id_map: dict[str, int] = {}
        section_id_map: dict[tuple[str, str], int] = {}
        sec_defaults = {
            "moji_goi": ("言語知識（文字・語彙）", 1800, 1),
            "bunpou_dokkai": ("言語知識（文法）・読解", 4200, 2),
            "choukai": ("聴解 (Nghe hiểu)", 2400, 3),
        }

        for ek, ex in exams_by_key.items():
            # Skip empty exam shells with 0 questions
            total_q_in_ex = sum(cnt for (e2, _), cnt in q_per_exam_sec.items() if e2 == ek)
            if total_q_in_ex == 0:
                continue
            sid = source_id_map.get(nfkc(ex.get("source_path", "")))
            cur = conn.execute(
                "INSERT INTO exams (title, exam_type, is_official_format, description, source_id) VALUES (?, ?, ?, ?, ?)",
                (nfkc(ex["title"]), ex["exam_type"], int(ex.get("is_official_format", 0)), nfkc(ex.get("description", "")), sid),
            )
            eid = cur.lastrowid
            exam_id_map[ek] = eid

            declared_secs = {s["section_code"]: s for s in ex.get("sections", [])}
            for sc in ("moji_goi", "bunpou_dokkai", "choukai"):
                if q_per_exam_sec.get((ek, sc), 0) == 0 and sc not in declared_secs:
                    continue
                if q_per_exam_sec.get((ek, sc), 0) == 0:
                    continue
                smeta = declared_secs.get(sc, {})
                d_title, d_time, d_ord = sec_defaults[sc]
                scur = conn.execute(
                    "INSERT INTO sections (exam_id, section_code, title, time_limit_sec, order_index) VALUES (?, ?, ?, ?, ?)",
                    (eid, sc, nfkc(smeta.get("title") or d_title), int(smeta.get("time_limit_sec") or d_time), int(smeta.get("order_index") or d_ord)),
                )
                section_id_map[(ek, sc)] = scur.lastrowid

        # 3. Passages
        passage_id_map: dict[str, int] = {}
        for pk, p in passages_by_key.items():
            sec_id = section_id_map.get((p["exam_key"], p["section_code"]))
            if not sec_id:
                continue
            cur = conn.execute(
                """INSERT INTO passages (
                    section_id, mondai_number, title, content_ja, content_furigana_html,
                    translation_vi, media_image_path, transcript_ja, transcript_vi
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    sec_id,
                    int(p.get("mondai_number") or 1),
                    nfkc(p.get("title", "")),
                    nfkc(p.get("content_ja", "")),
                    nfkc(p.get("content_furigana_html", "")),
                    nfkc(p.get("translation_vi", "")),
                    p.get("media_image_path"),
                    nfkc(p.get("transcript_ja", "")),
                    nfkc(p.get("transcript_vi", "")),
                ),
            )
            passage_id_map[pk] = cur.lastrowid

        # 4. Questions
        for q in final_questions:
            sec_id = section_id_map.get((q["exam_key"], q["section_code"]))
            if not sec_id:
                continue
            pid = passage_id_map.get(nfkc(q.get("passage_key") or "")) if q.get("passage_key") else None
            sid = source_id_map.get(nfkc(q.get("source_path", "")))
            conn.execute(
                """INSERT INTO questions (
                    section_id, passage_id, source_id, skill_domain, mondai_number, question_number,
                    stem_ja, stem_furigana_html, options_json, hide_option_text_in_exam,
                    star_target_index, star_correct_order_json, correct_option, weight,
                    explanation_vi, evidence_quote_ja, audio_path, audio_start_sec, audio_end_sec,
                    image_path, tags_json, status, content_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    sec_id,
                    pid,
                    sid,
                    q["skill_domain"],
                    q["mondai_number"],
                    q["question_number"],
                    q["stem_ja"],
                    q["stem_furigana_html"],
                    json.dumps(q["options"], ensure_ascii=False),
                    1 if q["hide_option_text_in_exam"] else 0,
                    q["star_target_index"],
                    json.dumps(q["star_correct_order"]) if q["star_correct_order"] else None,
                    q["correct_option"],
                    q["weight"],
                    q["explanation_vi"],
                    q["evidence_quote_ja"],
                    q["audio_path"],
                    q["audio_start_sec"],
                    q["audio_end_sec"],
                    q["image_path"],
                    json.dumps(q["tags"], ensure_ascii=False),
                    q["status"],
                    q["content_hash"],
                ),
            )

        # 5. Vocab + FTS5
        for v in merged_vocab:
            cur = conn.execute(
                """INSERT INTO vocab_cards (
                    word_ja, reading_kana, romaji, han_viet, han_viet_ascii,
                    meaning_vi, meaning_en, example_ja, example_vi,
                    pos_tags, category_tags, audio_path, example_audio_path, jlpt_level
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    v["word_ja"], v["reading_kana"], v["romaji"], v["han_viet"], v["han_viet_ascii"],
                    v["meaning_vi"], v["meaning_en"], v["example_ja"], v["example_vi"],
                    v["pos_tags"], v["category_tags"], v["audio_path"], v["example_audio_path"], v["jlpt_level"],
                ),
            )
            vid = cur.lastrowid
            conn.execute(
                """INSERT INTO dict_vocab_fts (
                    vocab_id, word_ja, reading_kana, romaji, han_viet, han_viet_ascii, meaning_vi, meaning_en
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (vid, v["word_ja"], v["reading_kana"], v["romaji"], v["han_viet"], v["han_viet_ascii"], v["meaning_vi"], v["meaning_en"]),
            )

        # 6. Kanji + FTS5
        for k in merged_kanji:
            cur = conn.execute(
                """INSERT INTO kanji_entries (
                    literal, han_viet, han_viet_ascii, onyomi_json, kunyomi_json,
                    radical, stroke_count, jlpt_level, meaning_vi, meaning_en,
                    svg_paths_json, examples_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    k["literal"], k["han_viet"], k["han_viet_ascii"],
                    json.dumps(k["onyomi"], ensure_ascii=False),
                    json.dumps(k["kunyomi"], ensure_ascii=False),
                    k["radical"], k["stroke_count"], k["jlpt_level"],
                    k["meaning_vi"], k["meaning_en"],
                    json.dumps(k["svg_paths"], ensure_ascii=False),
                    json.dumps(k["examples"], ensure_ascii=False),
                ),
            )
            kid = cur.lastrowid
            conn.execute(
                """INSERT INTO dict_kanji_fts (
                    kanji_id, literal, han_viet, han_viet_ascii, onyomi, kunyomi, meaning_vi, meaning_en
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    kid, k["literal"], k["han_viet"], k["han_viet_ascii"],
                    " ".join(k["onyomi"]), " ".join(k["kunyomi"]),
                    k["meaning_vi"], k["meaning_en"],
                ),
            )

        # 7. Grammar + FTS5
        for g in merged_grammar:
            cur = conn.execute(
                """INSERT INTO grammar_points (
                    pattern_ja, reading_kana, meaning_vi, formation_rule, explanation_vi, examples_json, jlpt_level
                ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    g["pattern_ja"], g["reading_kana"], g["meaning_vi"],
                    g["formation_rule"], g["explanation_vi"],
                    json.dumps(g["examples"], ensure_ascii=False), g["jlpt_level"],
                ),
            )
            gid = cur.lastrowid
            conn.execute(
                """INSERT INTO dict_grammar_fts (
                    grammar_id, pattern_ja, meaning_vi, formation_rule, explanation_vi
                ) VALUES (?, ?, ?, ?, ?)""",
                (gid, g["pattern_ja"], g["meaning_vi"], g["formation_rule"], g["explanation_vi"]),
            )

    # Audit queries directly from committed SQLite DB
    exam_counts = dict(conn.execute("SELECT exam_type, COUNT(*) FROM exams GROUP BY exam_type").fetchall())
    status_counts = dict(conn.execute("SELECT status, COUNT(*) FROM questions GROUP BY status").fetchall())
    mondai_rows = conn.execute(
        """SELECT s.section_code, q.skill_domain, q.mondai_number, q.status, COUNT(*)
           FROM questions q JOIN sections s ON q.section_id = s.id
           GROUP BY s.section_code, q.skill_domain, q.mondai_number, q.status
           ORDER BY s.section_code, q.mondai_number"""
    ).fetchall()
    mondai_breakdown: dict[str, dict[str, int]] = {}
    for sec_code, sk, mnum, st, cnt in mondai_rows:
        key = f"{sec_code}:{sk}:M{mnum}"
        mondai_breakdown.setdefault(key, {"active": 0, "quarantine": 0})
        mondai_breakdown[key][st] = cnt

    totals = {
        "sources": conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
        "exams_total": conn.execute("SELECT COUNT(*) FROM exams").fetchone()[0],
        "full_mocks": exam_counts.get("full_mock", 0),
        "section_packs": exam_counts.get("section_pack", 0),
        "skill_drills": exam_counts.get("skill_drill", 0),
        "sections": conn.execute("SELECT COUNT(*) FROM sections").fetchone()[0],
        "passages": conn.execute("SELECT COUNT(*) FROM passages").fetchone()[0],
        "questions_total": sum(status_counts.values()),
        "questions_active": status_counts.get("active", 0),
        "questions_quarantine": status_counts.get("quarantine", 0),
        "questions_with_audio": conn.execute("SELECT COUNT(*) FROM questions WHERE audio_path IS NOT NULL").fetchone()[0],
        "vocab_cards": conn.execute("SELECT COUNT(*) FROM vocab_cards").fetchone()[0],
        "vocab_with_audio": conn.execute("SELECT COUNT(*) FROM vocab_cards WHERE audio_path IS NOT NULL").fetchone()[0],
        "kanji_entries": conn.execute("SELECT COUNT(*) FROM kanji_entries").fetchone()[0],
        "kanji_with_svg": conn.execute("SELECT COUNT(*) FROM kanji_entries WHERE svg_paths_json != '[]'").fetchone()[0],
        "grammar_points": conn.execute("SELECT COUNT(*) FROM grammar_points").fetchone()[0],
    }

    full_mock_details = []
    for row in conn.execute("SELECT id, title FROM exams WHERE exam_type='full_mock' ORDER BY id").fetchall():
        secs = conn.execute(
            """SELECT s.section_code, s.time_limit_sec, COUNT(q.id)
               FROM sections s LEFT JOIN questions q ON q.section_id = s.id AND q.status='active'
               WHERE s.exam_id = ? GROUP BY s.id ORDER BY s.order_index""",
            (row[0],),
        ).fetchall()
        full_mock_details.append({
            "exam_id": row[0],
            "title": row[1],
            "sections": {s[0]: {"time_limit_sec": s[1], "active_questions": s[2]} for s in secs},
        })

    conn.close()

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "database_path": str(DB_PATH),
        "totals": totals,
        "full_mocks": full_mock_details,
        "mondai_breakdown": mondai_breakdown,
        "deduplicated_questions_removed": dedup_count,
        "rejected_malformed": dict(rejected_reasons),
        "sources_list": sorted(staged["sources"].keys()),
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Gatekeeper DONE! Totals:", json.dumps(totals, ensure_ascii=False))
    print("Full Mocks:", json.dumps(full_mock_details, ensure_ascii=False))


if __name__ == "__main__":
    main()
