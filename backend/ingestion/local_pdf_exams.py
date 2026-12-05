"""Local JLPT N3 PDF/DOCX/OCR Exam, Drill, and Vietnamese Grammar Extractor.

Reads source files strictly READ-ONLY and writes normalized staging JSONs ONLY into
`data/staging/local_exams/`. Never modifies user files or writes to `data/n3_exam_hub.db`.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import hashlib
import html
import json
from pathlib import Path
import re
import statistics
import unicodedata
from typing import Any

import docx
from docx.table import Table
from docx.text.paragraph import Paragraph
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STAGING_DIR = PROJECT_ROOT / "data" / "staging" / "local_exams"

# Target source paths (strictly read-only)
PDF_26_DE = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\26 DE - 日本語能力試験N3 .pdf")
PDF_12_2019 = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\Đề-N3-Full-12-2019.pdf")
PDF_07_2019 = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\N3-JLPT-7-2019.pdf")
DOCX_07_2010 = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\ĐỀ-N3-7-2010.docx")

VDJ_DIR = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\[VDJ] TÀI LIỆU 7 NGÀY ÔN TRÚNG TỦ - CHỐNG LIỆT JLPT N3")
VDJ_KANJI_CLEAN = VDJ_DIR / r"1. KANJI TRÚNG TỦ (LIVE 30.11.2026)\300 CÂU KANJI N3 TRÚNG TỦ - CHỐNG LIỆT LIVE.pdf"
VDJ_KANJI_LIVE = VDJ_DIR / r"1. KANJI TRÚNG TỦ (LIVE 30.11.2026)\ĐÁP ÁN 300 KANJI N3 TRÚNG TỦ - CHỐNG LIỆT LIVE.pdf"
VDJ_KANJI_100 = VDJ_DIR / r"1. KANJI TRÚNG TỦ (LIVE 30.11.2026)\ĐÁP ÁN 300 CÂU BÀI TẬP KANJI TRÚNG TỦ - CHỐNG LIỆT (TỪ CÂU 100).pdf"
VDJ_VOCAB_CLEAN = VDJ_DIR / r"2. TỪ VỰNG TRÚNG TỦ (LIVE 01.12.2026)\ĐÁP ÁN 240 CÂU TẬP TỪ VỰNG N3 .pdf"
VDJ_VOCAB_MEMO = VDJ_DIR / r"2. TỪ VỰNG TRÚNG TỦ (LIVE 01.12.2026)\ĐÁP ÁN MEMO 300 CÂU TẬP TỪ VỰNG N3 LIVE.pdf"
VDJ_SYN_CLEAN = VDJ_DIR / r"3. ĐỒNG NGHĨA TRÚNG TỦ N3 (LIVE 02.12.2026)\ĐÁP ÁN TỔNG HỢP 200 CÂU ĐỒNG NGHĨA N3 LIVE.pdf"
VDJ_SYN_MEMO = VDJ_DIR / r"3. ĐỒNG NGHĨA TRÚNG TỦ N3 (LIVE 02.12.2026)\ĐÁP ÁN MEMO TỔNG HỢP 200 CÂU ĐỒNG NGHĨA N3 LIVE.pdf"
VDJ_USAGE_CLEAN = VDJ_DIR / r"3. ĐỒNG NGHĨA TRÚNG TỦ N3 (LIVE 02.12.2026)\ĐÁP ÁN TỔNG HỢP 200 CÂU CÁCH DÙNG ĐÚNG CỦA TỪ LIVE.pdf"
VDJ_USAGE_MEMO = VDJ_DIR / r"3. ĐỒNG NGHĨA TRÚNG TỦ N3 (LIVE 02.12.2026)\ĐÁP ÁN MEMO 200 CÂU CÁCH DÙNG ĐÚNG CỦA TỪ N3 LIVE.pdf"

OCR_T7_2026 = Path(r"C:\Users\THANH\Downloads\BỘ ĐỀ THAM KHẢO JLPT N3 T7.2026 + ĐÁP ÁN CHI TIẾT ĐI KÈM - SƯU TẦM.pdf")
OCR_T12_2026 = Path(r"C:\Users\THANH\Downloads\ĐỀ MINH HỌA THI JLPT N3 - T12.2026 + KÈM ĐÁP ÁN 01.pdf")

GRAMMAR_MON_PDF = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\Ngữ pháp n3.pdf")
GRAMMAR_SHIN_PDF = Path(r"C:\Users\THANH\Downloads\tổng hợp ngữ pháp Shin N3 (bản 1).pdf")
GRAMMAR_RIKI_PDF = Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\riki\N3CB_NP (1).pdf")

ROMAN_TO_INT = {
    "Ⅰ": 1, "Ⅱ": 2, "Ⅲ": 3, "Ⅳ": 4, "Ⅴ": 5, "Ⅵ": 6, "Ⅶ": 7,
    "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7,
    "ⅤＩ": 6, "ⅤⅡ": 7,
}
CIRCLED_TO_INT = {"①": 1, "②": 2, "③": 3, "④": 4}
SECTION_TIME_LIMITS = {
    "moji_goi": 1800,       # 30 min
    "bunpou_dokkai": 4200,  # 70 min
    "choukai": 2400,        # 40 min
}

_KANA_RE = re.compile(r"^[\u3040-\u309f\u30a0-\u30ffー・･\s]+$")
_KANJI_RE = re.compile(r"[\u4e00-\u9faf\u3400-\u4dbf々〆ヵヶ]")
_JP_CHAR_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9faf々]")


def normalize_digits_punct(text: str) -> str:
    """Convert fullwidth ASCII digits/letters/brackets/dots to ASCII while keeping Japanese punctuation."""
    out = []
    for ch in text:
        code = ord(ch)
        if 0xFF10 <= code <= 0xFF19:  # ０-９
            out.append(chr(code - 0xFF10 + ord("0")))
        elif 0xFF21 <= code <= 0xFF3A:  # Ａ-Ｚ
            out.append(chr(code - 0xFF21 + ord("A")))
        elif 0xFF41 <= code <= 0xFF5A:  # ａ-ｚ
            out.append(chr(code - 0xFF41 + ord("a")))
        elif ch in ("［", "「", "【"):
            out.append("[" if ch == "［" else ch)
        elif ch == "］":
            out.append("]")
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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_content_hash(skill_domain: str, mondai_number: int, stem_ja: str, options: list[str]) -> str:
    norm_stem = re.sub(r"</?u>", "", stem_ja)
    norm_stem = re.sub(r"\s+", "", normalize_digits_punct(norm_stem))
    norm_opts = [re.sub(r"\s+", "", normalize_digits_punct(o)) for o in options]
    payload = f"{skill_domain}|{mondai_number}|{norm_stem}|{'||'.join(norm_opts)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def is_kana_only(text: str) -> bool:
    t = text.strip()
    return bool(t) and bool(_KANA_RE.match(t))


def parse_roman_or_digit(token: str) -> int | None:
    tok = normalize_digits_punct(token.strip()).upper()
    if tok in ROMAN_TO_INT:
        return ROMAN_TO_INT[tok]
    if tok.isdigit():
        return int(tok)
    # Mixed fullwidth + ASCII like ⅤI
    tok2 = token.strip().replace("Ⅰ", "I").replace("Ⅱ", "II").replace("Ⅲ", "III").replace("Ⅳ", "IV").replace("Ⅴ", "V").replace("Ⅵ", "VI").replace("Ⅶ", "VII")
    return ROMAN_TO_INT.get(tok2)


def compute_star_target_index(stem_ja: str) -> int | None:
    """Compute 1..4 position of ★ among the 4 blanks in Bunpou Mondai 2."""
    if "★" not in stem_ja:
        return None
    clean = re.sub(r"</?u>", "", stem_ja)
    # Merge adjacent single underscore attached directly to ★ (e.g., '＿ ★' or '_★_')
    # Match explicit blank groups (2+ underscores) or star markers
    raw_tokens = re.findall(r"(?:[＿_]{2,}|[＿_]?\s*★\s*[＿_]?)", clean)
    # Filter: only merge leading/trailing single underscore with ★ when needed
    slots: list[str] = []
    for tok in raw_tokens:
        if "★" in tok:
            slots.append("★")
        elif len(tok) >= 2:
            slots.append("＿")
    if len(slots) == 4 and "★" in slots:
        return slots.index("★") + 1
    # Fallback: split around ★ and count 2+ underscore runs before/after
    parts = clean.split("★", 1)
    before = len(re.findall(r"[＿_]{2,}", parts[0]))
    after = len(re.findall(r"[＿_]{2,}", parts[1]))
    if before + 1 + after == 4:
        return before + 1
    # Last fallback: count single-or-more underscore runs separated by spaces
    all_slots = re.findall(r"[＿_]+|★", clean)
    if len(all_slots) == 4 and "★" in all_slots:
        return all_slots.index("★") + 1
    return None


def make_question(
    *,
    exam_key: str,
    section_code: str,
    passage_key: str | None,
    source_path: str,
    skill_domain: str,
    mondai_number: int,
    question_number: int,
    stem_ja: str,
    stem_furigana_html: str = "",
    options: list[str],
    correct_option: int | None,
    explanation_vi: str = "",
    evidence_quote_ja: str = "",
    tags: list[str] | None = None,
    weight: float = 1.0,
    force_quarantine: bool = False,
) -> dict[str, Any]:
    """Construct and validate a normalized question dict adhering to schema.sql."""
    clean_stem = clean_spaces(stem_ja)
    clean_opts = [clean_spaces(o) for o in options if clean_spaces(o)]
    star_idx = compute_star_target_index(clean_stem) if (section_code == "bunpou_dokkai" and mondai_number == 2) else None

    valid_opts = len(clean_opts) in (3, 4)
    valid_corr = isinstance(correct_option, int) and (1 <= correct_option <= len(clean_opts))
    valid_stem = len(clean_stem) >= 1 and bool(_JP_CHAR_RE.search(clean_stem))

    if not valid_corr:
        correct_option = None
    status = "active" if (valid_opts and valid_corr and valid_stem and not force_quarantine) else "quarantine"
    if not stem_furigana_html:
        stem_furigana_html = html.escape(clean_stem)

    return {
        "exam_key": exam_key,
        "section_code": section_code,
        "passage_key": passage_key,
        "source_path": source_path,
        "skill_domain": skill_domain,
        "mondai_number": mondai_number,
        "question_number": question_number,
        "stem_ja": clean_stem,
        "stem_furigana_html": clean_spaces(stem_furigana_html),
        "options": clean_opts,
        "hide_option_text_in_exam": 0,
        "star_target_index": star_idx,
        "star_correct_order": None,
        "correct_option": correct_option,
        "weight": weight,
        "explanation_vi": clean_spaces(explanation_vi),
        "evidence_quote_ja": clean_spaces(evidence_quote_ja),
        "audio_path": None,
        "image_path": None,
        "tags": tags or [],
        "status": status,
        "content_hash": compute_content_hash(skill_domain, mondai_number, clean_stem, clean_opts),
    }


# ---------------------------------------------------------------------------
# Task 1: PyMuPDF Furigana & Underline Extractor
# ---------------------------------------------------------------------------

@dataclass
class SpanItem:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    size: float
    color: int
    flags: int


@dataclass
class ExtractedLine:
    text: str
    furigana_html: str
    x0: float
    y0: float
    x1: float
    y1: float
    col_idx: int
    colors: set[int] = field(default_factory=set)
    is_bold: bool = False


def _estimate_char_boxes(span: SpanItem) -> list[tuple[str, float, float]]:
    """Estimate (char, x0, x1) for each character in a span using CJK/ASCII width weights."""
    txt = span.text
    if not txt:
        return []
    weights = [0.55 if ord(ch) < 128 else 1.0 for ch in txt]
    total_w = sum(weights) or 1.0
    width = max(span.x1 - span.x0, 0.1)
    cur_x = span.x0
    out: list[tuple[str, float, float]] = []
    for ch, w in zip(txt, weights):
        cw = width * (w / total_w)
        out.append((ch, cur_x, cur_x + cw))
        cur_x += cw
    return out


def _render_line_with_ruby_and_underlines(
    line_spans: list[SpanItem],
    rubies: list[SpanItem],
    underlines: list[tuple[float, float]],
    blank_lines: list[tuple[float, float]],
) -> tuple[str, str]:
    """Build clean text (no glued kana, <u>...</u>, ＿＿) and furigana HTML (<ruby>...<rt>...</rt></ruby>)."""
    # Build character stream with x-intervals, inserting space or '＿＿' for blank_lines in wide gaps
    chars: list[dict[str, Any]] = []
    line_spans = sorted(line_spans, key=lambda s: s.x0)

    # Track blank lines not yet inserted
    pending_blanks = sorted(blank_lines, key=lambda b: b[0])
    blank_idx = 0

    for si, sp in enumerate(line_spans):
        # Insert blank_lines that fall before sp.x0
        while blank_idx < len(pending_blanks) and pending_blanks[blank_idx][1] <= sp.x0 + 4.0:
            bx0, bx1 = pending_blanks[blank_idx]
            for ch in (" ", "＿", "＿", " "):
                chars.append({"ch": ch, "x0": bx0, "x1": bx1, "is_blank": True})
            blank_idx += 1

        cboxes = _estimate_char_boxes(sp)
        # Check if any blank_line sits inside whitespace inside this span (e.g., '先月         ★      見る')
        for ch, cx0, cx1 in cboxes:
            if ch == " ":
                # Check if a pending blank overlaps this whitespace run
                while blank_idx < len(pending_blanks) and pending_blanks[blank_idx][0] <= cx1 + 2.0:
                    bx0, bx1 = pending_blanks[blank_idx]
                    if cx0 >= bx0 - 4.0 and cx1 <= bx1 + 4.0:
                        if not chars or not chars[-1].get("blank_id") == blank_idx:
                            for bch in (" ", "＿", "＿", " "):
                                chars.append({"ch": bch, "x0": bx0, "x1": bx1, "is_blank": True, "blank_id": blank_idx})
                        blank_idx += 1
                        break
                    elif pending_blanks[blank_idx][1] < cx0:
                        blank_idx += 1
                    else:
                        break
            chars.append({"ch": ch, "x0": cx0, "x1": cx1, "is_blank": False})

        # Gap between sp and next span
        if si + 1 < len(line_spans):
            nxt = line_spans[si + 1]
            gap = nxt.x0 - sp.x1
            while blank_idx < len(pending_blanks) and pending_blanks[blank_idx][0] >= sp.x1 - 4.0 and pending_blanks[blank_idx][1] <= nxt.x0 + 4.0:
                bx0, bx1 = pending_blanks[blank_idx]
                for bch in (" ", "＿", "＿", " "):
                    chars.append({"ch": bch, "x0": bx0, "x1": bx1, "is_blank": True})
                blank_idx += 1
            if gap > sp.size * 0.35 and (not chars or chars[-1]["ch"] != " "):
                chars.append({"ch": " ", "x0": sp.x1, "x1": nxt.x0, "is_blank": False})

    while blank_idx < len(pending_blanks):
        bx0, bx1 = pending_blanks[blank_idx]
        for bch in (" ", "＿", "＿", " "):
            chars.append({"ch": bch, "x0": bx0, "x1": bx1, "is_blank": True})
        blank_idx += 1

    # Map underlines to character indices
    u_starts: set[int] = set()
    u_ends: set[int] = set()
    for ux0, ux1 in underlines:
        covered = [
            idx for idx, c in enumerate(chars)
            if not c["is_blank"] and c["ch"].strip() and ((c["x0"] + c["x1"]) / 2.0) >= ux0 - 1.5 and ((c["x0"] + c["x1"]) / 2.0) <= ux1 + 1.5
        ]
        if covered:
            u_starts.add(covered[0])
            u_ends.add(covered[-1])

    # Map rubies to character intervals [start_idx, end_idx]
    ruby_spans: list[tuple[int, int, str]] = []
    for rb in sorted(rubies, key=lambda r: r.x0):
        covered = [
            idx for idx, c in enumerate(chars)
            if not c["is_blank"] and c["ch"].strip() and ((c["x0"] + c["x1"]) / 2.0) >= rb.x0 - 1.5 and ((c["x0"] + c["x1"]) / 2.0) <= rb.x1 + 1.5
        ]
        if not covered:
            continue
        # Trim leading/trailing non-kanji if the matched slice has kanji
        lo, hi = covered[0], covered[-1]
        slice_txt = "".join(chars[k]["ch"] for k in range(lo, hi + 1))
        if _KANJI_RE.search(slice_txt):
            while lo < hi and not _KANJI_RE.match(chars[lo]["ch"]):
                lo += 1
            while hi > lo and not _KANJI_RE.match(chars[hi]["ch"]):
                hi -= 1
        ruby_spans.append((lo, hi, rb.text.strip()))

    # Remove overlapping ruby assignments (keep first)
    ruby_by_start: dict[int, tuple[int, str]] = {}
    occupied: set[int] = set()
    for lo, hi, rtxt in ruby_spans:
        if any(k in occupied for k in range(lo, hi + 1)):
            continue
        ruby_by_start[lo] = (hi, rtxt)
        occupied.update(range(lo, hi + 1))

    # Build clean text & furigana HTML
    plain_parts: list[str] = []
    html_parts: list[str] = []
    i = 0
    n = len(chars)
    while i < n:
        if i in u_starts:
            plain_parts.append("<u>")
            html_parts.append("<u>")

        if i in ruby_by_start:
            hi, rtxt = ruby_by_start[i]
            base_seg = "".join(chars[k]["ch"] for k in range(i, hi + 1))
            plain_parts.append(base_seg)
            html_parts.append(f"<ruby>{html.escape(base_seg)}<rt>{html.escape(rtxt)}</rt></ruby>")
            for k in range(i, hi + 1):
                if k in u_ends:
                    plain_parts.append("</u>")
                    html_parts.append("</u>")
            i = hi + 1
            continue

        ch = chars[i]["ch"]
        plain_parts.append(ch)
        html_parts.append(html.escape(ch))
        if i in u_ends:
            plain_parts.append("</u>")
            html_parts.append("</u>")
        i += 1

    plain = re.sub(r" +", " ", "".join(plain_parts)).strip()
    # Fix adjacent </u><u> merges
    plain = plain.replace("</u><u>", "")
    fhtml = re.sub(r" +", " ", "".join(html_parts)).strip().replace("</u><u>", "")
    return plain, fhtml


def extract_page_lines_with_ruby(page: pymupdf.Page, force_single_col: bool = False) -> list[ExtractedLine]:
    """Extract visual lines from a PDF page, separating ruby kana and detecting underlines/blanks.

    - Small kana spans (size <= 0.72 * median_body_size) sitting immediately above a base line
      are stripped from `text` (no glued `漢かん字じ`) and rendered as `<ruby>Kanji<rt>kana</rt></ruby>`
      in `furigana_html`.
    - Thin horizontal drawings from `page.get_drawings()` under text wrap targets in `<u>...</u>`,
      while horizontal blank lines without overlapping text become `＿＿`.
    - Handles 2-column landscape pages (e.g., 1032x729 in 26 DE) in left-then-right reading order.
    """
    raw_dict = page.get_text("dict")
    all_spans: list[SpanItem] = []
    char_sizes: list[float] = []

    for blk in raw_dict.get("blocks", []):
        for ln in blk.get("lines", []):
            for sp in ln.get("spans", []):
                txt = sp.get("text", "")
                if not txt.strip():
                    continue
                sz = float(sp.get("size", 12.0))
                # Skip stray oversized single-char pen marks (&, X, -) in annotated PDFs
                if sz >= 24.0 and len(txt.strip()) <= 2 and txt.strip() in ("&", "X", "-", "·", "×", "○"):
                    continue
                x0, y0, x1, y1 = sp["bbox"]
                item = SpanItem(
                    text=txt,
                    x0=x0, y0=y0, x1=x1, y1=y1,
                    size=sz,
                    color=int(sp.get("color", 0)),
                    flags=int(sp.get("flags", 0)),
                )
                all_spans.append(item)
                if 7.5 <= sz <= 22.0:
                    char_sizes.extend([sz] * max(len(txt.strip()), 1))

    if not all_spans:
        return []

    median_body = statistics.median(char_sizes) if char_sizes else statistics.median(s.size for s in all_spans)
    ruby_threshold = 0.72 * median_body

    # Determine column split for landscape 2-up pages
    w = page.rect.width
    h = page.rect.height
    is_two_col = False
    if not force_single_col and w > h * 1.15:
        mid = w / 2.0
        left_cnt = sum(1 for s in all_spans if (s.x0 + s.x1) / 2.0 < mid - 10 and s.size >= 8.0)
        right_cnt = sum(1 for s in all_spans if (s.x0 + s.x1) / 2.0 >= mid + 10 and s.size >= 8.0)
        cross_cnt = sum(1 for s in all_spans if s.x0 < mid - 30 and s.x1 > mid + 30 and s.size >= 8.0)
        if left_cnt >= 3 and right_cnt >= 3 and cross_cnt <= 2:
            is_two_col = True

    col_ranges = [(0.0, w / 2.0), (w / 2.0, w)] if is_two_col else [(0.0, w)]

    # Collect horizontal underline / blank drawings
    horiz_rects: list[tuple[float, float, float, float]] = []
    for d in page.get_drawings():
        rect = d.get("rect")
        if rect is None:
            continue
        rw = rect.x1 - rect.x0
        rh = rect.y1 - rect.y0
        # Exclude wide colored highlighter strokes (width ~21pt)
        stroke_w = d.get("width")
        col = d.get("color")
        if stroke_w and stroke_w >= 8.0:
            continue
        if col and col not in ((0.0, 0.0, 0.0), None):
            continue
        if rh <= 3.5 and 8.0 <= rw <= (w / (2.0 if is_two_col else 1.0)) * 0.85:
            horiz_rects.append((rect.x0, rect.y0, rect.x1, rect.y1))

    extracted: list[ExtractedLine] = []
    for col_idx, (cx_min, cx_max) in enumerate(col_ranges):
        col_spans = [
            s for s in all_spans
            if cx_min - 5.0 <= (s.x0 + s.x1) / 2.0 < cx_max + (5.0 if col_idx == len(col_ranges) - 1 else -1.0)
        ]
        if not col_spans:
            continue

        # Identify candidate ruby spans vs base spans
        cand_rubies: list[SpanItem] = []
        base_spans: list[SpanItem] = []
        for s in col_spans:
            if s.size <= ruby_threshold and is_kana_only(s.text):
                cand_rubies.append(s)
            else:
                base_spans.append(s)

        # Group base_spans into visual lines by y_center
        base_spans.sort(key=lambda s: ((s.y0 + s.y1) / 2.0, s.x0))
        y_tol = max(4.0, 0.45 * median_body)
        raw_lines: list[list[SpanItem]] = []
        for s in base_spans:
            sy = (s.y0 + s.y1) / 2.0
            if raw_lines:
                prev_y = statistics.mean((x.y0 + x.y1) / 2.0 for x in raw_lines[-1])
                if abs(sy - prev_y) <= y_tol:
                    raw_lines[-1].append(s)
                    continue
            raw_lines.append([s])

        # Verify candidate rubies sit immediately above a base line; unmatched ones return as base lines
        line_rubies: dict[int, list[SpanItem]] = {i: [] for i in range(len(raw_lines))}
        orphan_rubies: list[SpanItem] = []
        line_bounds = [
            (min(s.x0 for s in ln), min(s.y0 for s in ln), max(s.x1 for s in ln), max(s.y1 for s in ln))
            for ln in raw_lines
        ]
        for rb in cand_rubies:
            matched_li = None
            best_dy = 1e9
            for li, (lx0, ly0, lx1, ly1) in enumerate(line_bounds):
                dy = ly0 - rb.y0
                if 0.0 <= dy <= median_body * 1.6 and rb.y1 <= ly0 + 3.5:
                    # Check x-overlap with at least one span in the line
                    if rb.x1 >= lx0 - 4.0 and rb.x0 <= lx1 + 4.0:
                        if dy < best_dy:
                            best_dy = dy
                            matched_li = li
            if matched_li is not None:
                line_rubies[matched_li].append(rb)
            else:
                orphan_rubies.append(rb)

        if orphan_rubies:
            for s in orphan_rubies:
                raw_lines.append([s])
                line_rubies[len(raw_lines) - 1] = []
            # Re-sort lines vertically
            order = sorted(range(len(raw_lines)), key=lambda idx: min(x.y0 for x in raw_lines[idx]))
            raw_lines = [raw_lines[i] for i in order]
            line_rubies = {new_i: line_rubies[old_i] for new_i, old_i in enumerate(order)}
            line_bounds = [
                (min(s.x0 for s in ln), min(s.y0 for s in ln), max(s.x1 for s in ln), max(s.y1 for s in ln))
                for ln in raw_lines
            ]

        # Match horizontal drawings in this column to lines (underline vs blank)
        col_horiz = [
            hr for hr in horiz_rects
            if cx_min - 5.0 <= (hr[0] + hr[2]) / 2.0 < cx_max + 5.0
        ]
        line_underlines: dict[int, list[tuple[float, float]]] = {i: [] for i in range(len(raw_lines))}
        line_blanks: dict[int, list[tuple[float, float]]] = {i: [] for i in range(len(raw_lines))}

        for hx0, hy0, hx1, hy1 in col_horiz:
            best_li = None
            best_score = 1e9
            for li, (lx0, ly0, lx1, ly1) in enumerate(line_bounds):
                # Horizontal line is near bottom of text line
                if ly0 - 2.0 <= hy0 <= ly1 + 6.5 and hx1 >= lx0 - 15.0 and hx0 <= lx1 + 15.0:
                    dist = abs(hy0 - ly1)
                    if dist < best_score:
                        best_score = dist
                        best_li = li
            if best_li is None:
                continue
            # Check if any non-space text span overlaps [hx0, hx1]
            has_text_overlap = False
            for sp in raw_lines[best_li]:
                for ch, chx0, chx1 in _estimate_char_boxes(sp):
                    if ch.strip() and chx1 >= hx0 + 1.5 and chx0 <= hx1 - 1.5:
                        has_text_overlap = True
                        break
                if has_text_overlap:
                    break
            if has_text_overlap:
                line_underlines[best_li].append((hx0, hx1))
            else:
                line_blanks[best_li].append((hx0, hx1))

        for li, ln_spans in enumerate(raw_lines):
            plain, fhtml = _render_line_with_ruby_and_underlines(
                ln_spans,
                line_rubies[li],
                line_underlines[li],
                line_blanks[li],
            )
            if not plain:
                continue
            lx0, ly0, lx1, ly1 = line_bounds[li]
            colors = {s.color for s in ln_spans}
            is_bold = any(bool(s.flags & 16) for s in ln_spans)
            extracted.append(
                ExtractedLine(
                    text=plain,
                    furigana_html=fhtml,
                    x0=lx0, y0=ly0, x1=lx1, y1=ly1,
                    col_idx=col_idx,
                    colors=colors,
                    is_bold=is_bold,
                )
            )

    return extracted


# ---------------------------------------------------------------------------
# Generic JLPT Question & Option Parsers
# ---------------------------------------------------------------------------

_Q_PREFIX_RE = re.compile(
    r"^(?:[\[［「【]\s*(\d{1,3})\s*[\]］」】]|(\d{1,3})\s*[\.．]|(\d{1,2})\s+(?=\S))"
)
_OPT_CIRCLED_RE = re.compile(r"([①②③④⑤⑥⑦⑧])")
_OPT_NUM_RE = re.compile(r"(?:^|\s)([1-4])\s*[\.．、](?!\d)\s*")
_OPT_BARE_NUM_RE = re.compile(r"^([1-4])\s+(.+)$")


def _is_footer_or_header_line(text: str) -> bool:
    norm = normalize_digits_punct(text.strip())
    if not norm:
        return True
    if re.fullmatch(r"[-‐‑‒–—]?\s*\d{1,2}\s*[-‐‑‒–—]?", norm):
        return True
    if re.fullmatch(r"N3-\d+b?", norm, re.IGNORECASE):
        return True
    if re.match(r"^N3-\d+\s+言語知識", norm):
        return True
    if re.match(r"^3-\d+\s+言語知識", norm):
        return True
    if norm in ("言語知識(文字・語彙)", "言語知識(文法)・読解", "【文法】", "【読解】", "(配点1点)", "(配点2点)", "(配点5点)"):
        return True
    if re.match(r"^団体名[:：]|^企業名[:：]|^名前[:：]", norm):
        return True
    if "TRUNG TÂM TIẾNG NHẬT VÔ DIỆN" in text or "Lịch live chữa đề" in text or "Nhận tài liệu miễn phí" in text:
        return True
    return False


def _extract_circled_options(block_text: str, block_html: str = "") -> tuple[str, str, list[str]]:
    """Split a question block containing ①②③④ (including 2x2 grid ①③②④ or typo ② twice) into (stem, stem_html, options)."""
    matches = list(_OPT_CIRCLED_RE.finditer(block_text))
    if len(matches) < 3:
        return block_text.strip(), block_html.strip(), []

    c_map = {"①": 1, "②": 2, "③": 3, "④": 4, "⑤": 1, "⑥": 2, "⑦": 3, "⑧": 4}
    # Prefer ①..④; fallback to ⑤..⑧ only if no ①..④ run exists
    cand_4 = [m for m in matches if m.group(1) in ("①", "②", "③", "④")]
    if len(cand_4) < 3:
        cand_4 = [m for m in matches if m.group(1) in ("⑤", "⑥", "⑦", "⑧")]
    if len(cand_4) < 3:
        return block_text.strip(), block_html.strip(), []

    start_idx = None
    # Scan backwards for a ① (or ⑤) starting a 4-option (or 3-option) tail, supporting 1-3-2-4 grid order
    for idx in range(len(cand_4) - 3, -1, -1):
        if c_map[cand_4[idx].group(1)] == 1:
            rem = cand_4[idx:]
            if len(rem) >= 4:
                nums = [c_map[m.group(1)] for m in rem[:4]]
                if set(nums) == {1, 2, 3, 4} or (nums[0] == 1 and nums[1] == 2 and nums[3] in (3, 4)):
                    start_idx = idx
                    break
            elif len(rem) >= 3 and c_map[rem[1].group(1)] == 2 and start_idx is None:
                start_idx = idx
    if start_idx is None:
        return block_text.strip(), block_html.strip(), []

    take = 4 if start_idx + 3 < len(cand_4) else 3
    chosen = cand_4[start_idx:start_idx + take]
    stem = block_text[:chosen[0].start()].strip()
    raw_opts: list[tuple[int, str]] = []
    for k, m in enumerate(chosen):
        seg_start = m.end()
        seg_end = chosen[k + 1].start() if k + 1 < len(chosen) else len(block_text)
        raw_opts.append((c_map[m.group(1)], clean_spaces(block_text[seg_start:seg_end])))

    # If 2x2 grid order like [1, 3, 2, 4], reorder options to [1, 2, 3, 4]
    if take == 4 and [x[0] for x in raw_opts] == [1, 3, 2, 4]:
        raw_opts.sort(key=lambda x: x[0])
    opts = [x[1] for x in raw_opts]

    stem_html = block_html
    if block_html:
        hm = [m for m in _OPT_CIRCLED_RE.finditer(block_html) if m.group(1) in (cand_4[0].group(1), "①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧")]
        if len(hm) > start_idx:
            # Find matching marker position near chosen[0]
            target_char = chosen[0].group(1)
            for h_m in reversed(hm):
                if h_m.group(1) == target_char and len(hm) - hm.index(h_m) >= take:
                    stem_html = block_html[:h_m.start()].strip()
                    break
    return stem, stem_html, opts


def _extract_numbered_options(lines_plain: list[str], lines_html: list[str]) -> tuple[str, str, list[str]]:
    """Split lines using `1. ... 2. ... 3. ... 4. ...` or bare `1 ... 2 ...` into (stem, stem_html, options)."""
    joined = "\n".join(lines_plain)
    joined_html = "\n".join(lines_html)
    norm_joined = normalize_digits_punct(joined)

    # Try 1. 2. 3. 4. pattern (also tolerating missing dot on `1 ` when followed by `2.`)
    matches = list(_OPT_NUM_RE.finditer(norm_joined))
    if not matches or int(matches[0].group(1)) == 2:
        m1 = re.search(r"(?:^|\s)(1)\s+(?=\S)", norm_joined)
        if m1 and matches and int(matches[0].group(1)) == 2 and m1.start() < matches[0].start():
            matches = [m1] + matches
    # Look for sequence 1 -> 2 -> 3 -> 4
    seq_positions: list[re.Match] = []
    expected = 1
    for m in matches:
        val = int(m.group(1))
        if val == expected:
            seq_positions.append(m)
            expected += 1
            if expected == 5:
                break
        elif val == 1 and expected > 1 and len(seq_positions) < 3:
            seq_positions = [m]
            expected = 2

    if len(seq_positions) in (3, 4):
        stem = clean_spaces(joined[:seq_positions[0].start()])
        opts = []
        for k, m in enumerate(seq_positions):
            seg_start = m.end()
            seg_end = seq_positions[k + 1].start() if k + 1 < len(seq_positions) else len(joined)
            opts.append(clean_spaces(joined[seg_start:seg_end]))
        stem_html = joined_html
        hm_matches = list(_OPT_NUM_RE.finditer(normalize_digits_punct(joined_html)))
        for hm in hm_matches:
            if int(hm.group(1)) == 1:
                stem_html = clean_spaces(joined_html[:hm.start()])
                break
        return stem, stem_html, opts

    # Fallback: line-start bare `1 ... 2 ... 3 ... 4 ...` (as in N3-13 / N3-21)
    opt_line_indices: list[tuple[int, int, str]] = []
    for li, ln in enumerate(lines_plain):
        nln = normalize_digits_punct(ln.strip())
        # Multiple options on same line: "1 xxx 2 yyy"
        parts = re.split(r"(?:^|\s+)(?=[1-4]\s+\S)", nln)
        for pt in parts:
            mb = _OPT_BARE_NUM_RE.match(pt.strip())
            if mb:
                opt_line_indices.append((li, int(mb.group(1)), mb.group(2).strip()))

    # Find contiguous 1,2,3,(4)
    if opt_line_indices:
        best_seq: list[tuple[int, int, str]] = []
        cur: list[tuple[int, int, str]] = []
        exp = 1
        for item in opt_line_indices:
            if item[1] == exp:
                cur.append(item)
                exp += 1
                if exp == 5:
                    best_seq = cur
                    break
            elif item[1] == 1:
                cur = [item]
                exp = 2
        if not best_seq and len(cur) >= 3:
            best_seq = cur
        if len(best_seq) in (3, 4):
            first_li = best_seq[0][0]
            stem = clean_spaces(" ".join(lines_plain[:first_li]))
            stem_html = clean_spaces(" ".join(lines_html[:first_li]))
            return stem, stem_html, [clean_spaces(x[2]) for x in best_seq]

    return clean_spaces(joined), clean_spaces(joined_html), []


def _find_evidence_quote(stem_ja: str, passage_ja: str) -> str:
    """Deterministically locate a quoted/key sentence in the passage for reading questions."""
    if not passage_ja:
        return ""
    clean_stem = re.sub(r"</?u>", "", stem_ja)
    quotes = re.findall(r"「([^」]{4,80})」", clean_stem)
    sentences = re.split(r"(?<=[。！？\n])", passage_ja)
    for q in quotes:
        for sent in sentences:
            if q in sent:
                return clean_spaces(sent)[:240]
    # Fallback: longest kanji compound overlap (>=3 chars)
    terms = sorted(set(re.findall(r"[\u4e00-\u9faf]{2,6}", clean_stem)), key=len, reverse=True)
    for t in terms[:4]:
        for sent in sentences:
            if t in sent and len(sent.strip()) >= 10:
                return clean_spaces(sent)[:240]
    return ""


# ---------------------------------------------------------------------------
# Task 2: Parse 26 DE - 日本語能力試験N3 .pdf
# ---------------------------------------------------------------------------

def _detect_26de_answer_groups(doc: pymupdf.Document) -> list[list[int]]:
    """Detect all contiguous 解答 answer page groups (1-based page numbers)."""
    ans_pages: set[int] = set()
    for i, page in enumerate(doc):
        pno = i + 1
        txt = page.get_text("text")
        head = txt[:300]
        # Never treat the first page of the next exam as an answer continuation page
        if "団体名" in txt[:400] or "30 分" in txt[:400] or "語彙知識（文字・語彙）" in txt[:250] or re.search(r"[NＮ]3-\d+b?", txt[:120]):
            if "解答" not in head:
                continue
        if "解答" in head and "解答の仕方" not in txt[:500] and "解答用紙" not in txt[:500]:
            ans_pages.add(pno)
        elif pno - 1 in ans_pages:
            norm_head = normalize_digits_punct(head)
            norm_all = normalize_digits_punct(txt)
            if (("文法" in norm_head and "読解" in norm_head) or ("配点" in norm_all and "[34]" in norm_all)) and "問題I：" not in norm_head and "問題1 " not in norm_head:
                ans_pages.add(pno)
        elif re.match(r"^\s*\[1\]\s*\[2\]\s*\[3\]", normalize_digits_punct(txt[:80])):
            ans_pages.add(pno)

    groups: list[list[int]] = []
    for pno in sorted(ans_pages):
        if not groups or pno != groups[-1][-1] + 1:
            groups.append([pno])
        else:
            groups[-1].append(pno)
    return groups


def _parse_26de_answer_group(doc: pymupdf.Document, page_nums: list[int]) -> tuple[dict[int, int | None], dict[int, int | None]]:
    """Parse Moji-Goi and Bunpou-Dokkai answer tables using NFKC + (y, x) coordinates."""
    moji_ans: dict[int, int | None] = {}
    bun_ans: dict[int, int | None] = {}

    for idx, pno in enumerate(page_nums):
        page = doc[pno - 1]
        lines_q: list[tuple[float, float, int]] = []
        lines_a: list[tuple[float, float, int]] = []

        # Collect spans and merge adjacent spans on same y (e.g. '［' + '27]')
        raw_spans = []
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    txt = normalize_digits_punct(s["text"]).strip()
                    if txt:
                        raw_spans.append((s["bbox"][0], s["bbox"][1], s["bbox"][2], s["bbox"][3], s["size"], txt))

        # Group spans by close y and x gap < 6pt
        raw_spans.sort(key=lambda z: (round(z[1], 1), z[0]))
        merged_spans = []
        for sp in raw_spans:
            if merged_spans:
                px0, py0, px1, py1, psz, ptxt = merged_spans[-1]
                if abs(sp[1] - py0) < 4.5 and 0 <= sp[0] - px1 <= 4.0 and sp[4] < 20 and psz < 20:
                    if ("[" in ptxt and "]" not in ptxt) or (ptxt.endswith("[")):
                        merged_spans[-1] = (px0, min(py0, sp[1]), sp[2], max(py1, sp[3]), psz, ptxt + sp[5])
                        continue
            merged_spans.append(sp)

        for x0, y0, x1, y1, sz, txt in merged_spans:
            if sz >= 20:
                continue
            # Ignore P327 `参考文` example sentences containing `1. ... 2. ...`
            if "参考文" in txt or re.search(r"[⑭⑮⑯⑰⑱]", txt):
                continue
            tokens = re.findall(r"\[?\d{1,2}\]|\b[1-5]\b", txt)
            if not tokens:
                continue
            total_len = max(len(txt), 1)
            pos = 0
            for tok in tokens:
                f = txt.find(tok, pos)
                if f < 0:
                    f = pos
                pos = f + len(tok)
                cx = x0 + (x1 - x0) * ((f + len(tok) / 2.0) / total_len)
                cy = (y0 + y1) / 2.0
                mq = re.fullmatch(r"\[?(\d{1,2})\]", tok)
                if mq:
                    lines_q.append((cy, cx, int(mq.group(1))))
                elif re.fullmatch(r"[1-5]", tok):
                    lines_a.append((cy, cx, int(tok)))

        target = moji_ans if idx == 0 else bun_ans
        used_a: set[int] = set()
        for qy, qx, qnum in sorted(lines_q):
            best = None
            best_d = 1e9
            for ai, (ay, ax, aval) in enumerate(lines_a):
                if ai in used_a:
                    continue
                dy = ay - qy
                dx = abs(ax - qx)
                if 3.0 <= dy <= 48.0 and dx <= 30.0:
                    d = dy + dx * 1.5
                    if d < best_d:
                        best_d = d
                        best = (ai, aval)
            if best:
                used_a.add(best[0])
                target[qnum] = best[1]
            else:
                target.setdefault(qnum, None)

        # Handle cross-page overflow (N3-21 P327 [28]..[33] -> P328 top row answers)
        if idx >= 2:
            unmatched_q = sorted(q for q, v in bun_ans.items() if v is None)
            top_unmatched_a = sorted(
                [(ay, ax, aval) for ai, (ay, ax, aval) in enumerate(lines_a) if ai not in used_a and ay < 80],
                key=lambda z: z[1],
            )
            if unmatched_q and len(unmatched_q) == len(top_unmatched_a):
                for q, (_, _, aval) in zip(unmatched_q, top_unmatched_a):
                    bun_ans[q] = aval

    return moji_ans, bun_ans


def _split_question_blocks(
    lines: list[ExtractedLine],
    section_code: str,
    exam_key: str,
    source_path: str,
    ans_map: dict[int, int | None],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Parse Moji-Goi or Bunpou-Dokkai lines into structured questions and passages."""
    questions: list[dict[str, Any]] = []
    passages: list[dict[str, Any]] = []

    current_mondai = 1
    in_example_block = False
    current_passage_lines: list[ExtractedLine] = []
    current_passage_key: str | None = None
    passage_counter_by_mondai: dict[int, int] = {}

    # Buffer for current question
    q_num: int | None = None
    q_lines: list[ExtractedLine] = []
    q_mondai: int = 1
    q_passage_key: str | None = None

    def flush_passage() -> str | None:
        nonlocal current_passage_lines, current_passage_key
        if not current_passage_lines:
            return current_passage_key
        # Filter out pure instruction lines at top if needed; keep content
        txt = "\n".join(ln.text for ln in current_passage_lines).strip()
        fhtml = "<br/>".join(ln.furigana_html for ln in current_passage_lines).strip()
        if len(txt) >= 20:
            passage_counter_by_mondai[current_mondai] = passage_counter_by_mondai.get(current_mondai, 0) + 1
            sub_idx = passage_counter_by_mondai[current_mondai]
            pkey = f"{exam_key}_{section_code}_m{current_mondai}_p{sub_idx}"
            passages.append({
                "passage_key": pkey,
                "exam_key": exam_key,
                "section_code": section_code,
                "mondai_number": current_mondai,
                "title": f"問題{current_mondai} ({sub_idx})",
                "content_ja": txt,
                "content_furigana_html": fhtml,
                "translation_vi": "",
                "media_image_path": None,
                "transcript_ja": "",
                "transcript_vi": "",
            })
            current_passage_key = pkey
        current_passage_lines = []
        return current_passage_key

    def flush_question() -> None:
        nonlocal q_num, q_lines, q_mondai, q_passage_key
        if q_num is None or not q_lines:
            q_num = None
            q_lines = []
            return
        joined_plain = re.sub(r"^<u>(\d{1,2})</u>", r"\1", "\n".join(ln.text for ln in q_lines))
        joined_html = re.sub(r"^<u>(\d{1,2})</u>", r"\1", "\n".join(ln.furigana_html for ln in q_lines))

        # Strip leading question number token
        joined_plain_no_num = _Q_PREFIX_RE.sub("", joined_plain, count=1).strip()
        joined_html_no_num = _Q_PREFIX_RE.sub("", joined_html, count=1).strip()

        if "①" in joined_plain_no_num or "⑤" in joined_plain_no_num:
            stem, stem_html, opts = _extract_circled_options(joined_plain_no_num, joined_html_no_num)
        else:
            p_lines = [_Q_PREFIX_RE.sub("", re.sub(r"^<u>(\d{1,2})</u>", r"\1", ln.text), count=1) if idx == 0 else ln.text for idx, ln in enumerate(q_lines)]
            h_lines = [_Q_PREFIX_RE.sub("", re.sub(r"^<u>(\d{1,2})</u>", r"\1", ln.furigana_html), count=1) if idx == 0 else ln.furigana_html for idx, ln in enumerate(q_lines)]
            stem, stem_html, opts = _extract_numbered_options(p_lines, h_lines)

        # Determine skill_domain
        if section_code == "moji_goi":
            skill = "kanji" if q_mondai in (1, 2) else "vocab"
        else:
            skill = "grammar" if q_mondai in (1, 2, 3) else "reading"

        # Synthesize clean stem for passage-cloze grammar (Mondai 3) when question block only holds [19] + options
        if skill == "grammar" and q_mondai == 3 and not clean_spaces(stem) and q_passage_key:
            stem = f"（ {q_num} ）に入る最もよいものを1・2・3・4から一つ選びなさい。"
            stem_html = html.escape(stem)

        corr = ans_map.get(q_num)
        if corr not in (1, 2, 3, 4):
            corr = None

        # Locate passage content for evidence quote if reading
        ev_quote = ""
        if skill == "reading" and q_passage_key:
            p_obj = next((p for p in reversed(passages) if p["passage_key"] == q_passage_key), None)
            if p_obj:
                ev_quote = _find_evidence_quote(stem, p_obj["content_ja"])

        questions.append(
            make_question(
                exam_key=exam_key,
                section_code=section_code,
                passage_key=q_passage_key,
                source_path=source_path,
                skill_domain=skill,
                mondai_number=q_mondai,
                question_number=q_num,
                stem_ja=stem,
                stem_furigana_html=stem_html,
                options=opts,
                correct_option=corr,
                evidence_quote_ja=ev_quote,
                tags=[f"exam:{exam_key}", f"mondai:{q_mondai}"],
            )
        )
        q_num = None
        q_lines = []

    mondai_header_re = re.compile(r"^\s*問題\s*([ⅠⅡⅢⅣⅤⅥⅦIＶ1-7１-７]+)")
    sub_passage_re = re.compile(
        r"^(?:[＊\*]\s*(?:問題)?[ⅠⅡⅢⅣⅤⅥⅦIV1-7]+\s*[（(]\s*\d+\s*[）)]|[（(]\s*[1-4１-４]\s*[）)]$)"
    )

    # Detect whether this section predominantly uses bracketed `[1]` question numbers
    uses_brackets = sum(1 for ln in lines if re.match(r"^\s*[\[［「【]\s*\d{1,2}\s*[\]］」】]", ln.text)) >= 5

    for ln in lines:
        raw_t = ln.text.strip()
        if _is_footer_or_header_line(raw_t):
            continue
        norm_t = normalize_digits_punct(raw_t)

        # Check Mondai header
        m_hdr = mondai_header_re.match(raw_t)
        if m_hdr:
            m_num = parse_roman_or_digit(m_hdr.group(1))
            if m_num is not None and 1 <= m_num <= 7:
                flush_question()
                current_mondai = m_num
                current_passage_lines = []
                current_passage_key = None
                in_example_block = False
                continue

        # Detect (問題例) / (例) / (解答の仕方) / (解答のしかた) / (解答用紙)
        if re.match(r"^\(?(?:問題例|例|解答の仕方|解答のしかた|解答用紙)\)?", norm_t):
            flush_question()
            in_example_block = True
            continue

        # Detect sub-passage markers like `＊ IV（1）` or `（１）` or `問題Ⅴ（２）`
        if section_code == "bunpou_dokkai" and current_mondai >= 4 and sub_passage_re.match(raw_t):
            flush_question()
            current_passage_lines = []
            current_passage_key = None
            in_example_block = False
            continue

        # Check start of a question (strip optional <u>...</u> wrapping the question number like `<u>15</u>`)
        norm_q_check = re.sub(r"^<u>(\d{1,2})</u>", r"\1", norm_t)
        m_q = _Q_PREFIX_RE.match(norm_q_check)
        if m_q:
            cand_num_str = m_q.group(1) or m_q.group(2) or m_q.group(3)
            cand_num = int(cand_num_str)
            # Distinguish question number from option line `1. xxx` or date `2009 年` or notice items `1 利用できる方`
            is_valid_q = False
            if m_q.group(1):  # Explicit bracket `[1]` or `「1」`
                is_valid_q = 1 <= cand_num <= 60
            elif m_q.group(2) and not (uses_brackets and section_code == "bunpou_dokkai" and current_mondai >= 4):
                if cand_num >= 5 or (q_num is None and cand_num >= 1):
                    if q_num is None or cand_num > 4:
                        is_valid_q = True
            elif m_q.group(3) and not (uses_brackets and section_code == "bunpou_dokkai" and current_mondai >= 4):
                if 1 <= cand_num <= 60 and not re.match(r"^\d{1,2}\s*[年月日時分名円ヶ]", norm_t):
                    if q_num is None or (cand_num > 4 and cand_num >= q_num):
                        is_valid_q = True

            if is_valid_q:
                in_example_block = False
                if current_passage_lines:
                    flush_passage()
                flush_question()
                q_num = cand_num
                q_mondai = current_mondai
                q_passage_key = current_passage_key if (section_code == "bunpou_dokkai" and current_mondai >= 3) else None
                q_lines = [ln]
                continue

        if in_example_block:
            continue

        if q_num is not None:
            # Check if footnote `(注...)` belongs to a passage rather than the last question
            if re.match(r"^\(注\d*\)", norm_t) and section_code == "bunpou_dokkai" and current_mondai >= 3:
                flush_question()
                if passages and passages[-1]["mondai_number"] == current_mondai:
                    passages[-1]["content_ja"] += "\n" + raw_t
                    passages[-1]["content_furigana_html"] += "<br/>" + ln.furigana_html
                continue
            # Check if in reading section a new passage started after the previous question's 4 options finished
            if section_code == "bunpou_dokkai" and current_mondai >= 4:
                has_4_opts = sum(len(_OPT_CIRCLED_RE.findall(x.text)) for x in q_lines) >= 4
                if not has_4_opts:
                    norm_q_txt = normalize_digits_punct("\n".join(x.text for x in q_lines))
                    has_4_opts = bool(re.search(r"(?:^|\s)4[\.\s]", norm_q_txt))
                if has_4_opts and not _OPT_CIRCLED_RE.search(raw_t) and not re.match(r"^[1-4][\.．\s]", norm_t):
                    # New passage!
                    flush_question()
                    current_passage_key = None
                    current_passage_lines.append(ln)
                    continue
            q_lines.append(ln)
        else:
            # Accumulate passage text for Mondai 3..7
            if section_code == "bunpou_dokkai" and current_mondai >= 3:
                # Skip instructions like `次の文章を読んで、...`
                if re.match(r"^次の.*文章.*読んで", raw_t) or re.match(r"^つぎの.*文章.*読んで", raw_t):
                    continue
                current_passage_lines.append(ln)

    flush_question()
    return questions, passages


def parse_26_de(pdf_path: Path) -> dict[str, Any]:
    """Parse all exams in `26 DE - 日本語能力試験N3 .pdf`."""
    doc = pymupdf.open(pdf_path)
    ans_groups = _detect_26de_answer_groups(doc)
    source_str = str(pdf_path)

    exams_out: list[dict[str, Any]] = []
    passages_out: list[dict[str, Any]] = []
    questions_out: list[dict[str, Any]] = []
    skipped_duplicates: list[str] = []
    seen_fingerprints: set[str] = set()

    prev_start = 1
    for idx, ans_pages in enumerate(ans_groups, 1):
        exam_end = ans_pages[0] - 1
        exam_pages = list(range(prev_start, exam_end + 1))
        prev_start = ans_pages[-1] + 1

        if not exam_pages:
            continue

        # Determine exam title (N3-1..N3-26)
        first_txt = "\n".join(doc[p - 1].get_text("text") for p in exam_pages[:2])
        m_title = re.search(r"[NＮ]3[-‐‑‒–—]?\s*(\d+b?)", first_txt)
        exam_code = f"N3-{m_title.group(1)}" if m_title else f"N3-part{idx}"
        exam_key = f"26de_{exam_code.lower()}"

        # Deduplicate exact duplicate exam (N3-16b == N3-16)
        fp_text = "".join(doc[p - 1].get_text("text") for p in exam_pages[1:min(5, len(exam_pages))])
        fp_hash = hashlib.sha256(fp_text.encode("utf-8")).hexdigest()
        if fp_hash in seen_fingerprints:
            skipped_duplicates.append(exam_code)
            continue
        seen_fingerprints.add(fp_hash)

        moji_ans, bun_ans = _parse_26de_answer_group(doc, ans_pages)

        # Split exam_pages into moji_goi vs bunpou_dokkai
        moji_lines: list[ExtractedLine] = []
        bun_lines: list[ExtractedLine] = []
        in_bunpou = False

        for pno in exam_pages:
            page = doc[pno - 1]
            # Check raw text for section switch (e.g. N3 語彙知識（文法）・読解 or 【文法】)
            page_lines = extract_page_lines_with_ruby(page)
            for ln in page_lines:
                norm_ln = normalize_digits_punct(ln.text)
                if not in_bunpou and (
                    ("文法" in norm_ln and ("60分" in norm_ln.replace(" ", "") or "70分" in norm_ln.replace(" ", "") or "75分" in norm_ln.replace(" ", "") or "【文法】" in norm_ln))
                    or ("語彙知識(文法" in norm_ln.replace(" ", ""))
                    or ("言語知識(文法" in norm_ln.replace(" ", "") and "文字" not in norm_ln)
                ):
                    in_bunpou = True
                if in_bunpou:
                    bun_lines.append(ln)
                else:
                    moji_lines.append(ln)

        m_qs, _ = _split_question_blocks(moji_lines, "moji_goi", exam_key, source_str, moji_ans)
        b_qs, b_ps = _split_question_blocks(bun_lines, "bunpou_dokkai", exam_key, source_str, bun_ans)

        exams_out.append({
            "exam_key": exam_key,
            "title": f"JLPT N3 Mock {exam_code} (26 DE)",
            "exam_type": "section_pack" if not (m_qs and b_qs) else "full_mock",
            "is_official_format": 1,
            "description": f"Extracted from 26 DE pages {exam_pages[0]}..{exam_pages[-1]} (answers {ans_pages})",
            "source_path": source_str,
            "sections": [
                {"section_code": "moji_goi", "title": "言語知識（文字・語彙）", "time_limit_sec": SECTION_TIME_LIMITS["moji_goi"], "order_index": 1},
                {"section_code": "bunpou_dokkai", "title": "言語知識（文法）・読解", "time_limit_sec": SECTION_TIME_LIMITS["bunpou_dokkai"], "order_index": 2},
            ],
        })
        passages_out.extend(b_ps)
        questions_out.extend(m_qs)
        questions_out.extend(b_qs)

    return {
        "source": {"path_or_url": source_str, "sha256": sha256_file(pdf_path), "source_type": "local_pdf_26de"},
        "exams": exams_out,
        "passages": passages_out,
        "questions": questions_out,
        "skipped_duplicates": skipped_duplicates,
    }


# ---------------------------------------------------------------------------
# Task 3 & 5: OCR Helper + Clean Local Exams (12-2019, 7-2019, 7-2010 DOCX, T7/T12 2026 OCR)
# ---------------------------------------------------------------------------

def _ocr_page_lines(ocr_engine: RapidOCR, page: pymupdf.Page, dpi: int = 300) -> list[ExtractedLine]:
    """Render page at 300 DPI and run RapidOCR, returning sorted ExtractedLines."""
    pix = page.get_pixmap(dpi=dpi)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
    if pix.n == 4:
        img = img[:, :, :3]
    res, _ = ocr_engine(img)
    if not res:
        return []
    boxes = []
    for item in res:
        poly, text, score = item[0], item[1], float(item[2])
        if not text or not text.strip():
            continue
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        boxes.append((min(xs), min(ys), max(xs), max(ys), text.strip()))

    # Cluster into visual lines by y_center
    boxes.sort(key=lambda b: ((b[1] + b[3]) / 2.0, b[0]))
    heights = [b[3] - b[1] for b in boxes if b[3] - b[1] > 4]
    y_tol = max(8.0, (statistics.median(heights) * 0.55) if heights else 15.0)
    lines: list[list[tuple[float, float, float, float, str]]] = []
    for b in boxes:
        cy = (b[1] + b[3]) / 2.0
        if lines:
            py = statistics.mean((x[1] + x[3]) / 2.0 for x in lines[-1])
            if abs(cy - py) <= y_tol:
                lines[-1].append(b)
                continue
        lines.append([b])

    out: list[ExtractedLine] = []
    for ln in lines:
        ln.sort(key=lambda b: b[0])
        txt = clean_spaces(" ".join(b[4] for b in ln))
        out.append(
            ExtractedLine(
                text=txt,
                furigana_html=html.escape(txt),
                x0=min(b[0] for b in ln),
                y0=min(b[1] for b in ln),
                x1=max(b[2] for b in ln),
                y1=max(b[3] for b in ln),
                col_idx=0,
            )
        )
    return out


def _parse_abcd_or_1234_questions(
    lines: list[ExtractedLine],
    exam_key: str,
    source_path: str,
    default_section: str = "moji_goi",
    ans_map: dict[tuple[str, int], int | None] | None = None,
    force_quarantine: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Parse exams formatted with `1. stem` and `A ... B ... C ... D ...` or `1 ... 2 ... 3 ... 4 ...`."""
    questions: list[dict[str, Any]] = []
    passages: list[dict[str, Any]] = []
    section = default_section
    mondai = 1
    q_num: int | None = None
    q_buf: list[str] = []
    q_html: list[str] = []

    abcd_re = re.compile(r"(?:^|\s)([ABCD])\s+(?=\S)")

    def flush() -> None:
        nonlocal q_num, q_buf, q_html
        if q_num is None or not q_buf:
            q_num = None
            q_buf = []
            q_html = []
            return
        raw = "\n".join(q_buf)
        raw_html = "\n".join(q_html)
        norm = normalize_digits_punct(raw)
        # Strip leading number
        norm_no_num = re.sub(r"^(?:\[\d+\]|\d{1,2}[\.\s])\s*", "", norm, count=1)
        html_no_num = re.sub(r"^(?:\[\d+\]|\d{1,2}[\.\s])\s*", "", raw_html, count=1)

        opts: list[str] = []
        stem = norm_no_num
        stem_h = html_no_num

        # Check A B C D options
        m_abcd = list(abcd_re.finditer(norm_no_num))
        seq_abcd: list[re.Match] = []
        exp_letters = ["A", "B", "C", "D"]
        ei = 0
        for m in m_abcd:
            if ei < 4 and m.group(1) == exp_letters[ei]:
                seq_abcd.append(m)
                ei += 1
        if len(seq_abcd) in (3, 4):
            stem = clean_spaces(norm_no_num[:seq_abcd[0].start()])
            for k, m in enumerate(seq_abcd):
                end = seq_abcd[k + 1].start() if k + 1 < len(seq_abcd) else len(norm_no_num)
                opts.append(clean_spaces(norm_no_num[m.end():end]))
            stem_h = html.escape(stem)
        elif "①" in norm_no_num:
            stem, stem_h, opts = _extract_circled_options(norm_no_num, html_no_num)
        else:
            stem, stem_h, opts = _extract_numbered_options(
                [re.sub(r"^(?:\[\d+\]|\d{1,2}[\.\s])\s*", "", x) if i == 0 else x for i, x in enumerate(q_buf)],
                q_html,
            )

        if section == "moji_goi":
            skill = "kanji" if mondai in (1, 2) else "vocab"
        elif section == "choukai":
            skill = "listening"
        else:
            skill = "grammar" if mondai in (1, 2, 3) else "reading"

        if skill == "grammar" and mondai == 3 and not clean_spaces(stem) and passage_key:
            stem = f"（ {q_num} ）に入る最もよいものを1・2・3・4から一つ選びなさい。"
            stem_h = html.escape(stem)

        corr = ans_map.get((section, q_num)) if ans_map else None
        questions.append(
            make_question(
                exam_key=exam_key,
                section_code=section,
                passage_key=None,
                source_path=source_path,
                skill_domain=skill,
                mondai_number=mondai,
                question_number=q_num,
                stem_ja=stem,
                stem_furigana_html=stem_h,
                options=opts,
                correct_option=corr,
                tags=[f"exam:{exam_key}", f"mondai:{mondai}"],
                force_quarantine=force_quarantine,
            )
        )
        q_num = None
        q_buf = []
        q_html = []

    for ln in lines:
        t = ln.text.strip()
        if not t or _is_footer_or_header_line(t):
            continue
        nt = normalize_digits_punct(t)
        # Detect section headers
        if "問題" in nt:
            mh = re.search(r"問題\s*([ⅠⅡⅢⅣⅤⅥⅦIＶ1-7]+)", t)
            if mh:
                m_val = parse_roman_or_digit(mh.group(1))
                if m_val:
                    flush()
                    # Detect switch from moji_goi -> bunpou_dokkai -> choukai
                    if m_val == 11:
                        m_val = 2  # OCR misread 問題II as 問題11
                    if section == "moji_goi" and m_val == 6:
                        # 12-2019 PDF labels Bunpou M1 as 問題6 after Moji-Goi 35
                        section = "bunpou_dokkai"
                        m_val = 1
                    elif section == "moji_goi" and m_val == 1 and ("（  ）" in nt or "（）" in nt or "何を入れますか" in nt or "★" in nt):
                        section = "bunpou_dokkai"
                    if "質問を聞いてください" in nt or "話を聞いて" in nt or "絵を見ながら" in nt:
                        section = "choukai"
                    mondai = m_val
                    continue

        # Detect Choukai question `1 番。` or `1番`
        m_ban = re.match(r"^(\d{1,2})\s*番", nt)
        if m_ban:
            flush()
            section = "choukai"
            q_num = int(m_ban.group(1))
            q_buf = [t]
            q_html = [ln.furigana_html]
            continue

        # Detect `10. stem` or `[10] stem` or `10 stem`
        mq = re.match(r"^(?:\[(\d{1,2})\]|(\d{1,2})\.(?!\d)\s*(?=\S)|(\d{1,2})\s+(?=\S))", nt)
        if mq:
            num = int(mq.group(1) or mq.group(2) or mq.group(3))
            is_opt = False
            if mq.group(2) and num <= 4 and q_num is not None and not re.search(r"[\u4e00-\u9faf]{2,}", nt):
                is_opt = True
            if mq.group(3) and num <= 4 and q_num is not None:
                is_opt = True
            if not is_opt and 1 <= num <= 60:
                flush()
                # If question number resets to 1 during moji_goi after Mondai 5 -> switch to bunpou_dokkai
                if section == "moji_goi" and mondai == 5 and num == 1 and len(questions) >= 25:
                    section = "bunpou_dokkai"
                    mondai = 1
                q_num = num
                q_buf = [t]
                q_html = [ln.furigana_html]
                continue

        if q_num is not None:
            q_buf.append(t)
            q_html.append(ln.furigana_html)

    flush()
    return questions, passages


def parse_clean_and_ocr_exams(ocr_engine: RapidOCR) -> dict[str, Any]:
    """Parse 12-2019 PDF, 7-2019 PDF, 7-2010 DOCX, and scanned T7/T12 2026 PDFs."""
    exams: list[dict[str, Any]] = []
    passages: list[dict[str, Any]] = []
    questions: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []

    # 1. Đề-N3-Full-12-2019.pdf (text on P1..6, P15..18; scanned reading on P7..14; NO answer key -> quarantine)
    if PDF_12_2019.exists():
        doc19 = pymupdf.open(PDF_12_2019)
        sources.append({"path_or_url": str(PDF_12_2019), "sha256": sha256_file(PDF_12_2019), "source_type": "local_pdf_exam"})
        all_lines: list[ExtractedLine] = []
        for idx in range(len(doc19)):
            page = doc19[idx]
            if len(page.get_text("text").strip()) > 20:
                all_lines.extend(extract_page_lines_with_ruby(page))
            elif page.get_images():
                all_lines.extend(_ocr_page_lines(ocr_engine, page, dpi=300))
        qs19, ps19 = _parse_abcd_or_1234_questions(
            all_lines, "jlpt_n3_2019_12", str(PDF_12_2019), force_quarantine=True
        )
        exams.append({
            "exam_key": "jlpt_n3_2019_12",
            "title": "JLPT N3 12/2019 (No Answer Key)",
            "exam_type": "full_mock",
            "is_official_format": 1,
            "description": "Extracted from Đề-N3-Full-12-2019.pdf (pages 7-14 OCR'd; quarantined due to missing answer key)",
            "source_path": str(PDF_12_2019),
            "sections": [
                {"section_code": "moji_goi", "title": "言語知識（文字・語彙）", "time_limit_sec": SECTION_TIME_LIMITS["moji_goi"], "order_index": 1},
                {"section_code": "bunpou_dokkai", "title": "言語知識（文法）・読解", "time_limit_sec": SECTION_TIME_LIMITS["bunpou_dokkai"], "order_index": 2},
                {"section_code": "choukai", "title": "聴解", "time_limit_sec": SECTION_TIME_LIMITS["choukai"], "order_index": 3},
            ],
        })
        passages.extend(ps19)
        questions.extend(qs19)

    # 2. N3-JLPT-7-2019.pdf (Moji-Goi P1..5, NO answer key -> quarantine)
    if PDF_07_2019.exists():
        doc719 = pymupdf.open(PDF_07_2019)
        sources.append({"path_or_url": str(PDF_07_2019), "sha256": sha256_file(PDF_07_2019), "source_type": "local_pdf_exam"})
        lines719: list[ExtractedLine] = []
        for page in doc719:
            lines719.extend(extract_page_lines_with_ruby(page))
        qs719, _ = _parse_abcd_or_1234_questions(
            lines719, "jlpt_n3_2019_07", str(PDF_07_2019), force_quarantine=True
        )
        exams.append({
            "exam_key": "jlpt_n3_2019_07",
            "title": "JLPT N3 07/2019 Moji-Goi (No Answer Key)",
            "exam_type": "section_pack",
            "is_official_format": 1,
            "description": "Extracted from N3-JLPT-7-2019.pdf (quarantined due to missing answer key)",
            "source_path": str(PDF_07_2019),
            "sections": [
                {"section_code": "moji_goi", "title": "言語知識（文字・語彙）", "time_limit_sec": SECTION_TIME_LIMITS["moji_goi"], "order_index": 1},
            ],
        })
        questions.extend(qs719)

    # 3. ĐỀ-N3-7-2010.docx (uses python-docx + FF0000 red runs for answers + underline runs)
    if DOCX_07_2010.exists():
        sources.append({"path_or_url": str(DOCX_07_2010), "sha256": sha256_file(DOCX_07_2010), "source_type": "local_docx_exam"})
        qs10, ps10 = _parse_docx_2010(DOCX_07_2010, "jlpt_n3_2010_07")
        exams.append({
            "exam_key": "jlpt_n3_2010_07",
            "title": "JLPT N3 07/2010 (DOCX Red-Key Verified)",
            "exam_type": "full_mock",
            "is_official_format": 1,
            "description": "Extracted from ĐỀ-N3-7-2010.docx with deterministic FF0000 red answer detection",
            "source_path": str(DOCX_07_2010),
            "sections": [
                {"section_code": "moji_goi", "title": "言語知識（文字・語彙）", "time_limit_sec": SECTION_TIME_LIMITS["moji_goi"], "order_index": 1},
                {"section_code": "bunpou_dokkai", "title": "言語知識（文法）・読解", "time_limit_sec": SECTION_TIME_LIMITS["bunpou_dokkai"], "order_index": 2},
                {"section_code": "choukai", "title": "聴解", "time_limit_sec": SECTION_TIME_LIMITS["choukai"], "order_index": 3},
            ],
        })
        passages.extend(ps10)
        questions.extend(qs10)

    # 4 & 5. Scanned OCR PDFs (300 DPI RapidOCR)
    for ocr_path, ekey, title in [
        (OCR_T7_2026, "ocr_t7_2026", "JLPT N3 Tham Khảo T7.2026 (OCR)"),
        (OCR_T12_2026, "ocr_t12_2026", "JLPT N3 Minh Họa T12.2026 (OCR)"),
    ]:
        if not ocr_path.exists():
            continue
        sources.append({"path_or_url": str(ocr_path), "sha256": sha256_file(ocr_path), "source_type": "local_pdf_ocr"})
        doc_ocr = pymupdf.open(ocr_path)
        o_qs, o_ps = _parse_ocr_scanned_exam(ocr_engine, doc_ocr, ekey, str(ocr_path))
        exams.append({
            "exam_key": ekey,
            "title": title,
            "exam_type": "full_mock",
            "is_official_format": 1,
            "description": f"300 DPI RapidOCR extraction of {ocr_path.name} ({len(doc_ocr)} pages)",
            "source_path": str(ocr_path),
            "sections": [
                {"section_code": "moji_goi", "title": "言語知識（文字・語彙）", "time_limit_sec": SECTION_TIME_LIMITS["moji_goi"], "order_index": 1},
                {"section_code": "bunpou_dokkai", "title": "言語知識（文法）・読解", "time_limit_sec": SECTION_TIME_LIMITS["bunpou_dokkai"], "order_index": 2},
            ],
        })
        passages.extend(o_ps)
        questions.extend(o_qs)

    return {"sources": sources, "exams": exams, "passages": passages, "questions": questions}


def _parse_docx_2010(docx_path: Path, exam_key: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Parse ĐỀ-N3-7-2010.docx preserving underlines (`<u>...</u>`), tables (passages), and red FF0000 answers."""
    d = docx.Document(docx_path)
    source_str = str(docx_path)
    questions: list[dict[str, Any]] = []
    passages: list[dict[str, Any]] = []

    section = "moji_goi"
    mondai = 1
    q_num: int | None = None
    q_lines: list[tuple[str, int | None]] = []  # (text_with_underlines, red_option_if_any)
    passage_key: str | None = None
    p_cnt = 0

    def extract_para_info(para: Paragraph) -> tuple[str, list[str]]:
        parts: list[str] = []
        red_texts: list[str] = []
        for run in para.runs:
            txt = run.text
            if not txt:
                continue
            is_red = bool(run.font.color and run.font.color.rgb and str(run.font.color.rgb).upper() == "FF0000")
            if is_red and txt.strip():
                red_texts.append(txt.strip())
            if run.underline and txt.strip():
                parts.append(f"<u>{txt}</u>")
            else:
                parts.append(txt)
        return "".join(parts).strip(), red_texts

    def detect_red_opt(line_txt: str, red_texts: list[str]) -> int | None:
        if not red_texts:
            return None
        joined_red = normalize_digits_punct(" ".join(red_texts))
        m = re.match(r"^\s*([1-4])(?:\.|\s|$)", joined_red)
        if m:
            return int(m.group(1))
        # Check if red text matches one of the 1..4 options in line_txt
        norm_line = normalize_digits_punct(line_txt)
        for k in (1, 2, 3, 4):
            if re.search(rf"(?:^|\s){k}[\.\s]+{re.escape(joined_red)}", norm_line):
                return k
        return None

    def flush_q() -> None:
        nonlocal q_num, q_lines
        if q_num is None or not q_lines:
            q_num = None
            q_lines = []
            return
        plain_lines = [x[0] for x in q_lines]
        red_opts = [x[1] for x in q_lines if x[1] is not None]
        corr = red_opts[0] if len(red_opts) == 1 else None

        # Strip leading question number
        first = re.sub(r"^\d{1,2}\s*[\.．]?\s*", "", normalize_digits_punct(plain_lines[0]), count=1)
        first = re.sub(r"^\d{1,2}\s*番\s*", "", first, count=1)
        body_lines = [first] + [normalize_digits_punct(x) for x in plain_lines[1:]]
        stem, stem_h, opts = _extract_numbered_options(body_lines, [html.escape(x) for x in body_lines])

        # For Choukai Mondai 5 (only `１ ２ ３` options)
        if section == "choukai" and not opts:
            for bl in body_lines:
                if re.fullmatch(r"1\s+2\s+3(?:\s+4)?", clean_spaces(bl)):
                    opts = clean_spaces(bl).split()
                    stem = clean_spaces(" ".join(x for x in body_lines if x != bl))
                    break

        if section == "moji_goi":
            skill = "kanji" if mondai in (1, 2) else "vocab"
        elif section == "choukai":
            skill = "listening"
        else:
            skill = "grammar" if mondai in (1, 2, 3) else "reading"

        if skill == "grammar" and mondai == 3 and not clean_spaces(stem) and passage_key:
            stem = f"（ {q_num} ）に入る最もよいものを1・2・3・4から一つ選びなさい。"
            stem_h = html.escape(stem)

        ev = ""
        if skill == "reading" and passage_key:
            p_obj = next((p for p in reversed(passages) if p["passage_key"] == passage_key), None)
            if p_obj:
                ev = _find_evidence_quote(stem, p_obj["content_ja"])

        questions.append(
            make_question(
                exam_key=exam_key,
                section_code=section,
                passage_key=passage_key if (section == "bunpou_dokkai" and mondai >= 3) else None,
                source_path=source_str,
                skill_domain=skill,
                mondai_number=mondai,
                question_number=q_num,
                stem_ja=stem,
                stem_furigana_html=stem_h,
                options=opts,
                correct_option=corr,
                evidence_quote_ja=ev,
                tags=[f"exam:{exam_key}", f"mondai:{mondai}"],
            )
        )
        q_num = None
        q_lines = []

    for child in d.element.body:
        tag = child.tag.split("}")[-1]
        if tag == "tbl":
            tbl = Table(child, d)
            tbl_txt = "\n".join(
                " ".join(cell.text.split())
                for row in tbl.rows
                for cell in row.cells
                if cell.text.strip()
            ).strip()
            if len(tbl_txt) >= 30:
                p_cnt += 1
                pkey = f"{exam_key}_{section}_m{mondai}_p{p_cnt}"
                passages.append({
                    "passage_key": pkey,
                    "exam_key": exam_key,
                    "section_code": section,
                    "mondai_number": mondai,
                    "title": f"問題{mondai} ({p_cnt})",
                    "content_ja": tbl_txt,
                    "content_furigana_html": html.escape(tbl_txt),
                    "translation_vi": "",
                    "media_image_path": None,
                    "transcript_ja": "",
                    "transcript_vi": "",
                })
                passage_key = pkey
            continue

        if tag != "p":
            continue

        para = Paragraph(child, d)
        txt, red_texts = extract_para_info(para)
        if not txt:
            continue
        nt = normalize_digits_punct(txt)

        if nt in ("文字語彙", "文字・語彙"):
            flush_q()
            section = "moji_goi"
            mondai = 1
            passage_key = None
            continue
        if "文法" in nt and len(nt) < 20:
            flush_q()
            section = "bunpou_dokkai"
            mondai = 1
            passage_key = None
            continue
        if nt.startswith("聴解"):
            flush_q()
            section = "choukai"
            mondai = 1
            passage_key = None
            continue

        mh = re.match(r"^問題\s*([1-7ⅠⅡⅢⅣⅤⅥⅦIＶ]+)", nt)
        if mh:
            mv = parse_roman_or_digit(mh.group(1))
            if mv:
                flush_q()
                mondai = mv
                passage_key = None
                continue

        # Choukai `1番`
        m_ban = re.match(r"^(\d{1,2})\s*番", nt)
        if m_ban and section == "choukai":
            flush_q()
            q_num = int(m_ban.group(1))
            q_lines = [(txt, detect_red_opt(txt, red_texts))]
            continue

        # Question start `1. ...` or `19 ...`
        mq = re.match(r"^(\d{1,2})\s*[\.．]?\s*(?=\S)", nt)
        if mq:
            num = int(mq.group(1))
            # Avoid confusing option lines `1. ... 2. ...` or single option lines `1. ...`..`4. ...` with question starts
            is_opt_line = False
            if q_num is not None and num in (1, 2, 3, 4):
                # Strip leading question number from q_lines[0] before checking whether 4th option already arrived
                q_body_lines = [re.sub(r"^\d{1,2}\s*[\.．]?\s*", "", normalize_digits_punct(q_lines[0][0]), count=1)] + [
                    normalize_digits_punct(x[0]) for x in q_lines[1:]
                ]
                cur_body_txt = "\n".join(q_body_lines)
                has_opt4 = bool(re.search(r"(?:^|\s)4\s*[\.\s]", cur_body_txt))
                if not has_opt4:
                    is_opt_line = True
            if not is_opt_line and 1 <= num <= 60:
                flush_q()
                q_num = num
                q_lines = [(txt, detect_red_opt(txt, red_texts))]
                continue

        if q_num is not None:
            q_lines.append((txt, detect_red_opt(txt, red_texts)))

    flush_q()
    return questions, passages


def _parse_ocr_scanned_exam(
    ocr_engine: RapidOCR,
    doc: pymupdf.Document,
    exam_key: str,
    source_path: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run 300 DPI RapidOCR on scanned JLPT N3 exam PDFs and match answer key pages."""
    page_lines: list[list[ExtractedLine]] = []
    for page in doc:
        page_lines.append(_ocr_page_lines(ocr_engine, page, dpi=300))

    # Separate answer pages at the end (contain 解答 or 解 and dense [1]..[n] keys)
    ans_start = len(page_lines)
    for idx in range(len(page_lines) - 1, max(-1, len(page_lines) - 6), -1):
        joined = "\n".join(ln.text for ln in page_lines[idx])
        if "解答" in joined or "【解】" in joined or ("問題1" in joined and "[1]" in joined and "[2]" in joined):
            ans_start = idx
        else:
            break

    # Extract OCR answer keys (best-effort deterministic matching; ambiguous -> None -> quarantine)
    ans_map: dict[tuple[str, int], int | None] = {}
    cur_sec = "moji_goi"
    for idx in range(ans_start, len(page_lines)):
        joined = normalize_digits_punct("\n".join(ln.text for ln in page_lines[idx]))
        if "文法" in joined or "読解" in joined:
            cur_sec = "bunpou_dokkai"
        # Match inline `[21] 1 [22] 2 ...`
        for m in re.finditer(r"\[(\d{1,2})\]\s*([1-4])\b", joined):
            ans_map[(cur_sec, int(m.group(1)))] = int(m.group(2))

    exam_lines = [ln for p_lns in page_lines[:ans_start] for ln in p_lns]
    qs, ps = _parse_abcd_or_1234_questions(
        exam_lines, exam_key, source_path, default_section="moji_goi", ans_map=ans_map, force_quarantine=False
    )
    # Mark any OCR question with suspicious/short options or OCR artifacts as quarantine
    for q in qs:
        if len(q["options"]) != 4 or any(len(o) < 1 for o in q["options"]) or q["correct_option"] is None:
            q["status"] = "quarantine"
            if q["correct_option"] not in (1, 2, 3, 4):
                q["correct_option"] = None
    return qs, ps


# ---------------------------------------------------------------------------
# Task 4: Parse VDJ Drill & Answer Memo PDFs
# ---------------------------------------------------------------------------

def _extract_vdj_highlights(page: pymupdf.Page) -> list[tuple[float, float, float, float]]:
    """Extract colored highlighter stroke bboxes (yellow or red-pink) on a VDJ answer page."""
    rects: list[tuple[float, float, float, float]] = []
    for d in page.get_drawings():
        col = d.get("color")
        if not col:
            continue
        r, g, b = col[0], col[1], col[2]
        is_yellow = r > 0.8 and g > 0.8 and b < 0.3
        is_red_hl = r > 0.8 and g < 0.35 and b < 0.35
        if is_yellow or is_red_hl:
            rect = d["rect"]
            w = float(d.get("width") or 12.0)
            pad_y = max(w / 2.0, 6.0)
            rects.append((rect.x0, rect.y0 - pad_y, rect.x1, rect.y1 + pad_y))
    return rects


def _extract_vdj_red_memos(page: pymupdf.Page) -> list[tuple[float, float, str]]:
    """Extract teacher memo text (color 0xd20000) grouped by visual cluster."""
    spans = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if s["color"] == 0xD20000 and s["text"].strip():
                    x0, y0, x1, y1 = s["bbox"]
                    spans.append((y0, x0, x1, y1, s["text"]))
    if not spans:
        return []
    # Merge Vietnamese diacritic split spans on the same y-line (within 6pt y and 12pt x)
    spans.sort(key=lambda z: (round(z[0] / 8.0), z[1]))
    lines: list[list[tuple[float, float, float, float, str]]] = []
    for sp in spans:
        if lines:
            py = statistics.mean(x[0] for x in lines[-1])
            px1 = max(x[2] for x in lines[-1])
            if abs(sp[0] - py) <= 6.0 and sp[1] - px1 <= 18.0:
                lines[-1].append(sp)
                continue
        lines.append([sp])

    out = []
    for ln in lines:
        ln.sort(key=lambda z: z[1])
        txt = clean_spaces("".join(z[4] for z in ln))
        if txt:
            out.append((min(z[0] for z in ln), min(z[1] for z in ln), txt))
    return out


def _parse_vdj_standard_drill(
    clean_pdf: Path,
    memo_pdf: Path | None,
    exam_key: str,
    title: str,
    skill_domain: str,
    mondai_number: int,
    extra_text_answer_pdf: Path | None = None,
    highlight_pdf: Path | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Parse VDJ Kanji / Vocab / Synonym drills using clean question PDF + highlight PDF + red memo PDF."""
    doc_clean = pymupdf.open(clean_pdf)
    doc_hl = pymupdf.open(highlight_pdf) if (highlight_pdf and highlight_pdf != clean_pdf and highlight_pdf.exists()) else doc_clean
    source_str = str(clean_pdf)

    # Optional memo extraction keyed by (page_idx, y_band) or question_number
    memos_by_q: dict[int, list[str]] = {}
    text_ans_by_q: dict[int, int] = {}

    if extra_text_answer_pdf and extra_text_answer_pdf.exists():
        doc_txt = pymupdf.open(extra_text_answer_pdf)
        cur_q = None
        for page in doc_txt:
            for ln in page.get_text("text").splitlines():
                nln = normalize_digits_punct(ln.strip())
                mq = re.match(r"^(\d{1,3})\.\s+\S", nln)
                if mq and not re.match(r"^[1-4]\.\s", nln):
                    cur_q = int(mq.group(1))
                ma = re.search(r"Đáp án:\s*([1-4])\.", nln)
                if ma and cur_q is not None:
                    text_ans_by_q[cur_q] = int(ma.group(1))

    if memo_pdf and memo_pdf.exists():
        doc_memo = pymupdf.open(memo_pdf)
        for pno, page in enumerate(doc_memo):
            page_lines = extract_page_lines_with_ruby(page, force_single_col=True)
            q_anchors: list[tuple[float, int]] = []
            for ln in page_lines:
                if _is_footer_or_header_line(ln.text):
                    continue
                nt = normalize_digits_punct(ln.text)
                mq = re.match(r"^(\d{1,3})\.\s+\S", nt)
                if mq and (int(mq.group(1)) >= 5 or not re.search(r"\b2\.\s", nt)):
                    # Check if stem line (usually left margin x0 < 85)
                    if ln.x0 < 95.0:
                        q_anchors.append((ln.y0, int(mq.group(1))))
            q_anchors.sort()
            red_memos = _extract_vdj_red_memos(page)
            for my, mx, mtxt in red_memos:
                # Attach memo to the nearest question above (or within 25pt above stem)
                target_q = None
                for i, (qy, qn) in enumerate(q_anchors):
                    next_qy = q_anchors[i + 1][0] if i + 1 < len(q_anchors) else 9999.0
                    if qy - 25.0 <= my < next_qy - 12.0:
                        target_q = qn
                        break
                if target_q is not None:
                    memos_by_q.setdefault(target_q, []).append(mtxt)

    # Parse clean questions + highlight overlaps
    questions: list[dict[str, Any]] = []
    cur_q: int | None = None
    cur_stem_parts: list[str] = []
    cur_stem_html: list[str] = []
    cur_opts: list[tuple[int, str, float, float, float, float]] = []  # (opt_idx, text, x0, y0, x1, y1)
    cur_hls: list[tuple[float, float, float, float]] = []

    def flush_vdj() -> None:
        nonlocal cur_q, cur_stem_parts, cur_stem_html, cur_opts, cur_hls
        if cur_q is None:
            return
        # Deduplicate/sort options 1..4
        opt_map = {idx: (txt, x0, y0, x1, y1) for idx, txt, x0, y0, x1, y1 in cur_opts if idx in (1, 2, 3, 4)}
        opts = [opt_map[i][0] for i in (1, 2, 3, 4)] if len(opt_map) == 4 else [x[1] for x in cur_opts]

        # Determine correct_option from highlights overlapping option bboxes
        corr: int | None = None
        if len(opt_map) == 4 and cur_hls:
            hit_counts: dict[int, float] = {}
            for oidx, (otxt, ox0, oy0, ox1, oy1) in opt_map.items():
                for hx0, hy0, hx1, hy1 in cur_hls:
                    ix0, iy0 = max(ox0, hx0), max(oy0, hy0)
                    ix1, iy1 = min(ox1, hx1), min(oy1, hy1)
                    if ix1 > ix0 and iy1 > iy0:
                        area = (ix1 - ix0) * (iy1 - iy0)
                        hit_counts[oidx] = hit_counts.get(oidx, 0.0) + area
            if len(hit_counts) == 1:
                corr = next(iter(hit_counts.keys()))
            elif len(hit_counts) > 1:
                ranked = sorted(hit_counts.items(), key=lambda z: z[1], reverse=True)
                if ranked[0][1] > ranked[1][1] * 2.5:
                    corr = ranked[0][0]

        if corr is None and cur_q in text_ans_by_q:
            corr = text_ans_by_q[cur_q]

        memo_str = "; ".join(dict.fromkeys(memos_by_q.get(cur_q, [])))
        questions.append(
            make_question(
                exam_key=exam_key,
                section_code="moji_goi",
                passage_key=None,
                source_path=source_str,
                skill_domain=skill_domain,
                mondai_number=mondai_number,
                question_number=cur_q,
                stem_ja=" ".join(cur_stem_parts),
                stem_furigana_html=" ".join(cur_stem_html),
                options=opts,
                correct_option=corr,
                explanation_vi=memo_str,
                tags=[f"drill:{exam_key}", "vdj"],
            )
        )
        cur_q = None
        cur_stem_parts = []
        cur_stem_html = []
        cur_opts = []
        cur_hls = []

    for page_idx, page in enumerate(doc_clean):
        # Collect highlights from highlight_pdf (same page index, or all pages if lengths match)
        hl_page = doc_hl[page_idx] if page_idx < len(doc_hl) else page
        hls = _extract_vdj_highlights(hl_page)
        page_lines = extract_page_lines_with_ruby(page, force_single_col=True)
        # Gather exact option span bounding boxes (color == 0x0)
        raw_opt_boxes: list[tuple[float, float, float, float, str]] = []
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    if s["color"] == 0 and s["text"].strip() and s["size"] < 20:
                        raw_opt_boxes.append((*s["bbox"], normalize_digits_punct(s["text"])))

        for ln in page_lines:
            if _is_footer_or_header_line(ln.text):
                continue
            if ln.colors == {0xD20000} or ln.colors == {0xFF0000}:
                continue
            nt = normalize_digits_punct(ln.text)
            if re.match(r"^(?:215|240|300|TỔNG HỢP)\s", nt) or nt.startswith("Dạng ") or nt.startswith("THÁNG "):
                continue

            # Stem line: x0 < 95 and starts with `N. ...`
            mq = re.match(r"^(\d{1,3})\.\s+(.+)$", nt)
            if mq and ln.x0 < 95.0:
                # In Usage (Cách dùng đúng), stem is `1. 看板` (x0~54), options are `1. ...` (also x0~54!)
                # Distinguish stem vs option in Usage: stem `1. 看板` has NO `。` and <= 15 chars, OR options reset 1..4
                cand_n = int(mq.group(1))
                is_usage_opt = (
                    skill_domain == "vocab"
                    and mondai_number == 5
                    and cur_q is not None
                    and cand_n in (1, 2, 3, 4)
                    and len(cur_opts) == cand_n - 1
                    and ("。" in nt or len(mq.group(2)) > 12)
                )
                if not is_usage_opt:
                    flush_vdj()
                    cur_q = cand_n
                    cur_stem_parts = [re.sub(r"^\d{1,3}\.\s+", "", ln.text, count=1)]
                    cur_stem_html = [re.sub(r"^\d{1,3}\.\s+", "", ln.furigana_html, count=1)]
                    cur_hls = hls
                    continue

            if cur_q is None:
                continue

            # Check if line contains options `1. ... 2. ...`
            if re.search(r"(?:^|\s)[1-4]\.\s+\S", nt):
                opt_matches = list(re.finditer(r"(?:^|\s)([1-4])\.\s+", nt))
                if opt_matches:
                    # Find matching raw spans on the same y-band for exact pixel x0..x1
                    band_spans = sorted(
                        [rb for rb in raw_opt_boxes if abs(rb[1] - ln.y0) <= 6.5],
                        key=lambda z: z[0],
                    )
                    for k, om in enumerate(opt_matches):
                        oidx = int(om.group(1))
                        seg_end = opt_matches[k + 1].start() if k + 1 < len(opt_matches) else len(nt)
                        otxt = clean_spaces(nt[om.end():seg_end])
                        # Locate exact span x0..x1 containing `f"{oidx}."`
                        lx0 = ln.x0 + (ln.x1 - ln.x0) * (om.start() / max(len(nt), 1))
                        lx1 = ln.x0 + (ln.x1 - ln.x0) * (seg_end / max(len(nt), 1))
                        for bx0, by0, bx1, by1, btxt in band_spans:
                            bm = re.search(rf"(?:^|\s){oidx}\.\s+", btxt)
                            if bm:
                                b_opts = list(re.finditer(r"(?:^|\s)([1-4])\.\s+", btxt))
                                if len(b_opts) == 1:
                                    lx0, lx1 = bx0, bx1
                                else:
                                    # Multiple options in one span (e.g. `1. かんぜん  2. かんたん  3. けんぜん  4. けんたん`)
                                    for bi, bom in enumerate(b_opts):
                                        if int(bom.group(1)) == oidx:
                                            b_end = b_opts[bi + 1].start() if bi + 1 < len(b_opts) else len(btxt)
                                            lx0 = bx0 + (bx1 - bx0) * (bom.start() / max(len(btxt), 1))
                                            lx1 = bx0 + (bx1 - bx0) * (b_end / max(len(btxt), 1))
                                            break
                                break
                        cur_opts.append((oidx, otxt, lx0, ln.y0, lx1, ln.y1))
                    continue

            # Continuation of stem
            cur_stem_parts.append(ln.text)
            cur_stem_html.append(ln.furigana_html)

    flush_vdj()

    exam_meta = {
        "exam_key": exam_key,
        "title": title,
        "exam_type": "skill_drill",
        "is_official_format": 0,
        "description": f"VDJ drill parsed from {clean_pdf.name}",
        "source_path": source_str,
        "sections": [
            {"section_code": "moji_goi", "title": title, "time_limit_sec": max(300, len(questions) * 30), "order_index": 1}
        ],
    }
    return exam_meta, questions


def parse_all_vdj_drills() -> dict[str, Any]:
    sources: list[dict[str, Any]] = []
    exams: list[dict[str, Any]] = []
    questions: list[dict[str, Any]] = []

    configs = [
        (VDJ_KANJI_CLEAN, VDJ_KANJI_LIVE, "vdj_kanji_300", "VDJ 300 Kanji Trúng Tủ N3", "kanji", 1, VDJ_KANJI_100, VDJ_KANJI_LIVE),
        (VDJ_VOCAB_CLEAN, VDJ_VOCAB_MEMO, "vdj_vocab_240", "VDJ 240 Câu Tập Từ Vựng N3", "vocab", 3, None, None),
        (VDJ_SYN_CLEAN, VDJ_SYN_MEMO, "vdj_synonym_200", "VDJ 200 Câu Đồng Nghĩa N3", "vocab", 4, None, None),
        (VDJ_USAGE_CLEAN, VDJ_USAGE_MEMO, "vdj_usage_200", "VDJ 200 Câu Cách Dùng Đúng Của Từ N3", "vocab", 5, None, None),
    ]
    for clean_p, memo_p, ekey, title, skill, mondai, extra_p, hl_p in configs:
        if not clean_p.exists():
            continue
        sources.append({"path_or_url": str(clean_p), "sha256": sha256_file(clean_p), "source_type": "local_pdf_vdj"})
        if memo_p and memo_p.exists() and memo_p != clean_p:
            sources.append({"path_or_url": str(memo_p), "sha256": sha256_file(memo_p), "source_type": "local_pdf_vdj_memo"})
        if extra_p and extra_p.exists():
            sources.append({"path_or_url": str(extra_p), "sha256": sha256_file(extra_p), "source_type": "local_pdf_vdj_extra"})
        ex, qs = _parse_vdj_standard_drill(clean_p, memo_p, ekey, title, skill, mondai, extra_p, hl_p)
        exams.append(ex)
        questions.extend(qs)

    return {"sources": sources, "exams": exams, "passages": [], "questions": questions}


# ---------------------------------------------------------------------------
# Task 6: Vietnamese N3 Grammar Points Extractor
# ---------------------------------------------------------------------------

def _norm_grammar_pattern(pat: str) -> str:
    p = normalize_digits_punct(pat.strip())
    p = re.sub(r"^[\d\.\s❶❷❸❹❺❻❼❽❾❿]+", "", p)
    p = p.lstrip("~～〜").strip()
    return clean_spaces(p)


def parse_grammar_local() -> dict[str, Any]:
    """Extract Vietnamese N3 grammar points from Ngữ pháp n3.pdf, Shin N3, and Riki N3CB_NP."""
    sources: list[dict[str, Any]] = []
    by_pattern: dict[str, dict[str, Any]] = {}

    def upsert_grammar(
        pattern_ja: str,
        meaning_vi: str,
        formation_rule: str,
        explanation_vi: str,
        examples: list[dict[str, str]],
        source_path: str,
    ) -> None:
        pat = clean_spaces(pattern_ja)
        if not pat or not _JP_CHAR_RE.search(pat):
            return
        key = _norm_grammar_pattern(pat)
        if not key:
            return
        if key not in by_pattern:
            by_pattern[key] = {
                "pattern_ja": pat,
                "reading_kana": "",
                "meaning_vi": clean_spaces(meaning_vi),
                "formation_rule": clean_spaces(formation_rule),
                "explanation_vi": clean_spaces(explanation_vi),
                "examples": examples,
                "jlpt_level": "N3",
                "source_path": source_path,
            }
        else:
            cur = by_pattern[key]
            if len(meaning_vi) > len(cur["meaning_vi"]):
                cur["meaning_vi"] = clean_spaces(meaning_vi)
            if len(formation_rule) > len(cur["formation_rule"]):
                cur["formation_rule"] = clean_spaces(formation_rule)
            if explanation_vi and explanation_vi not in cur["explanation_vi"]:
                cur["explanation_vi"] = clean_spaces((cur["explanation_vi"] + "\n" + explanation_vi).strip())
            existing_ja = {e["ja"] for e in cur["examples"]}
            for ex in examples:
                if ex["ja"] not in existing_ja:
                    cur["examples"].append(ex)
                    existing_ja.add(ex["ja"])

    # 1. Ngữ pháp n3.pdf (4-col table: STT, Cấu trúc, Nghĩa, Ví dụ)
    if GRAMMAR_MON_PDF.exists():
        sources.append({"path_or_url": str(GRAMMAR_MON_PDF), "sha256": sha256_file(GRAMMAR_MON_PDF), "source_type": "local_pdf_grammar"})
        doc = pymupdf.open(GRAMMAR_MON_PDF)
        for page in doc:
            for tbl in page.find_tables().tables:
                for row in tbl.extract():
                    if not row or len(row) < 4:
                        continue
                    stt = (row[0] or "").strip()
                    if "STT" in stt or "S\nT\nT" in stt:
                        continue
                    col_struct = (row[1] or "").strip()
                    col_mean = (row[2] or "").strip()
                    col_ex = (row[3] or "").strip()
                    if not col_struct:
                        continue
                    slines = [x.strip() for x in col_struct.splitlines() if x.strip()]
                    pat_lines = []
                    form_lines = []
                    for sl in slines:
                        if re.match(r"^(?:V|N|A|Na|Thể|Danh|Tính|Động)", sl) and not _JP_CHAR_RE.match(sl[0]):
                            form_lines.append(sl)
                        elif not pat_lines:
                            pat_lines.append(sl)
                        else:
                            # Keep alternative forms like どおり（に/だ）
                            if _JP_CHAR_RE.search(sl) and not re.search(r"[A-Za-z]", sl):
                                pat_lines.append(sl)
                            else:
                                form_lines.append(sl)
                    ex_lines = [x.strip() for x in col_ex.splitlines() if x.strip()]
                    examples: list[dict[str, str]] = []
                    i = 0
                    while i < len(ex_lines):
                        ja = ex_lines[i]
                        if _JP_CHAR_RE.search(ja):
                            vi = ex_lines[i + 1] if (i + 1 < len(ex_lines) and not _JP_CHAR_RE.search(ex_lines[i + 1])) else ""
                            examples.append({"ja": ja, "vi": vi})
                            i += 2 if vi else 1
                        else:
                            i += 1
                    upsert_grammar(
                        " / ".join(pat_lines),
                        col_mean.replace("\n", "; "),
                        " | ".join(form_lines),
                        "",
                        examples,
                        str(GRAMMAR_MON_PDF),
                    )

    # 2. tổng hợp ngữ pháp Shin N3 (bản 1).pdf
    if GRAMMAR_SHIN_PDF.exists():
        sources.append({"path_or_url": str(GRAMMAR_SHIN_PDF), "sha256": sha256_file(GRAMMAR_SHIN_PDF), "source_type": "local_pdf_grammar"})
        doc = pymupdf.open(GRAMMAR_SHIN_PDF)
        for page in doc:
            for tbl in page.find_tables().tables:
                for row in tbl.extract():
                    cells = [c.strip() for c in row if c and c.strip()]
                    if len(cells) < 3:
                        continue
                    if cells[0].startswith("Bài số") or cells[0].startswith("Cách chia") or cells[0].startswith("MINATO"):
                        continue
                    # Expected columns: formation, pattern, meaning, usage/explanation, example
                    formation = cells[0]
                    pattern = cells[1]
                    meaning = cells[2] if len(cells) >= 3 else ""
                    expl = cells[3] if len(cells) >= 4 else ""
                    ex_txt = cells[4] if len(cells) >= 5 else ""
                    examples = [{"ja": "", "vi": clean_spaces(ex_txt)}] if ex_txt else []
                    upsert_grammar(
                        pattern.replace("\n", " / "),
                        meaning.replace("\n", " "),
                        formation.replace("\n", " | "),
                        expl.replace("\n", " "),
                        examples,
                        str(GRAMMAR_SHIN_PDF),
                    )

    # 3. riki/N3CB_NP (1).pdf (parse structured lesson points + bottom summary `pattern：meaning`)
    if GRAMMAR_RIKI_PDF.exists():
        sources.append({"path_or_url": str(GRAMMAR_RIKI_PDF), "sha256": sha256_file(GRAMMAR_RIKI_PDF), "source_type": "local_pdf_grammar"})
        doc = pymupdf.open(GRAMMAR_RIKI_PDF)
        for page in doc:
            txt = page.get_text("text")
            lines = [clean_spaces(x) for x in txt.splitlines() if clean_spaces(x)]
            if not lines:
                continue
            # Look for bottom summary lines: `～pattern：Vietnamese meaning`
            summary_line = None
            for ln in reversed(lines[-5:]):
                if re.match(r"^[〜～].+[:：]\s*\S+", ln):
                    summary_line = ln
                    break
            if not summary_line:
                continue
            pat_part, mean_part = re.split(r"[:：]", summary_line, maxsplit=1)
            # Extract bullet points (• ...) and numbered examples (①..④ ...)
            expl_parts = [ln for ln in lines if ln.startswith(("•", "➢"))]
            ex_list = []
            for ln in lines:
                m_ex = re.match(r"^[①②③④]\s*(.+)$", ln)
                if m_ex and _JP_CHAR_RE.search(m_ex.group(1)):
                    ex_list.append({"ja": m_ex.group(1).strip(), "vi": ""})
            upsert_grammar(
                pat_part.strip(),
                mean_part.strip(),
                "",
                " ".join(expl_parts[:5]),
                ex_list[:4],
                str(GRAMMAR_RIKI_PDF),
            )

    return {"sources": sources, "grammar_points": list(by_pattern.values())}


# ---------------------------------------------------------------------------
# Main Orchestrator
# ---------------------------------------------------------------------------

def main() -> None:
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    ocr_engine = RapidOCR()

    # 1. 26 DE
    res_26de = parse_26_de(PDF_26_DE)
    (STAGING_DIR / "exams_26de.json").write_text(
        json.dumps(res_26de, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 2. Other clean exams + OCR
    res_other = parse_clean_and_ocr_exams(ocr_engine)
    (STAGING_DIR / "exams_other_and_ocr.json").write_text(
        json.dumps(res_other, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 3. VDJ Drills
    res_vdj = parse_all_vdj_drills()
    (STAGING_DIR / "vdj_drills.json").write_text(
        json.dumps(res_vdj, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 4. Grammar
    res_grammar = parse_grammar_local()
    (STAGING_DIR / "grammar_local.json").write_text(
        json.dumps(res_grammar, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Build manifest summary
    all_questions = res_26de["questions"] + res_other["questions"] + res_vdj["questions"]
    by_skill_status: dict[str, dict[str, int]] = {}
    by_source_group: dict[str, dict[str, int]] = {}

    for grp_name, qs in [
        ("exams_26de", res_26de["questions"]),
        ("exams_other_and_ocr", res_other["questions"]),
        ("vdj_drills", res_vdj["questions"]),
    ]:
        g_stats = {"total": len(qs), "active": 0, "quarantine": 0}
        for q in qs:
            g_stats[q["status"]] += 1
            sk = f"{q['section_code']}:M{q['mondai_number']}({q['skill_domain']})"
            s_entry = by_skill_status.setdefault(sk, {"active": 0, "quarantine": 0})
            s_entry[q["status"]] += 1
        by_source_group[grp_name] = g_stats

    manifest = {
        "staging_dir": str(STAGING_DIR),
        "sources_count": 1 + len(res_other["sources"]) + len(res_vdj["sources"]) + len(res_grammar["sources"]),
        "exams_count": len(res_26de["exams"]) + len(res_other["exams"]) + len(res_vdj["exams"]),
        "passages_count": len(res_26de["passages"]) + len(res_other["passages"]),
        "grammar_points_count": len(res_grammar["grammar_points"]),
        "total_questions": len(all_questions),
        "active_questions": sum(1 for q in all_questions if q["status"] == "active"),
        "quarantine_questions": sum(1 for q in all_questions if q["status"] == "quarantine"),
        "skipped_duplicates_26de": res_26de["skipped_duplicates"],
        "by_source_group": by_source_group,
        "by_skill_mondai": dict(sorted(by_skill_status.items())),
    }
    (STAGING_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
