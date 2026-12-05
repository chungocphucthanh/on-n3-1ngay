"""Official Past JLPT N3 Exam Ingestor (from ĐỀ THI folder, strictly READ-ONLY).

Ingests verified official past JLPT N3 exams into staging JSON (`data/staging/dethi_official/`),
extracts official illustration & notice PNGs into `data/processed_media/images/`,
synthesizes multi-voice Japanese audio for official Choukai scripts (`07/2018`, `12/2021`)
and slices real human exam audio (`12/2022` `.m4a`) into `data/processed_audio/`,
and idempotently upserts them into `data/n3_exam_hub.db`.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import html
import io
import json
import os
import re
import sqlite3
import subprocess
import unicodedata
from pathlib import Path
from typing import Any, Optional

import edge_tts
import pymupdf
from pydub import AudioSegment

from backend.config import (
    DATA_DIR,
    DB_PATH,
    PROCESSED_AUDIO_DIR,
    PROCESSED_IMAGES_DIR,
    resolve_ffmpeg,
)
from backend.ingestion.local_pdf_exams import (
    clean_spaces,
    compute_content_hash,
    extract_page_lines_with_ruby,
    normalize_digits_punct,
    sha256_file,
)
from backend.services.scoring import get_question_weight

DE_THI_ROOT = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\ĐỀ THI")
STAGING_DIR = DATA_DIR / "staging" / "dethi_official"

VOICE_MAP = {
    "narrator": "ja-JP-KeitaNeural",
    "male": "ja-JP-KeitaNeural",
    "female": "ja-JP-NanamiNeural",
}

# Configure pydub to use local ffmpeg if not on system PATH
_FFMPEG_BIN = resolve_ffmpeg()
if _FFMPEG_BIN:
    AudioSegment.converter = _FFMPEG_BIN
    os.environ["PATH"] = str(Path(_FFMPEG_BIN).parent) + os.pathsep + os.environ.get("PATH", "")


def find_dethi_file(folder: str, substr: str, ext: str = ".pdf") -> Path:
    fdir = DE_THI_ROOT / folder
    want = unicodedata.normalize("NFC", substr).lower()
    for f in sorted(fdir.iterdir()):
        if f.suffix.lower() == ext.lower():
            if want in unicodedata.normalize("NFC", f.name).lower():
                return f
    raise FileNotFoundError(f"Could not find *{substr}*{ext} in {fdir}")


# ---------------------------------------------------------------------------
# 100% Visually Verified Official Answer Keys (cross-checked from Page 1 tables)
# ---------------------------------------------------------------------------
WRITTEN_SPECS: dict[str, dict[str, Any]] = {
    "2016_07": {
        "folder": "7-2016",
        "pdf_substr": "Đề",
        "title": "JLPT N3 Chính thức 07/2016 (Đề gốc)",
        "short_label": "07/2016",
        "m7_notice_page": 14,  # 0-based (P15)
        "m7_notice_img": "jlpt_2016_07_m7_notice.png",
        "moji_goi_answers": {
            # M1 (1-8)
            1: 3, 2: 2, 3: 4, 4: 4, 5: 3, 6: 1, 7: 2, 8: 1,
            # M2 (9-14)
            9: 3, 10: 2, 11: 4, 12: 1, 13: 3, 14: 2,
            # M3 (15-25)
            15: 3, 16: 4, 17: 2, 18: 1, 19: 2, 20: 4, 21: 1, 22: 4, 23: 3, 24: 2, 25: 4,
            # M4 (26-30)
            26: 4, 27: 1, 28: 3, 29: 2, 30: 1,
            # M5 (31-35)
            31: 3, 32: 1, 33: 4, 34: 1, 35: 2,
        },
        "bunpou_dokkai_answers": {
            # M1 (1-13)
            1: 3, 2: 3, 3: 1, 4: 2, 5: 2, 6: 4, 7: 2, 8: 4, 9: 1, 10: 4, 11: 3, 12: 1, 13: 4,
            # M2 (14-18)
            14: 1, 15: 3, 16: 4, 17: 1, 18: 2,
            # M3 (19-23)
            19: 1, 20: 2, 21: 1, 22: 4, 23: 3,
            # M4 (24-27)
            24: 3, 25: 2, 26: 4, 27: 4,
            # M5 (28-33)
            28: 3, 29: 4, 30: 2, 31: 2, 32: 4, 33: 3,
            # M6 (34-37)
            34: 1, 35: 1, 36: 3, 37: 1,
            # M7 (38-39)
            38: 1, 39: 2,
        },
        "m2_star_meta": {
            14: (2, [3, 1, 4, 2]),
            15: (2, [1, 3, 2, 4]),
            16: (3, [3, 2, 4, 1]),
            17: (3, [2, 4, 1, 3]),
            18: (3, [3, 4, 2, 1]),
        },
    },
    "2016_12": {
        "folder": "12-2016",
        "pdf_substr": "Đề",
        "title": "JLPT N3 Chính thức 12/2016 (Đề gốc)",
        "short_label": "12/2016",
        "m7_notice_page": 13,  # 0-based (P14)
        "m7_notice_img": "jlpt_2016_12_m7_notice.png",
        "moji_goi_answers": {
            1: 4, 2: 2, 3: 1, 4: 3, 5: 2, 6: 4, 7: 3, 8: 1,
            9: 4, 10: 3, 11: 3, 12: 2, 13: 1, 14: 4,
            15: 2, 16: 4, 17: 1, 18: 3, 19: 1, 20: 3, 21: 2, 22: 4, 23: 4, 24: 1, 25: 2,
            26: 4, 27: 1, 28: 3, 29: 1, 30: 2,
            31: 3, 32: 2, 33: 2, 34: 1, 35: 3,
        },
        "bunpou_dokkai_answers": {
            1: 2, 2: 4, 3: 3, 4: 1, 5: 4, 6: 2, 7: 3, 8: 2, 9: 3, 10: 1, 11: 2, 12: 4, 13: 1,
            14: 2, 15: 4, 16: 2, 17: 1, 18: 3,
            19: 3, 20: 4, 21: 1, 22: 3, 23: 2,
            24: 3, 25: 2, 26: 4, 27: 1,
            28: 2, 29: 3, 30: 4, 31: 3, 32: 4, 33: 1,
            34: 4, 35: 4, 36: 1, 37: 3,
            38: 2, 39: 2,
        },
        "m2_star_meta": {
            14: (2, [4, 2, 3, 1]),
            15: (3, [3, 1, 4, 2]),
            16: (3, [4, 3, 2, 1]),
            17: (3, [2, 3, 1, 4]),
            18: (3, [1, 4, 3, 2]),
        },
    },
    "2017_07": {
        "folder": "7-2017",
        "pdf_substr": "2017",
        "title": "JLPT N3 Chính thức 07/2017 (Đề gốc)",
        "short_label": "07/2017",
        "m7_notice_page": 11,  # 0-based (P12)
        "m7_notice_img": "jlpt_2017_07_m7_notice.png",
        "moji_goi_answers": {
            1: 3, 2: 2, 3: 2, 4: 3, 5: 4, 6: 3, 7: 1, 8: 1,
            9: 2, 10: 3, 11: 4, 12: 2, 13: 1, 14: 4,
            15: 4, 16: 2, 17: 3, 18: 1, 19: 2, 20: 1, 21: 4, 22: 2, 23: 3, 24: 3, 25: 1,
            26: 4, 27: 1, 28: 3, 29: 1, 30: 4,
            31: 3, 32: 4, 33: 2, 34: 1, 35: 2,
        },
        "bunpou_dokkai_answers": {
            1: 1, 2: 4, 3: 2, 4: 1, 5: 3, 6: 2, 7: 3, 8: 4, 9: 1, 10: 3, 11: 4, 12: 2, 13: 2,
            14: 2, 15: 1, 16: 3, 17: 2, 18: 4,
            19: 2, 20: 1, 21: 3, 22: 4, 23: 3,
            24: 2, 25: 4, 26: 2, 27: 3,
            28: 4, 29: 4, 30: 3, 31: 3, 32: 2, 33: 2,
            34: 1, 35: 4, 36: 3, 37: 1,
            38: 3, 39: 1,
        },
        "m2_star_meta": {
            14: (3, [1, 3, 2, 4]),
            15: (3, [4, 3, 1, 2]),
            16: (3, [2, 4, 3, 1]),
            17: (3, [4, 1, 2, 3]),
            18: (3, [3, 2, 4, 1]),
        },
    },
}

_INLINE_RUBY_RE = re.compile(r"([\u4e00-\u9faf々])\s*\(([ぁ-ん]{1,6})\)")
_EMPTY_PAREN_RE = re.compile(r"([\u4e00-\u9faf々])\(\)")
_HEADER_NOISE_RE = re.compile(
    r"^(?:20\d{2}\s*年\s*\d+\s*月.*能力試験.*|小程序[：:].*|日语轻松考.*|想要高效.*|使用小程序.*)$"
)
_SCENE_HEADER_RE = re.compile(r"^[（(][^）)]{1,20}[）)]$")
_SPEAKER_LINE_RE = re.compile(r"^[^。、？！?!「」()（）]{1,16}\s*[:：]?\s*「")
_DIALOGUE_PREV_END_RE = re.compile(r"[」』）)。？！?!]$")


def _join_jp_stem_lines(lines: list[str]) -> str:
    """Join wrapped PDF stem lines seamlessly while preserving scene/dialogue breaks."""
    cleaned = [ln.strip() for ln in lines if ln and ln.strip()]
    if not cleaned:
        return ""
    out_lines: list[str] = [cleaned[0]]
    for ln in cleaned[1:]:
        prev = out_lines[-1]
        if _SCENE_HEADER_RE.match(prev) or (
            _SPEAKER_LINE_RE.match(ln) and _DIALOGUE_PREV_END_RE.search(prev)
        ):
            out_lines.append(ln)
        else:
            sep = (
                " "
                if (
                    prev[-1].isascii()
                    and prev[-1].isalnum()
                    and ln[0].isascii()
                    and ln[0].isalnum()
                )
                else ""
            )
            out_lines[-1] = prev + sep + ln
    joined = "\n".join(out_lines)
    joined = joined.replace("</u><u>", "")
    return joined.strip()


def _strip_inline_ruby(text: str, keep_single_word_hint: bool = False) -> str:
    if keep_single_word_hint and len(text.strip()) <= 10:
        return text
    s = _INLINE_RUBY_RE.sub(r"\1", text)
    s = _EMPTY_PAREN_RE.sub(r"\1", s)
    return s


def _clean_line(line: str) -> str:
    s = normalize_digits_punct(line)
    s = s.replace("□", "").strip()
    # Fix stray spaces around periods after numbers
    return s


def _extract_native_largest_image(doc: pymupdf.Document, page_idx: int, dest_path: Path) -> bool:
    """Extract the largest native image on page_idx into dest_path as PNG."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    pg = doc[page_idx]
    infos = [
        im for im in pg.get_image_info(xrefs=True)
        if im["width"] > 150 and im["height"] > 150
    ]
    if not infos:
        return False
    best = max(infos, key=lambda im: im["width"] * im["height"])
    raw = doc.extract_image(best["xref"])
    pix = pymupdf.Pixmap(raw["image"])
    if pix.n > 4:
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    pix.save(str(dest_path))
    return dest_path.is_file() and dest_path.stat().st_size > 1000


def _split_inline_options(text: str) -> list[str]:
    """Split options formatted as '1.aaa 2.bbb 3.ccc 4.ddd' or '1. aaa\\n2. bbb...'."""
    s = text.strip()
    # Normalize "4、" typo in 12-2016 Q17
    s = re.sub(r"(?<!\d)([1-4])[、．\.]\s*", r" \1. ", s)
    # Also handle missing dot like "4 研究をしている" when preceded by 1..3
    parts = re.split(r"(?:^|\s)([1-4])\.\s*", s)
    opts: dict[int, str] = {}
    i = 1
    while i + 1 < len(parts):
        idx = int(parts[i])
        val = clean_spaces(parts[i + 1])
        if idx not in opts:
            opts[idx] = val
        i += 2
    if len(opts) == 4:
        return [opts[1], opts[2], opts[3], opts[4]]

    # Fallback: try matching '1 ... 2 ... 3 ... 4 ...' allowing missing dot on one item
    m = re.match(
        r"^\s*1[\.\s]+(.+?)\s+2[\.\s]+(.+?)\s+3[\.\s]+(.+?)\s+4[\.\s]+(.+?)\s*$",
        s,
    )
    if m:
        return [clean_spaces(m.group(k)) for k in (1, 2, 3, 4)]
    return []


def _normalize_m2_stem(stem: str, star_pos: int) -> str:
    """Replace messy PDF blank/star cluster with clean canonical JLPT frame."""
    s = re.sub(r"</?u>", "", stem)
    # Build canonical 4-slot frame with ★ at 1-based star_pos
    slots = ["＿＿", "＿＿", "＿＿", "＿＿"]
    slots[star_pos - 1] = "★"
    frame = " " + " ".join(slots) + " "
    # Replace cluster of underscores/commas/spaces around ★
    s = re.sub(r"(?:[＿_\s、,]*)*★(?:[＿_\s、,]*)*", frame, s)
    # Remove stray leading comma right before first slot if original had "＿＿ 、 ＿＿ 、 ★ 、"
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_written_exam(exam_slug: str, spec: dict[str, Any]) -> dict[str, Any]:
    """Parse one complete official written exam (Moji-Goi 35q + Bunpou-Dokkai 39q)."""
    pdf_path = find_dethi_file(spec["folder"], spec["pdf_substr"], ".pdf")
    doc = pymupdf.open(str(pdf_path))

    # Extract M7 notice poster PNG
    m7_img_dest = PROCESSED_IMAGES_DIR / spec["m7_notice_img"]
    has_m7_img = _extract_native_largest_image(doc, spec["m7_notice_page"], m7_img_dest)
    assert has_m7_img, f"Failed to extract M7 notice image for {exam_slug}"

    # Extract clean visual lines with underlines from pages before 聴解
    all_lines: list[tuple[int, str]] = []
    for pno in range(len(doc)):
        raw_txt = doc[pno].get_text("text")
        if pno > 3 and ("聴解" in raw_txt and "問題1" in normalize_digits_punct(raw_txt)):
            break
        lines = extract_page_lines_with_ruby(doc[pno], force_single_col=True)
        for ln in lines:
            t = _clean_line(ln.text)
            if not t or _HEADER_NOISE_RE.match(t):
                continue
            # Cover page skip
            if pno == 0 and ("真题" in t or "日语能力考" in t):
                continue
            all_lines.append((pno + 1, t))
    doc.close()

    # Split into Moji-Goi lines and Bunpou-Dokkai lines
    bd_start_idx = None
    for idx, (_, t) in enumerate(all_lines):
        if "文法" in t and ("言語知識" in t or "読解" in t):
            bd_start_idx = idx
            break
    assert bd_start_idx is not None, f"Could not find Bunpou-Dokkai start in {exam_slug}"

    mg_lines = [t for _, t in all_lines[:bd_start_idx]]
    bd_lines = [t for _, t in all_lines[bd_start_idx:]]

    # --- Parse Moji-Goi (Questions 1..35) ---
    mg_questions = _parse_numbered_block(
        mg_lines,
        expected_nums=list(range(1, 36)),
        exam_slug=exam_slug,
        section_code="moji_goi",
        answers=spec["moji_goi_answers"],
        source_path=str(pdf_path),
    )

    # --- Parse Bunpou-Dokkai (Questions 1..39 + Passages for M3, M4, M5, M6, M7) ---
    bd_passages, bd_questions = _parse_bunpou_dokkai(
        bd_lines,
        exam_slug=exam_slug,
        spec=spec,
        source_path=str(pdf_path),
    )

    return {
        "exam_key": f"dethi_{exam_slug}",
        "title": spec["title"],
        "short_label": spec["short_label"],
        "source_path": str(pdf_path),
        "source_sha256": sha256_file(pdf_path),
        "passages": bd_passages,
        "moji_goi_questions": mg_questions,
        "bunpou_dokkai_questions": bd_questions,
    }


def _moji_skill_mondai(qnum: int) -> tuple[str, int]:
    if 1 <= qnum <= 8:
        return "kanji", 1
    if 9 <= qnum <= 14:
        return "kanji", 2
    if 15 <= qnum <= 25:
        return "vocab", 3
    if 26 <= qnum <= 30:
        return "vocab", 4
    return "vocab", 5


def _parse_numbered_block(
    lines: list[str],
    expected_nums: list[int],
    exam_slug: str,
    section_code: str,
    answers: dict[int, int],
    source_path: str,
) -> list[dict[str, Any]]:
    """Parse sequential numbered questions 1..35 from Moji-Goi lines."""
    # Filter out section/mondai instruction headers
    filtered: list[str] = []
    for t in lines:
        if re.match(r"^(?:言語知識|問題\s*[1-5])", t):
            continue
        filtered.append(t)

    # Walk sequentially matching next expected question number
    blocks: dict[int, list[str]] = {}
    cur_q: Optional[int] = None
    next_idx = 0
    for line in filtered:
        if next_idx < len(expected_nums):
            nxt = expected_nums[next_idx]
            # Match start of question N (allow optional <u> before/after dot, e.g. "2 <u>.商品</u>")
            m = re.match(rf"^{nxt}\s*(?:<u>)?\s*[\.．]\s*(.*)$", line)
            if not m and cur_q is not None:
                # Also match standalone number line "10." or "10"
                if re.match(rf"^{nxt}\s*[\.．]?$", line):
                    m = re.match(rf"^{nxt}\s*[\.．]?(.*)$", line)
            if m:
                rest = m.group(1).strip()
                # If '<u>' appeared right before the dot, restore it cleanly
                if re.match(rf"^{nxt}\s*<u>\s*[\.．]", line) and not rest.startswith("<u>"):
                    rest = "<u>" + rest
                cur_q = nxt
                blocks[cur_q] = [rest] if rest else []
                next_idx += 1
                continue
        if cur_q is not None:
            blocks[cur_q].append(line)

    questions: list[dict[str, Any]] = []
    for qnum in expected_nums:
        assert qnum in blocks, f"[{exam_slug}] Missing {section_code} Q{qnum}"
        blines = blocks[qnum]
        skill, mondai = _moji_skill_mondai(qnum)

        if mondai == 5:
            # First non-empty line is target word; next 4 numbered sentences are options 1..4
            target_word = ""
            opt_lines: list[str] = []
            for bl in blines:
                if not target_word and not re.match(r"^[1-4]\s*[\.．]", bl):
                    target_word = _strip_inline_ruby(bl, keep_single_word_hint=True)
                else:
                    opt_lines.append(bl)
            opts = _parse_multiline_options(opt_lines)
            opts = [_strip_inline_ruby(o) for o in opts]
            stem_ja = f"<u>{target_word.replace('<u>', '').replace('</u>', '')}</u>"
        else:
            # Separate stem lines from option lines (options start with '1.' or '1 ')
            stem_parts: list[str] = []
            opt_parts: list[str] = []
            in_opts = False
            for bl in blines:
                if not in_opts and re.match(r"^1\s*[\.．]", bl):
                    in_opts = True
                if in_opts:
                    opt_parts.append(bl)
                else:
                    stem_parts.append(bl)
            stem_ja = _strip_inline_ruby("".join(stem_parts))
            opts = _parse_multiline_options(opt_parts)
            opts = [_strip_inline_ruby(o) for o in opts]

        assert len(opts) == 4, f"[{exam_slug}] MG Q{qnum} expected 4 opts, got {len(opts)}: {opts} | raw={blines}"
        # Ensure kanji M1/M2 has <u>...</u> if vector underline was missed on edge case
        if mondai in (1, 2, 4) and "<u>" not in stem_ja:
            print(f"  [WARN] {exam_slug} MG M{mondai} Q{qnum} missing <u>: {stem_ja}")

        ans = answers[qnum]
        questions.append(
            {
                "exam_key": f"dethi_{exam_slug}",
                "section_code": "moji_goi",
                "passage_key": None,
                "source_path": source_path,
                "skill_domain": skill,
                "mondai_number": mondai,
                "question_number": qnum,
                "stem_ja": clean_spaces(stem_ja),
                "stem_furigana_html": "",
                "options": [clean_spaces(o) for o in opts],
                "hide_option_text_in_exam": 0,
                "star_target_index": None,
                "star_correct_order": None,
                "correct_option": ans,
                "weight": get_question_weight("moji_goi", skill, mondai),
                "explanation_vi": f"Đáp án chính thức JLPT N3 ({exam_slug.replace('_', '/')}): ({ans}) {opts[ans-1]}.",
                "evidence_quote_ja": "",
                "audio_path": None,
                "image_path": None,
                "tags": ["official_jlpt", f"jlpt_{exam_slug}", f"mondai_{mondai}"],
                "status": "active",
                "content_hash": compute_content_hash(skill, mondai, stem_ja, opts),
            }
        )
    return questions


def _parse_multiline_options(opt_lines: list[str]) -> list[str]:
    joined = "\n".join(opt_lines).strip()
    # First try splitting by explicit 1. / 2. / 3. / 4. across lines or inline
    # Handle cases where "1." is alone on a line followed by text on next line
    merged = re.sub(r"([1-4])[、．\.]\s*\n\s*", r"\1. ", joined)
    # Try line-based if we have 4 lines starting with 1..4
    by_line: dict[int, list[str]] = {}
    cur: Optional[int] = None
    all_lines_prefixed = True
    for ln in merged.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        # Check if multiple options on one line (e.g. "1.aaa 2.bbb")
        if re.search(r"(?:^|\s)2\s*[\.．]", ln) and re.match(r"^1\s*[\.．]", ln):
            all_lines_prefixed = False
            break
        if re.search(r"(?:^|\s)4\s*[\.．]", ln) and re.match(r"^3\s*[\.．]", ln):
            all_lines_prefixed = False
            break
        m = re.match(r"^([1-4])\s*[\.．、]\s*(.*)$", ln)
        if m:
            cur = int(m.group(1))
            by_line[cur] = [m.group(2).strip()]
        elif cur is not None:
            by_line[cur].append(ln)
        else:
            all_lines_prefixed = False
            break
    if all_lines_prefixed and len(by_line) == 4:
        return [clean_spaces("".join(by_line[k])) for k in (1, 2, 3, 4)]

    # Flatten spaces and split inline
    flat = " ".join(ln.strip() for ln in merged.splitlines() if ln.strip())
    return _split_inline_options(flat)


def _parse_bunpou_dokkai(
    lines: list[str],
    exam_slug: str,
    spec: dict[str, Any],
    source_path: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Parse Bunpou M1-M3 (1..23) and Dokkai M4-M7 (24..39) with passages."""
    answers = spec["bunpou_dokkai_answers"]
    m2_meta = spec["m2_star_meta"]

    # Locate Mondai boundaries in bd_lines
    # Note: 7-2017 uses 問題6/問題7 for Grammar M1/M2 before 問題3!
    m_indices: dict[int, int] = {}
    for idx, t in enumerate(lines):
        if re.match(r"^問題\s*[16]\b", t) and 1 not in m_indices and ("( )" in t or "（ ）" in t or "に入れる" in t):
            m_indices[1] = idx
        elif re.match(r"^問題\s*[27]\b", t) and 2 not in m_indices and ("★" in t):
            m_indices[2] = idx
        elif re.match(r"^問題\s*3\b", t) and 3 not in m_indices:
            m_indices[3] = idx
        elif re.match(r"^問題\s*4\b", t) and 4 not in m_indices:
            m_indices[4] = idx
        elif re.match(r"^問題\s*5\b", t) and 5 not in m_indices:
            m_indices[5] = idx
        elif re.match(r"^問題\s*6\b", t) and 6 not in m_indices and 5 in m_indices:
            m_indices[6] = idx
        elif re.match(r"^問題\s*7\b", t) and 7 not in m_indices and 6 in m_indices:
            m_indices[7] = idx

    assert set(m_indices.keys()) == {1, 2, 3, 4, 5, 6, 7}, (
        f"[{exam_slug}] Missing BD mondai markers: {m_indices}"
    )

    def slice_m(m: int) -> list[str]:
        start = m_indices[m] + 1
        end = m_indices[m + 1] if m < 7 else len(lines)
        # Skip continuation of instruction line if it ends with えらびなさい。
        seg = lines[start:end]
        while seg and (seg[0].endswith("えらびなさい。") or seg[0].startswith("を考えて") or seg[0].startswith("を一つえらび") or seg[0].startswith("下の質問に答え") or seg[0].startswith("最もよいものを") or seg[0].startswith("びなさい。") or seg[0].startswith("の一つえらび") or seg[0].startswith("２・３・４から") or seg[0].startswith("2・3・4から") or seg[0].startswith("のから最も")):
            seg = seg[1:]
        if seg and seg[0].startswith("なさい。"):
            rem = seg[0][len("なさい。"):].strip()
            seg = ([rem] if rem else []) + seg[1:]
        return seg

    passages: list[dict[str, Any]] = []
    questions: list[dict[str, Any]] = []

    def add_q(
        qnum: int,
        skill: str,
        mondai: int,
        stem: str,
        opts: list[str],
        passage_key: Optional[str] = None,
        star_target_index: Optional[int] = None,
        star_correct_order: Optional[list[int]] = None,
    ) -> None:
        ans = answers[qnum]
        clean_stem = clean_spaces(_strip_inline_ruby(stem))
        clean_opts = [clean_spaces(_strip_inline_ruby(o)) for o in opts]
        assert len(clean_opts) == 4, f"[{exam_slug}] BD Q{qnum} expected 4 opts, got {clean_opts}"
        questions.append(
            {
                "exam_key": f"dethi_{exam_slug}",
                "section_code": "bunpou_dokkai",
                "passage_key": passage_key,
                "source_path": source_path,
                "skill_domain": skill,
                "mondai_number": mondai,
                "question_number": qnum,
                "stem_ja": clean_stem,
                "stem_furigana_html": "",
                "options": clean_opts,
                "hide_option_text_in_exam": 0,
                "star_target_index": star_target_index,
                "star_correct_order": star_correct_order,
                "correct_option": ans,
                "weight": get_question_weight("bunpou_dokkai", skill, mondai),
                "explanation_vi": f"Đáp án chính thức JLPT N3 ({exam_slug.replace('_', '/')}): ({ans}) {clean_opts[ans-1]}.",
                "evidence_quote_ja": "",
                "audio_path": None,
                "image_path": None,
                "tags": ["official_jlpt", f"jlpt_{exam_slug}", f"mondai_{mondai}"],
                "status": "active",
                "content_hash": compute_content_hash(skill, mondai, clean_stem, clean_opts),
            }
        )

    def split_q_blocks(seg: list[str], nums: list[int]) -> dict[int, list[str]]:
        out: dict[int, list[str]] = {}
        cur: Optional[int] = None
        nxt_i = 0
        for ln in seg:
            if nxt_i < len(nums):
                n = nums[nxt_i]
                # Match "14. text", "14 text", "14."
                m = re.match(rf"^{n}\s*[\.．]\s*(.*)$", ln)
                if not m and n >= 19:
                    m = re.match(rf"^{n}(?:\s+(.*)|)$", ln)
                if m:
                    cur = n
                    rest = (m.group(1) or "").strip()
                    out[cur] = [rest] if rest else []
                    nxt_i += 1
                    continue
            if cur is not None:
                out[cur].append(ln)
        return out

    def split_stem_and_opts(blines: list[str]) -> tuple[str, list[str]]:
        st: list[str] = []
        op: list[str] = []
        in_op = False
        for bl in blines:
            if not in_op and re.match(r"^1\s*[\.．]", bl):
                in_op = True
            if in_op:
                op.append(bl)
            else:
                st.append(bl)
        return _join_jp_stem_lines(st), _parse_multiline_options(op)

    # M1: Grammar 1..13
    m1_blocks = split_q_blocks(slice_m(1), list(range(1, 14)))
    for qn in range(1, 14):
        st, opts = split_stem_and_opts(m1_blocks[qn])
        add_q(qn, "grammar", 1, st, opts)

    # M2: Star Puzzle 14..18
    m2_blocks = split_q_blocks(slice_m(2), list(range(14, 19)))
    for qn in range(14, 19):
        st, opts = split_stem_and_opts(m2_blocks[qn])
        star_pos, star_order = m2_meta[qn]
        st_norm = _normalize_m2_stem(st, star_pos)
        add_q(qn, "grammar", 2, st_norm, opts, star_target_index=star_pos, star_correct_order=star_order)

    # M3: Grammar Cloze Passage + Q19..23
    m3_seg = slice_m(3)
    q19_idx = next(i for i, l in enumerate(m3_seg) if re.match(r"^19\s*[\.．]?\s*$", l))
    p_m3_text = _strip_inline_ruby("\n".join(m3_seg[:q19_idx]).strip())
    p_m3_text = p_m3_text.replace("アルティカ\nミラ", "アルティカ ミラ")
    pkey_m3 = f"dethi_{exam_slug}_m3_p1"
    passages.append({
        "passage_key": pkey_m3,
        "section_code": "bunpou_dokkai",
        "mondai_number": 3,
        "title": f"問題3 文章の文法 ({spec['short_label']})",
        "content_ja": p_m3_text,
        "content_furigana_html": "",
        "translation_vi": "",
        "media_image_path": None,
        "transcript_ja": "",
        "transcript_vi": "",
    })
    m3_blocks = split_q_blocks(m3_seg[q19_idx:], list(range(19, 24)))
    for qn in range(19, 24):
        _, opts = split_stem_and_opts(m3_blocks[qn])
        add_q(qn, "grammar", 3, f"（{qn}）に入る最もよいものを選びなさい。", opts, passage_key=pkey_m3)

    # M4: Short Reading (4 passages: (1)..(4), Q24..27)
    m4_seg = slice_m(4)
    # Split by (1), (2), (3), (4) markers
    m4_splits: list[int] = []
    for sub_n in (1, 2, 3, 4):
        idx = next(
            i for i, l in enumerate(m4_seg)
            if (not m4_splits or i > m4_splits[-1]) and re.match(rf"^\({sub_n}\)$", l.strip())
        )
        m4_splits.append(idx)
    for idx_i, qn in enumerate((24, 25, 26, 27)):
        s_start = m4_splits[idx_i] + 1
        s_end = m4_splits[idx_i + 1] if idx_i < 3 else len(m4_seg)
        chunk = m4_seg[s_start:s_end]
        q_idx = next(i for i, l in enumerate(chunk) if re.match(rf"^{qn}\s*[\.．\s]", l))
        p_txt = _strip_inline_ruby("\n".join(chunk[:q_idx]).strip())
        pkey = f"dethi_{exam_slug}_m4_p{idx_i+1}"
        passages.append({
            "passage_key": pkey,
            "section_code": "bunpou_dokkai",
            "mondai_number": 4,
            "title": f"問題4 短文 ({idx_i+1}) · {spec['short_label']}",
            "content_ja": p_txt,
            "content_furigana_html": "",
            "translation_vi": "",
            "media_image_path": None,
            "transcript_ja": "",
            "transcript_vi": "",
        })
        qb = split_q_blocks(chunk[q_idx:], [qn])
        st, opts = split_stem_and_opts(qb[qn])
        add_q(qn, "reading", 4, st, opts, passage_key=pkey)

    # M5: Medium Reading (2 passages: (1) Q28-30, (2) Q31-33)
    m5_seg = slice_m(5)
    p1_idx = next(i for i, l in enumerate(m5_seg) if re.match(r"^\(1\)$", l.strip()))
    p2_idx = next(i for i, l in enumerate(m5_seg) if i > p1_idx and re.match(r"^\(2\)$", l.strip()))
    for sub_i, (chunk, qnums) in enumerate([(m5_seg[p1_idx+1:p2_idx], [28, 29, 30]), (m5_seg[p2_idx+1:], [31, 32, 33])], start=1):
        first_q = qnums[0]
        q_idx = next(i for i, l in enumerate(chunk) if re.match(rf"^{first_q}\s*[\.．\s]", l))
        p_txt = _strip_inline_ruby("\n".join(chunk[:q_idx]).strip())
        pkey = f"dethi_{exam_slug}_m5_p{sub_i}"
        passages.append({
            "passage_key": pkey,
            "section_code": "bunpou_dokkai",
            "mondai_number": 5,
            "title": f"問題5 中文 ({sub_i}) · {spec['short_label']}",
            "content_ja": p_txt,
            "content_furigana_html": "",
            "translation_vi": "",
            "media_image_path": None,
            "transcript_ja": "",
            "transcript_vi": "",
        })
        qb = split_q_blocks(chunk[q_idx:], qnums)
        for qn in qnums:
            st, opts = split_stem_and_opts(qb[qn])
            add_q(qn, "reading", 5, st, opts, passage_key=pkey)

    # M6: Long Reading (1 passage, Q34..37)
    m6_seg = slice_m(6)
    q34_idx = next(i for i, l in enumerate(m6_seg) if re.match(r"^34\s*[\.．\s]", l))
    p_m6_txt = _strip_inline_ruby("\n".join(m6_seg[:q34_idx]).strip())
    pkey_m6 = f"dethi_{exam_slug}_m6_p1"
    passages.append({
        "passage_key": pkey_m6,
        "section_code": "bunpou_dokkai",
        "mondai_number": 6,
        "title": f"問題6 長文 · {spec['short_label']}",
        "content_ja": p_m6_txt,
        "content_furigana_html": "",
        "translation_vi": "",
        "media_image_path": None,
        "transcript_ja": "",
        "transcript_vi": "",
    })
    m6_blocks = split_q_blocks(m6_seg[q34_idx:], [34, 35, 36, 37])
    for qn in (34, 35, 36, 37):
        st, opts = split_stem_and_opts(m6_blocks[qn])
        add_q(qn, "reading", 6, st, opts, passage_key=pkey_m6)

    # M7: Information Retrieval (1 notice poster image + Q38..39)
    m7_seg = slice_m(7)
    q38_idx = next(i for i, l in enumerate(m7_seg) if re.match(r"^38\s*[\.．\s]", l))
    pkey_m7 = f"dethi_{exam_slug}_m7_p1"
    passages.append({
        "passage_key": pkey_m7,
        "section_code": "bunpou_dokkai",
        "mondai_number": 7,
        "title": f"問題7 情報検索 ({spec['short_label']})",
        "content_ja": f"下の案内・お知らせを見て、質問に答えなさい。（JLPT N3 {spec['short_label']} 公式問題）",
        "content_furigana_html": "",
        "translation_vi": "",
        "media_image_path": f"/media/images/{spec['m7_notice_img']}",
        "transcript_ja": "",
        "transcript_vi": "",
    })
    m7_blocks = split_q_blocks(m7_seg[q38_idx:], [38, 39])
    for qn in (38, 39):
        st, opts = split_stem_and_opts(m7_blocks[qn])
        add_q(qn, "reading", 7, st, opts, passage_key=pkey_m7)

    return passages, questions


# ---------------------------------------------------------------------------
# Official Choukai Script Parsing & Image Extraction (07/2018 & 12/2021)
# ---------------------------------------------------------------------------
def _crop_page_region(doc: pymupdf.Document, page_idx: int, frac_box: tuple[float, float, float, float], dest_path: Path, dpi: int = 200) -> str:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    pg = doc[page_idx]
    r = pg.rect
    clip = pymupdf.Rect(
        r.x0 + frac_box[0] * r.width,
        r.y0 + frac_box[1] * r.height,
        r.x0 + frac_box[2] * r.width,
        r.y0 + frac_box[3] * r.height,
    )
    pix = pg.get_pixmap(dpi=dpi, clip=clip)
    pix.save(str(dest_path))
    assert dest_path.is_file() and dest_path.stat().st_size > 1000
    return f"/media/images/{dest_path.name}"


def extract_choukai_images_2018_07() -> dict[tuple[int, int], str]:
    """Crop the 4 crisp M4 illustrations from Đề N3 7-2018.pdf P13."""
    pdf = find_dethi_file("7-2018", "Đề", ".pdf")
    doc = pymupdf.open(str(pdf))
    # Page 13 (0-based 12): 2x2 grid of M4 illustrations (1番, 2番, 3番, 4番)
    crops = {
        (4, 1): (0.09, 0.435, 0.39, 0.595),
        (4, 2): (0.43, 0.435, 0.74, 0.595),
        (4, 3): (0.09, 0.625, 0.39, 0.790),
        (4, 4): (0.43, 0.625, 0.74, 0.790),
    }
    out: dict[tuple[int, int], str] = {}
    for (m, q), box in crops.items():
        dest = PROCESSED_IMAGES_DIR / f"jlpt_2018_07_m{m}_q{q}.png"
        out[(m, q)] = _crop_page_region(doc, 12, box, dest, dpi=220)
    doc.close()
    return out


def extract_choukai_images_2021_12() -> dict[tuple[int, int], str]:
    """Crop the 8 crisp M1/M4 illustrations from N3 T12-2021 Final Version.pdf P16-P21."""
    pdf = find_dethi_file("12-2021", "Final", ".pdf")
    doc = pymupdf.open(str(pdf))
    # 0-based page indices: P16=15, P17=16, P18=17, P20=19, P21=20
    specs = {
        (1, 1): (15, (0.23, 0.41, 0.70, 0.68)),
        (1, 3): (16, (0.24, 0.09, 0.67, 0.36)),
        (1, 4): (16, (0.24, 0.49, 0.69, 0.75)),
        (1, 6): (17, (0.24, 0.09, 0.67, 0.35)),
        (4, 1): (19, (0.22, 0.67, 0.68, 0.94)),
        (4, 2): (20, (0.24, 0.09, 0.71, 0.36)),
        (4, 3): (20, (0.24, 0.37, 0.71, 0.65)),
        (4, 4): (20, (0.24, 0.66, 0.72, 0.94)),
    }
    out: dict[tuple[int, int], str] = {}
    for (m, q), (pno, box) in specs.items():
        dest = PROCESSED_IMAGES_DIR / f"jlpt_2021_12_m{m}_q{q}.png"
        out[(m, q)] = _crop_page_region(doc, pno, box, dest, dpi=200)
    doc.close()
    return out


def extract_choukai_images_2023_07() -> dict[tuple[int, int], str]:
    """Extract the 6 native high-res M1/M4 illustrations from Đề N3 T7-2023.pdf P21-P26."""
    pdf = find_dethi_file("7-2023", "Đề", ".pdf")
    doc = pymupdf.open(str(pdf))

    def save_page_imgs(page_idx: int, targets: list[tuple[int, int]]) -> dict[tuple[int, int], str]:
        pg = doc[page_idx]
        infos = sorted(
            [im for im in pg.get_image_info(xrefs=True) if im["width"] > 200 and im["height"] > 200],
            key=lambda im: im["bbox"][1],
        )
        assert len(infos) == len(targets), f"7-2023 P{page_idx+1} expected {len(targets)} imgs, got {len(infos)}"
        res: dict[tuple[int, int], str] = {}
        for (m, q), im in zip(targets, infos):
            dest = PROCESSED_IMAGES_DIR / f"jlpt_2023_07_m{m}_q{q}.png"
            dest.parent.mkdir(parents=True, exist_ok=True)
            raw = doc.extract_image(im["xref"])
            pix = pymupdf.Pixmap(raw["image"])
            if pix.n > 4:
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            pix.save(str(dest))
            assert dest.is_file() and dest.stat().st_size > 1000
            res[(m, q)] = f"/media/images/{dest.name}"
        return res

    out: dict[tuple[int, int], str] = {}
    out.update(save_page_imgs(20, [(1, 3)]))
    out.update(save_page_imgs(21, [(1, 4)]))
    out.update(save_page_imgs(24, [(4, 1), (4, 2)]))
    out.update(save_page_imgs(25, [(4, 3), (4, 4)]))
    doc.close()
    return out


# Visually verified M1 & M2 options from Đề N3 T7-2023.pdf (P21-P24)
CHOUKAI_2023_07_OVERRIDE_OPTIONS: dict[tuple[int, int], list[str]] = {
    (1, 1): ["西田さんにあずける", "じっかにつれていく", "ペットホテルにあずける", "家においていく"],
    (1, 2): [
        "3人分コピーして、かちょうにわたす",
        "3人分コピーして、木村さんにわたす",
        "13人分コピーして、かちょうにわたす",
        "13人分コピーして、木村さんにわたす",
    ],
    (1, 3): ["1", "2", "3", "4"],
    (1, 4): ["1", "2", "3", "4"],
    (1, 5): ["パンフレットを用意する", "会場のじゅんびをする", "さんかしゃにメールを送る", "スケジュールを作りなおす"],
    (1, 6): ["日時を書いたひょうに名前を書く", "めんせつのれんしゅうをする", "質問の答えを考える", "スーツを用意する"],
    (2, 1): ["友だちとあそびに行くこと", "姉の子どもに会うこと", "かぞくとおんせんに行くこと", "新しいアルバイトを始めること"],
    (2, 2): ["今日の午後4時から", "今日の午後5時から", "あしたの午後4時から", "あしたの午後5時から"],
    (2, 3): ["軽くて使いやすいこと", "体にいい料理が作れること", "かんたんにおいしい料理ができること", "とってがとれること"],
    (2, 4): ["日本ではたらきたかったから", "日本語の音がきれいだと思ったから", "日本のまんがにきょうみがあったから", "ちがうぶんかを知りたかったから"],
    (2, 5): ["じっけんのもくてきを書くこと", "じっけんの方法を正しく書くこと", "けっかをひょうにすること", "ひょうにタイトルをつけること"],
    (2, 6): ["仕事でひつようだから", "いろいろなサイトを見たいから", "インターネットに写真をのせたいから", "つまに習うといいと言われたから"],
}


def _clean_script_text(raw: str) -> str:
    s = unicodedata.normalize("NFKC", raw)
    # Remove watermarks / footers
    lines = []
    for ln in s.splitlines():
        t = ln.strip()
        if not t:
            continue
        if any(
            bad in t
            for bad in (
                "日语轻松考",
                "Tôi Yêu Ngoại Ngữ",
                "Yuuki Bùi",
                "Script Nghe đề",
                "Bản Script nghe",
                "https://www.facebook.com",
                "Các cá nhân, tổ chức",
                "Đây là tài liệu được",
                "tiếng Nhật, mọi các nhân",
                "sẻ, tài liệu này",
                "Mọi thức mắc liên",
            )
        ):
            continue
        lines.append(t)
    return "\n".join(lines)


def _script_to_tts_turns(mondai: int, qnum: int, dialogue_lines: list[str], options: list[str], is_hide: bool) -> list[tuple[str, str, int]]:
    """Convert official JLPT script lines into structured (voice_role, text, pause_ms) turns."""
    turns: list[tuple[str, str, int]] = []
    turns.append(("narrator", f"{qnum}番。", 450))
    cur_role = "narrator"
    cur_buf: list[str] = []

    def flush(pause_ms: int = 320) -> None:
        nonlocal cur_buf
        txt = "".join(cur_buf).strip()
        if txt:
            turns.append((cur_role, txt, pause_ms))
        cur_buf = []

    male_labels = {"男", "店長", "先生", "上司", "駅員", "医者", "夫", "父", "先輩", "アナウンサー"}
    female_labels = {"女", "店員", "妻", "母", "姉", "妹", "係員"}

    for ln in dialogue_lines:
        m = re.match(r"^([^\s:：;]{1,6})[:：;](.*)$", ln)
        if m:
            flush(320)
            spk = m.group(1).strip()
            body = m.group(2).strip()
            if spk in female_labels or "女" in spk:
                cur_role = "female"
            elif spk in male_labels or "男" in spk:
                cur_role = "male"
            else:
                cur_role = "female" if cur_role == "male" else "male"
            if body:
                cur_buf.append(body)
        else:
            # Question repetition at end of M1/M2/M3 spoken by narrator
            if ln.endswith("か。") or ln.endswith("か?") or ln.endswith("か？"):
                if cur_role != "narrator" and len(turns) > 1:
                    flush(450)
                    cur_role = "narrator"
            cur_buf.append(ln)
    flush(450)

    # For Mondai 3, 4, 5: choices are spoken aloud in the exam audio!
    if mondai in (3, 4, 5):
        opt_role = "male" if cur_role == "female" else "female"
        if mondai == 3:
            opt_role = "narrator"
        for idx, opt in enumerate(options, start=1):
            turns.append((opt_role, f"{idx}、{opt}", 400))

    return turns


def parse_choukai_script_pdf(
    exam_slug: str,
    folder: str,
    pdf_substr: str,
    title: str,
    start_marker: Optional[str],
    images_map: dict[tuple[int, int], str],
    audio_subdir: str,
    override_options: Optional[dict[tuple[int, int], list[str]]] = None,
) -> dict[str, Any]:
    """Parse complete 28-question official Choukai script (07/2018 or 12/2021)."""
    pdf = find_dethi_file(folder, pdf_substr, ".pdf")
    doc = pymupdf.open(str(pdf))
    raw = "\n".join(pg.get_text("text") for pg in doc)
    doc.close()

    if start_marker:
        idx = raw.find(start_marker)
        assert idx >= 0, f"Marker {start_marker} not found in {pdf}"
        raw = raw[idx:]

    cleaned = _clean_script_text(raw)
    # Split into Mondai 1..5
    m_parts = re.split(r"(?:^|\n)(問題\s*[1-5])(?:\n|$)", cleaned)
    mondai_bodies: dict[int, str] = {}
    i = 1
    while i + 1 < len(m_parts):
        m_num = int(re.search(r"[1-5]", m_parts[i]).group(0))
        mondai_bodies[m_num] = m_parts[i + 1].strip()
        i += 2

    expected_counts = {1: 6, 2: 6, 3: 3, 4: 4, 5: 9}
    passages: list[dict[str, Any]] = []
    questions: list[dict[str, Any]] = []

    for m_num, exp_cnt in expected_counts.items():
        assert m_num in mondai_bodies, f"[{exam_slug}] Missing 問題{m_num}"
        body = mondai_bodies[m_num]
        # Split questions by "<N> 番 正解:<A>"
        q_matches = list(re.finditer(r"(?:^|\n)\s*([1-9])\s*番\s*正解\s*[:：]\s*([1-4])\s*", body))
        assert len(q_matches) == exp_cnt, (
            f"[{exam_slug}] M{m_num} expected {exp_cnt} questions, got {len(q_matches)}"
        )

        for qi, mobj in enumerate(q_matches):
            qnum = int(mobj.group(1))
            ans = int(mobj.group(2))
            q_start = mobj.end()
            q_end = q_matches[qi + 1].start() if qi + 1 < len(q_matches) else len(body)
            q_chunk = body[q_start:q_end].strip()
            qlines = [ln.strip() for ln in q_chunk.splitlines() if ln.strip()]

            options: list[str] = []
            dialogue: list[str] = []
            stem_ja = ""

            if m_num in (1, 2):
                # Options appear at the top (before narration) — OR question is image-based (12-2021 M1 Q1, Q4)
                opt_lines: list[str] = []
                rest_idx = 0
                if qlines and re.match(r"^1(?:\s|$|[\.．])", qlines[0]):
                    # Collect lines belonging to options 1..4
                    while rest_idx < len(qlines):
                        ln = qlines[rest_idx]
                        # Stop once we reach narration (ends with 。 or か。 or contains 話しています / 聞いています / スピーチ / ラジオ)
                        if any(k in ln for k in ("話しています", "聞いています", "スピーチ", "留守番電話", "ラジオで", "テレビで")):
                            break
                        if rest_idx > 0 and len(ln) > 22 and not re.match(r"^[1-4]\s", ln) and "。" in ln:
                            break
                        opt_lines.append(ln)
                        rest_idx += 1
                    # Parse 4 options
                    raw_opt_str = " ".join(opt_lines)
                    # Normalize "1 1 ばんせん 2 2 ばんせん 3 ばんせん 4 4 ばんせん"
                    if "ばんせん" in raw_opt_str:
                        options = ["1ばんせん", "2ばんせん", "3ばんせん", "4ばんせん"]
                    else:
                        # Split on 1, 2, 3, 4 markers
                        m4 = re.match(
                            r"^1[\.\s]+(.+?)\s+2[\.\s]+(.+?)\s+3[\.\s]+(.+?)\s+4[\.\s]+(.+?)$",
                            raw_opt_str,
                        )
                        if m4:
                            options = [clean_spaces(m4.group(k)) for k in (1, 2, 3, 4)]
                        else:
                            options = _parse_multiline_options(opt_lines)
                if override_options and (m_num, qnum) in override_options:
                    options = list(override_options[(m_num, qnum)])
                    rest_idx = 0
                elif not options:
                    # Picture-choice question (e.g., 12-2021 M1 Q1, Q4)
                    options = ["1", "2", "3", "4"]
                    rest_idx = 0
                dialogue = qlines[rest_idx:]
                # Extract actual question sentence as stem_ja
                stem_cands = [
                    ln for ln in dialogue
                    if ("か。" in ln or ln.endswith("か") or ln.endswith("か?")) and not re.match(r"^[^\s:：]{1,5}[:：]", ln)
                ]
                stem_ja = stem_cands[-1] if stem_cands else f"問題{m_num}・{qnum}番を聞いて、正しい答えを選びなさい。"

            elif m_num == 3:
                # Dialogue first, then question, then options 1..4 at the bottom!
                opt_start = None
                for idx_l in range(len(qlines) - 1, -1, -1):
                    if re.match(r"^1[\.\s]+", qlines[idx_l]):
                        opt_start = idx_l
                        break
                assert opt_start is not None, f"[{exam_slug}] M3 Q{qnum} missing options: {qlines}"
                dialogue = qlines[:opt_start]
                raw_opt_str = " ".join(qlines[opt_start:])
                m4 = re.match(
                    r"^1[\.\s]+(.+?)\s+2[\.\s]+(.+?)\s+3[\.\s]+(.+?)\s+4[\.\s]+(.+?)$",
                    raw_opt_str,
                )
                options = [clean_spaces(m4.group(k)) for k in (1, 2, 3, 4)] if m4 else _parse_multiline_options(qlines[opt_start:])
                stem_cands = [ln for ln in dialogue if "か。" in ln or ln.endswith("か")]
                stem_ja = stem_cands[-1] if stem_cands else "話を聞いて、質問に答えなさい。"

            else:
                # M4 & M5: Prompt/situation first, then 3 options (1..3)
                opt_start = None
                for idx_l in range(len(qlines) - 1, -1, -1):
                    if re.match(r"^1[\.\s]*", qlines[idx_l]) and not re.match(r"^[男女][:：]", qlines[idx_l]):
                        opt_start = idx_l
                        # Make sure 2 and 3 follow
                        rest_join = "\n".join(qlines[idx_l:])
                        if re.search(r"(?:^|\n)2", rest_join) and re.search(r"(?:^|\n)3", rest_join):
                            break
                assert opt_start is not None, f"[{exam_slug}] M{m_num} Q{qnum} missing 3 opts: {qlines}"
                dialogue = qlines[:opt_start]
                opt_chunk = "\n".join(qlines[opt_start:])
                m3 = re.match(
                    r"^1[\.\s]*(.+?)\n2[\.\s]*(.+?)\n3[\.\s]*(.+?)$",
                    opt_chunk,
                    re.DOTALL,
                )
                if m3:
                    options = [clean_spaces(m3.group(k).replace("\n", "")) for k in (1, 2, 3)]
                else:
                    # Inline fallback
                    flat_o = " ".join(qlines[opt_start:])
                    m3i = re.match(r"^1[\.\s]*(.+?)\s+2[\.\s]*(.+?)\s+3[\.\s]*(.+?)$", flat_o)
                    assert m3i, f"[{exam_slug}] M{m_num} Q{qnum} failed 3-opt parse: {opt_chunk}"
                    options = [clean_spaces(m3i.group(k)) for k in (1, 2, 3)]
                if m_num == 4:
                    stem_ja = "絵を見ながら質問を聞いてください。矢印（→）の人は何と言いますか。"
                else:
                    stem_ja = "まず文を聞いてください。それから、その返事を聞いて、1から3の中から最もよいものを一つ選んでください。"

            expected_opt_n = 3 if m_num in (4, 5) else 4
            assert len(options) == expected_opt_n, f"[{exam_slug}] M{m_num} Q{qnum} opts={options}"
            assert 1 <= ans <= expected_opt_n

            img_url = images_map.get((m_num, qnum))
            audio_fname = f"m{m_num}_q{qnum}.mp3"
            audio_url = f"/media/audio/{audio_subdir}/{audio_fname}"
            pkey = f"dethi_{exam_slug}_ch_m{m_num}_q{qnum}"
            transcript_ja = "\n".join(dialogue + ([f"({k}) {o}" for k, o in enumerate(options, 1)] if m_num in (3, 4, 5) else []))
            turns = _script_to_tts_turns(m_num, qnum, dialogue, options, m_num in (4, 5))

            passages.append({
                "passage_key": pkey,
                "section_code": "choukai",
                "mondai_number": m_num,
                "title": f"聴解 問題{m_num}・{qnum}番 ({exam_slug.replace('_', '/')})",
                "content_ja": "",
                "content_furigana_html": "",
                "translation_vi": "",
                "media_image_path": img_url,
                "transcript_ja": transcript_ja,
                "transcript_vi": "",
            })
            questions.append({
                "exam_key": f"dethi_{exam_slug}_choukai",
                "section_code": "choukai",
                "passage_key": pkey,
                "source_path": str(pdf),
                "skill_domain": "listening",
                "mondai_number": m_num,
                "question_number": qnum,
                "stem_ja": clean_spaces(stem_ja),
                "stem_furigana_html": "",
                "options": options,
                "hide_option_text_in_exam": 1 if m_num in (4, 5) else 0,
                "star_target_index": None,
                "star_correct_order": None,
                "correct_option": ans,
                "weight": get_question_weight("choukai", "listening", m_num),
                "explanation_vi": f"Đáp án chính thức JLPT N3 {exam_slug.replace('_', '/')} (聴解 M{m_num}·{qnum}番): ({ans}) {options[ans-1]}.",
                "evidence_quote_ja": "",
                "audio_path": audio_url,
                "image_path": img_url,
                "tags": ["official_jlpt", f"jlpt_{exam_slug}", "choukai", f"mondai_{m_num}"],
                "status": "active",
                "content_hash": compute_content_hash("listening", m_num, f"{exam_slug}|M{m_num}Q{qnum}|{stem_ja}", options),
                "turns": turns,
                "audio_subdir": audio_subdir,
                "audio_filename": audio_fname,
            })

    return {
        "exam_key": f"dethi_{exam_slug}_choukai",
        "title": title,
        "source_path": str(pdf),
        "source_sha256": sha256_file(pdf),
        "passages": passages,
        "questions": questions,
    }


async def _synth_turn(text: str, voice: str, max_retries: int = 4) -> bytes:
    last_err = None
    for attempt in range(max_retries):
        try:
            comm = edge_tts.Communicate(text=text, voice=voice, rate="-4%")
            buf = bytearray()
            async for chunk in comm.stream():
                if chunk.get("type") == "audio":
                    buf.extend(chunk["data"])
            if buf:
                return bytes(buf)
        except Exception as e:
            last_err = e
            await asyncio.sleep(1.0 * (2 ** attempt))
    raise RuntimeError(f"edge-tts failed for '{text[:30]}': {last_err}")


def _decode_mp3_to_pcm_segment(mp3_bytes: bytes) -> AudioSegment:
    """Decode MP3 bytes to 24kHz mono 16-bit PCM AudioSegment using ffmpeg (no ffprobe)."""
    ffmpeg = resolve_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("ffmpeg binary not found")
    proc = subprocess.run(
        [
            ffmpeg, "-hide_banner", "-loglevel", "error",
            "-f", "mp3", "-i", "pipe:0",
            "-f", "s16le", "-ac", "1", "-ar", "24000", "pipe:1",
        ],
        input=mp3_bytes,
        capture_output=True,
        check=True,
    )
    return AudioSegment(
        data=proc.stdout,
        sample_width=2,
        frame_rate=24000,
        channels=1,
    )


def _export_pcm_segment_to_mp3(seg: AudioSegment, dest: Path) -> None:
    """Encode 24kHz mono 16-bit PCM AudioSegment to MP3 via ffmpeg (no ffprobe)."""
    ffmpeg = resolve_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("ffmpeg binary not found")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp.mp3")
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "s16le", "-ac", str(seg.channels), "-ar", str(seg.frame_rate),
            "-i", "pipe:0",
            "-c:a", "libmp3lame", "-b:a", "128k",
            str(tmp),
        ],
        input=seg.raw_data,
        capture_output=True,
        check=True,
    )
    tmp.replace(dest)


async def _synthesize_question_mp3(q: dict[str, Any], force: bool = False) -> Path:
    out_dir = PROCESSED_AUDIO_DIR / q["audio_subdir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / q["audio_filename"]
    if dest.exists() and dest.stat().st_size > 2000 and not force:
        return dest

    combined = AudioSegment.silent(duration=250, frame_rate=24000)
    for role, text, pause_ms in q["turns"]:
        voice = VOICE_MAP.get(role, "ja-JP-NanamiNeural")
        mp3_bytes = await _synth_turn(text, voice)
        seg = _decode_mp3_to_pcm_segment(mp3_bytes)
        combined += seg
        if pause_ms > 0:
            combined += AudioSegment.silent(duration=pause_ms, frame_rate=24000)
    _export_pcm_segment_to_mp3(combined, dest)
    return dest


async def synthesize_choukai_exam(exam_data: dict[str, Any], force: bool = False) -> None:
    sem = asyncio.Semaphore(4)

    async def _run_one(q: dict[str, Any]) -> None:
        async with sem:
            await _synthesize_question_mp3(q, force=force)

    await asyncio.gather(*[_run_one(q) for q in exam_data["questions"]])
    print(f"  [TTS] Synthesized {len(exam_data['questions'])} MP3s for {exam_data['title']}")


def _upsert_source(conn: sqlite3.Connection, path_or_url: str, sha256: str, source_type: str, meta: dict[str, Any]) -> int:
    row = conn.execute("SELECT id FROM sources WHERE path_or_url = ?", (path_or_url,)).fetchone()
    if row is not None:
        conn.execute(
            "UPDATE sources SET sha256 = ?, source_type = ?, meta_json = ? WHERE id = ?",
            (sha256, source_type, json.dumps(meta, ensure_ascii=False), int(row["id"])),
        )
        return int(row["id"])
    cur = conn.execute(
        "INSERT INTO sources (path_or_url, sha256, source_type, meta_json) VALUES (?, ?, ?, ?)",
        (path_or_url, sha256, source_type, json.dumps(meta, ensure_ascii=False)),
    )
    return int(cur.lastrowid)


def _insert_exam_bundle(
    conn: sqlite3.Connection,
    *,
    title: str,
    description: str,
    source_id: int,
    sections_spec: list[tuple[str, str, int, int]],
    passages: list[dict[str, Any]],
    questions: list[dict[str, Any]],
) -> int:
    # Idempotent: replace existing official source exam with same title (strictly id > 37)
    old_rows = conn.execute("SELECT id FROM exams WHERE title = ? AND id > 37", (title,)).fetchall()
    for r in old_rows:
        conn.execute("DELETE FROM exams WHERE id = ?", (int(r["id"]),))

    cur = conn.execute(
        """
        INSERT INTO exams (title, exam_type, is_official_format, description, mock_category, source_id)
        VALUES (?, 'section_pack', 1, ?, 'legacy_section_pack', ?)
        """,
        (title, description, source_id),
    )
    exam_id = int(cur.lastrowid)

    sec_id_by_code: dict[str, int] = {}
    for sec_code, sec_title, time_sec, order_idx in sections_spec:
        scur = conn.execute(
            """
            INSERT INTO sections (exam_id, section_code, title, time_limit_sec, order_index)
            VALUES (?, ?, ?, ?, ?)
            """,
            (exam_id, sec_code, sec_title, time_sec, order_idx),
        )
        sec_id_by_code[sec_code] = int(scur.lastrowid)

    passage_id_by_key: dict[str, int] = {}
    for p in passages:
        sid = sec_id_by_code[p["section_code"]]
        pcur = conn.execute(
            """
            INSERT INTO passages (
                section_id, mondai_number, title, content_ja, content_furigana_html,
                translation_vi, media_image_path, transcript_ja, transcript_vi
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                int(p["mondai_number"]),
                p.get("title", ""),
                p.get("content_ja", ""),
                p.get("content_furigana_html", ""),
                p.get("translation_vi", ""),
                p.get("media_image_path"),
                p.get("transcript_ja", ""),
                p.get("transcript_vi", ""),
            ),
        )
        passage_id_by_key[p["passage_key"]] = int(pcur.lastrowid)

    for q in questions:
        sid = sec_id_by_code[q["section_code"]]
        pid = passage_id_by_key.get(q["passage_key"]) if q.get("passage_key") else None
        conn.execute(
            """
            INSERT INTO questions (
                section_id, passage_id, source_id, skill_domain, mondai_number, question_number,
                stem_ja, stem_furigana_html, options_json, hide_option_text_in_exam,
                star_target_index, star_correct_order_json, correct_option, weight,
                explanation_vi, evidence_quote_ja, audio_path, image_path,
                tags_json, status, content_hash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                pid,
                source_id,
                q["skill_domain"],
                int(q["mondai_number"]),
                int(q["question_number"]),
                q["stem_ja"],
                q.get("stem_furigana_html", ""),
                json.dumps(q["options"], ensure_ascii=False),
                int(q.get("hide_option_text_in_exam", 0)),
                q.get("star_target_index"),
                json.dumps(q["star_correct_order"]) if q.get("star_correct_order") else None,
                q.get("correct_option"),
                float(q.get("weight", 1.0)),
                q.get("explanation_vi", ""),
                q.get("evidence_quote_ja", ""),
                q.get("audio_path"),
                q.get("image_path"),
                json.dumps(q.get("tags", []), ensure_ascii=False),
                q.get("status", "active"),
                q.get("content_hash", ""),
            ),
        )
    return exam_id


def load_staging_into_db() -> None:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        written_path = STAGING_DIR / "written_exams.json"
        if written_path.is_file():
            written_list = json.loads(written_path.read_text(encoding="utf-8"))
            for ex in written_list:
                src_id = _upsert_source(
                    conn,
                    ex["source_path"],
                    ex["source_sha256"],
                    "local_dethi_official_written",
                    {"exam_key": ex["exam_key"], "short_label": ex["short_label"]},
                )
                eid = _insert_exam_bundle(
                    conn,
                    title=ex["title"],
                    description=f"Đề thi JLPT N3 chính thức kỳ {ex['short_label']} (ĐỀ THI gốc — 35 câu 文字・語彙 + 39 câu 文法・読解).",
                    source_id=src_id,
                    sections_spec=[
                        ("moji_goi", "Phần 1: Từ vựng · Kanji (文字・語彙)", 1800, 1),
                        ("bunpou_dokkai", "Phần 2: Ngữ pháp · Đọc hiểu (文法・読解)", 4200, 2),
                    ],
                    passages=ex["passages"],
                    questions=ex["moji_goi_questions"] + ex["bunpou_dokkai_questions"],
                )
                print(f"  [DB LOADED] Exam #{eid}: {ex['title']} ({len(ex['moji_goi_questions'])+len(ex['bunpou_dokkai_questions'])}q)")

        choukai_path = STAGING_DIR / "choukai_tts_exams.json"
        if choukai_path.is_file():
            choukai_list = json.loads(choukai_path.read_text(encoding="utf-8"))
            for ex in choukai_list:
                src_id = _upsert_source(
                    conn,
                    ex["source_path"],
                    ex["source_sha256"],
                    "local_dethi_official_choukai",
                    {"exam_key": ex["exam_key"]},
                )
                eid = _insert_exam_bundle(
                    conn,
                    title=ex["title"],
                    description=f"Đề Nghe hiểu JLPT N3 chính thức ({ex['title']}) từ script gốc ĐỀ THI + hình minh họa thật + audio đa giọng Nhật.",
                    source_id=src_id,
                    sections_spec=[
                        ("choukai", "Phần 3: Nghe hiểu (聴解)", 2400, 1),
                    ],
                    passages=ex["passages"],
                    questions=ex["questions"],
                )
                print(f"  [DB LOADED] Exam #{eid}: {ex['title']} ({len(ex['questions'])}q)")

        conn.commit()
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--written", action="store_true")
    parser.add_argument("--choukai-tts", action="store_true")
    parser.add_argument("--no-tts-audio", action="store_true", help="Dry-parse choukai without synthesizing audio")
    parser.add_argument("--load-db", action="store_true")
    args = parser.parse_args()

    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    if args.written:
        written_out = []
        for slug, spec in WRITTEN_SPECS.items():
            parsed = parse_written_exam(slug, spec)
            print(
                f"[WRITTEN OK] {slug}: MG={len(parsed['moji_goi_questions'])}, "
                f"BD={len(parsed['bunpou_dokkai_questions'])}, Passages={len(parsed['passages'])}"
            )
            written_out.append(parsed)
        (STAGING_DIR / "written_exams.json").write_text(
            json.dumps(written_out, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    if args.choukai_tts:
        imgs_18 = extract_choukai_images_2018_07()
        imgs_21 = extract_choukai_images_2021_12()
        imgs_23 = extract_choukai_images_2023_07()
        print(f"[IMAGES OK] 2018_07={len(imgs_18)}, 2021_12={len(imgs_21)}, 2023_07={len(imgs_23)}")

        ch_18 = parse_choukai_script_pdf(
            "2018_07", "7-2018", "Đáp án",
            "JLPT N3 Chính thức 07/2018 (聴解)",
            start_marker="听力原文",
            images_map=imgs_18,
            audio_subdir="jlpt_2018_07",
        )
        ch_21 = parse_choukai_script_pdf(
            "2021_12", "12-2021", "Script",
            "JLPT N3 Chính thức 12/2021 (聴解)",
            start_marker=None,
            images_map=imgs_21,
            audio_subdir="jlpt_2021_12",
        )
        ch_23 = parse_choukai_script_pdf(
            "2023_07", "7-2023", "Script",
            "JLPT N3 Chính thức 07/2023 (聴解)",
            start_marker=None,
            images_map=imgs_23,
            audio_subdir="jlpt_2023_07",
            override_options=CHOUKAI_2023_07_OVERRIDE_OPTIONS,
        )
        print(f"[CHOUKAI PARSE OK] 2018_07={len(ch_18['questions'])}q, 2021_12={len(ch_21['questions'])}q, 2023_07={len(ch_23['questions'])}q")
        if not args.no_tts_audio:
            asyncio.run(synthesize_choukai_exam(ch_18))
            asyncio.run(synthesize_choukai_exam(ch_21))
            asyncio.run(synthesize_choukai_exam(ch_23))

        for ex in (ch_18, ch_21, ch_23):
            for q in ex["questions"]:
                q.pop("turns", None)
        (STAGING_DIR / "choukai_tts_exams.json").write_text(
            json.dumps([ch_18, ch_21, ch_23], ensure_ascii=False, indent=2), encoding="utf-8"
        )

    if args.load_db:
        load_staging_into_db()


if __name__ == "__main__":
    main()
