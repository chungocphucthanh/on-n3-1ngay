"""Idempotent DB repair, packaging, and local Mazii enrichment script.

Run:
    $env:PYTHONUTF8="1"; d:\\project\\n3-mazii-local\\.venv\\Scripts\\python.exe backend\\ingestion\\repair_and_package_db.py
"""

from __future__ import annotations

import html
import json
import re
import sqlite3
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Optional

import fugashi
import pykakasi

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "n3_exam_hub.db"
BACKUP_PATH = DATA_DIR / "n3_exam_hub.backup.db"

WHITELIST_TAGS = {"u", "ruby", "rt", "b", "br"}
STACK_TAGS = {"u", "ruby", "rt", "b"}
PUNCT_CHARS = r"、。，．・「」『』（）()\s….,"

_RE_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_RE_BR = re.compile(r"<br\b[^>]*/?>", re.IGNORECASE)
_RE_NON_WHITELIST = re.compile(
    r"</?(?!(?:u|ruby|rt|b|br)\b)[a-zA-Z][a-zA-Z0-9]*\b[^>]*>", re.IGNORECASE
)
_RE_OPEN_ATTRS = re.compile(r"<(u|ruby|rt|b)\b[^>]*>", re.IGNORECASE)
_RE_CLOSE_ATTRS = re.compile(r"</(u|ruby|rt|b)\s*>", re.IGNORECASE)
_RE_TOKEN = re.compile(r"(</?(?:u|ruby|rt|b)>|<br/>)", re.IGNORECASE)

_RE_LEAD_PUNCT = re.compile(rf"<u>([{PUNCT_CHARS}]+)")
_RE_TRAIL_PUNCT = re.compile(rf"([{PUNCT_CHARS}]+)</u>")
_RE_EMPTY_U = re.compile(r"<u>\s*</u>")

_RE_SPILLOVER_20 = re.compile(
    r"\n\s*(?:\*{2,}\s*(?:IV|V|VI|VII)\b|問題\s*(?:IV|V|VI|VII)\b)[\s\S]*$"
)
_RE_SPILLOVER_20_V = re.compile(r"\n\s*問題\s*V\b[\s\S]*$")
_RE_SPILLOVER_9 = re.compile(r"\n\s*(?:<u>)?21(?:</u>)?[\s\S]*$")
_RE_SPILLOVER_FOOTER = re.compile(
    r"\n\s*(?:N\s*\n[\s\S]*|\(\s*配\s*点[\s\S]*|読解[\s\S]*|問(?:<u>)?題[\s\S]*|\(\d+\)\s*[\s\S]*|\d+-\d+\s*$|\d+\s*$)"
)
_RE_EXPL_SCORE_TAG = re.compile(r"\n?\s*\(\s*配\s*点[^)]*\)")
_RE_EXPL_SPILL_254 = re.compile(r"\n\s*N\s*\n-\.?")
_RE_EXPL_SPILL_1812 = re.compile(
    r"\n\s*\(\d+\)\s[\s\S]*?(?=\s*\(đối chiếu nội dung bài đọc\)|$)"
)

_RE_U_STRIP_OPEN_BLANK = re.compile(r"<u>([＿_\s★☆]+)")
_RE_U_STRIP_CLOSE_BLANK = re.compile(r"([＿_\s★☆]+)</u>")
_RE_STAR_CLUSTER = re.compile(r"(?:[＿_]+\s*)*[★☆](?:\s*[＿_]+)*")
_RE_BLANK_ONLY_CLUSTER = re.compile(r"(?:[＿_]+(?:\s+[＿_]+){2,}|[＿_]{3,})")

_RE_STRIP_TAGS = re.compile(r"<[^>]+>")
_RE_RUBY_RT = re.compile(r"<rt>.*?</rt>", re.DOTALL)
_RE_KANJI = re.compile(r"[\u4e00-\u9faf々]")
_RE_HAS_JP = re.compile(r"[\u3040-\u30ff\u4e00-\u9faf]")
_RE_ONLY_KANA = re.compile(r"^[\u3040-\u309f\u30a0-\u30ffー]+$")
_RE_HAS_LATIN_OR_VI = re.compile(r"[a-zA-ZÀ-ỹ]{2,}")

_PRIMARY_CONTENT_POS1 = {"名詞", "動詞", "形容詞", "形状詞"}
_SECONDARY_CONTENT_POS1 = {"副詞"}
_LIGHT_VERBS_MULTI = {
    "する", "為る", "なる", "成る", "ある", "有る", "いる", "居る",
    "できる", "出来る", "くる", "来る", "いく", "行く",
    "みる", "見る", "おく", "置く", "しまう", "仕舞う",
}
_RE_INTERNAL_HV_LABEL = re.compile(
    r"\s*\[Hán Việt:\s*(?:Hiragana(?:\s*ThuanNhat)?|Katakana)\s*\]",
    re.IGNORECASE,
)

_RE_PRIOR_MAZII_BLOCK = re.compile(r"\n?\[Mazii Phân Tích\][\s\S]*$")


# ---------------------------------------------------------------------------
# Step 1: Backup & Schema Migration
# ---------------------------------------------------------------------------
def ensure_backup() -> None:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")
    if BACKUP_PATH.exists():
        print(
            f"[Step 1] Backup already exists (preserving): {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)"
        )
        return

    src_conn = sqlite3.connect(str(DB_PATH))
    dst_conn = sqlite3.connect(str(BACKUP_PATH))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()
    print(
        f"[Step 1] Created SQLite backup: {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)"
    )


def open_db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


def upgrade_schema(conn: sqlite3.Connection) -> None:
    exam_cols = {
        r["name"] for r in conn.execute("PRAGMA table_info(exams)").fetchall()
    }
    if "mock_category" not in exam_cols:
        conn.execute(
            "ALTER TABLE exams ADD COLUMN mock_category TEXT NOT NULL DEFAULT ''"
        )
        print("[Step 1] Added exams.mock_category")

    q_cols = {
        r["name"] for r in conn.execute("PRAGMA table_info(questions)").fetchall()
    }
    if "option_breakdown_json" not in q_cols:
        conn.execute(
            "ALTER TABLE questions ADD COLUMN option_breakdown_json TEXT NOT NULL DEFAULT '[]'"
        )
        print("[Step 1] Added questions.option_breakdown_json")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS exam_section_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            section_id INTEGER NOT NULL REFERENCES sections(id) ON DELETE CASCADE,
            question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
            display_question_number INTEGER NOT NULL DEFAULT 1,
            order_index INTEGER NOT NULL DEFAULT 1,
            UNIQUE(section_id, question_id)
        )
        """
    )
    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_esq_section_order
            ON exam_section_questions(section_id, order_index, display_question_number)
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Step 2: Reclassify Exam 18, Clean Exam 20 & Exam 9 Spillover
# ---------------------------------------------------------------------------
def fix_misclassified_and_spillover(conn: sqlite3.Connection) -> None:
    # 1. Exam 18: create/fetch moji_goi section and move 1413..1447
    conn.execute(
        """
        INSERT OR IGNORE INTO sections (exam_id, section_code, title, time_limit_sec, order_index)
        VALUES (18, 'moji_goi', 'Phần 1: Từ vựng · Kanji (文字・語彙)', 1800, 1)
        """
    )
    conn.execute(
        "UPDATE sections SET order_index = 2 WHERE exam_id = 18 AND section_code = 'bunpou_dokkai'"
    )
    sec18_moji = conn.execute(
        "SELECT id FROM sections WHERE exam_id = 18 AND section_code = 'moji_goi'"
    ).fetchone()
    if sec18_moji is None:
        raise RuntimeError("Failed to create Exam 18 moji_goi section")
    sec18_moji_id = int(sec18_moji["id"])

    reclass_ranges = [
        (1413, 1420, "kanji", 1),
        (1421, 1426, "kanji", 2),
        (1427, 1437, "vocab", 3),
        (1438, 1442, "vocab", 4),
        (1443, 1447, "vocab", 5),
    ]
    for lo, hi, domain, mondai in reclass_ranges:
        conn.execute(
            """
            UPDATE questions
            SET section_id = ?, skill_domain = ?, mondai_number = ?
            WHERE id BETWEEN ? AND ?
            """,
            (sec18_moji_id, domain, mondai, lo, hi),
        )

    # 2. Exam 20 (1690..1705): strip spillover and quarantine
    rows_20 = conn.execute(
        "SELECT id, stem_ja, stem_furigana_html, options_json FROM questions WHERE id BETWEEN 1690 AND 1705"
    ).fetchall()
    for r in rows_20:
        qid = int(r["id"])
        stem_ja = _RE_SPILLOVER_20.sub("", r["stem_ja"] or "").strip()
        stem_furi = _RE_SPILLOVER_20.sub("", r["stem_furigana_html"] or "").strip()
        try:
            opts = json.loads(r["options_json"] or "[]")
        except Exception:
            opts = []
        cleaned_opts = [_RE_SPILLOVER_20.sub("", str(o)).strip() for o in opts]
        conn.execute(
            """
            UPDATE questions
            SET stem_ja = ?,
                stem_furigana_html = ?,
                options_json = ?,
                skill_domain = 'reading',
                status = 'quarantine'
            WHERE id = ?
            """,
            (stem_ja, stem_furi, json.dumps(cleaned_opts, ensure_ascii=False), qid),
        )

    # 3. Exam 9 (id=821): strip Q21-22 spillover and quarantine
    r821 = conn.execute(
        "SELECT id, options_json FROM questions WHERE id = 821"
    ).fetchone()
    if r821 is not None:
        try:
            opts = json.loads(r821["options_json"] or "[]")
        except Exception:
            opts = []
        cleaned_opts = [_RE_SPILLOVER_9.sub("", str(o)).strip() for o in opts]
        conn.execute(
            """
            UPDATE questions
            SET options_json = ?,
                status = 'quarantine'
            WHERE id = 821
            """,
            (json.dumps(cleaned_opts, ensure_ascii=False),),
        )

    # 4. Exam 20 IDs 1658..1666: reclassify to vocab M4/M5 & strip spillover on 1661
    conn.execute(
        """
        UPDATE questions
        SET skill_domain = 'vocab', mondai_number = 4
        WHERE id BETWEEN 1658 AND 1661
        """
    )
    conn.execute(
        """
        UPDATE questions
        SET skill_domain = 'vocab', mondai_number = 5
        WHERE id BETWEEN 1662 AND 1666
        """
    )
    r1661 = conn.execute(
        "SELECT id, options_json FROM questions WHERE id = 1661"
    ).fetchone()
    if r1661 is not None:
        try:
            opts = json.loads(r1661["options_json"] or "[]")
        except Exception:
            opts = []
        cleaned_opts = [_RE_SPILLOVER_20_V.sub("", str(o)).strip() for o in opts]
        conn.execute(
            "UPDATE questions SET options_json = ? WHERE id = 1661",
            (json.dumps(cleaned_opts, ensure_ascii=False),),
        )

    # 5. Exam 11 (942..946) and any other grammar rows with ★/☆ outside M2 -> grammar M2
    conn.execute(
        """
        UPDATE questions
        SET skill_domain = 'grammar', mondai_number = 2
        WHERE (id BETWEEN 942 AND 946)
           OR (skill_domain = 'grammar' AND mondai_number != 2 AND (stem_ja LIKE '%★%' OR stem_ja LIKE '%☆%'))
        """
    )

    # 6. Exam 25 (1862..2061): Kanji M1 with pure kana inside <u> and Kanji options -> Kanji M2
    ex25_rows = conn.execute(
        """
        SELECT id, stem_ja, options_json
        FROM questions
        WHERE id BETWEEN 1862 AND 2061
          AND skill_domain = 'kanji'
          AND mondai_number = 1
          AND status = 'active'
        """
    ).fetchall()
    ex25_m2_ids: list[tuple[int]] = []
    for r in ex25_rows:
        m = re.search(r"<u>(.*?)</u>", r["stem_ja"] or "")
        if not m:
            continue
        inner = _RE_STRIP_TAGS.sub("", m.group(1)).strip()
        if inner and not _RE_KANJI.search(inner):
            try:
                opts = json.loads(r["options_json"] or "[]")
            except Exception:
                opts = []
            if any(_RE_KANJI.search(str(o)) for o in opts):
                ex25_m2_ids.append((int(r["id"]),))
    if ex25_m2_ids:
        conn.executemany(
            "UPDATE questions SET skill_domain = 'kanji', mondai_number = 2 WHERE id = ?",
            ex25_m2_ids,
        )

    # 7. Strip PDF footer/header spillover across all active questions & fix OCR artifacts
    active_opt_rows = conn.execute(
        "SELECT id, options_json, explanation_vi FROM questions WHERE status = 'active'"
    ).fetchall()
    for r in active_opt_rows:
        qid = int(r["id"])
        try:
            opts = json.loads(r["options_json"] or "[]")
        except Exception:
            opts = []
        changed = False
        cleaned_opts = []
        for o in opts:
            orig = str(o)
            s = _RE_SPILLOVER_FOOTER.sub("", orig).strip()
            if qid == 3093 and "\n" in s:
                s = re.sub(r"\s*\n\s*", " / ", s)
            elif "\n" in s:
                s = re.sub(r"\s*\n\s*", "", s)
            if s != orig:
                changed = True
            cleaned_opts.append(s)
        expl = r["explanation_vi"] or ""
        new_expl = _RE_EXPL_SCORE_TAG.sub("", expl)
        new_expl = _RE_EXPL_SPILL_254.sub("", new_expl)
        new_expl = _RE_EXPL_SPILL_1812.sub("", new_expl)
        if changed or new_expl != expl:
            conn.execute(
                "UPDATE questions SET options_json = ?, explanation_vi = ? WHERE id = ?",
                (json.dumps(cleaned_opts, ensure_ascii=False), new_expl, qid),
            )

    # Specific OCR tail fixes on 1195, 1685, 1686, 1687
    ocr_opt_fixes = {
        1195: (3, "投接"),
        1685: (3, "少なくありません"),
        1686: (3, "見せられる"),
        1687: (3, "それにもかかわらず"),
    }
    for qid, (opt_idx, replacement) in ocr_opt_fixes.items():
        row = conn.execute(
            "SELECT options_json FROM questions WHERE id = ?", (qid,)
        ).fetchone()
        if row is not None:
            opts = json.loads(row["options_json"] or "[]")
            if opt_idx < len(opts) and opts[opt_idx] != replacement:
                opts[opt_idx] = replacement
                conn.execute(
                    "UPDATE questions SET options_json = ? WHERE id = ?",
                    (json.dumps(opts, ensure_ascii=False), qid),
                )
    conn.execute(
        "UPDATE questions SET explanation_vi = replace(explanation_vi, '少なくありません\nません', '少なくありません') WHERE id = 1685"
    )

    # 8. Fix Kanji M1 underlines (971, 1047, 1261, 1927)
    r971 = conn.execute(
        "SELECT stem_ja, stem_furigana_html FROM questions WHERE id = 971"
    ).fetchone()
    if r971 is not None and "強<u>いか</u>ら" in (r971["stem_ja"] or ""):
        conn.execute(
            """
            UPDATE questions
            SET stem_ja = replace(stem_ja, '強<u>いか</u>ら', '<u>強い</u>から'),
                stem_furigana_html = replace(stem_furigana_html, '強<u>いか</u>ら', '<u>強い</u>から')
            WHERE id = 971
            """
        )
    for qid, target_word in [(1047, "残業"), (1261, "回って"), (1927, "首")]:
        row = conn.execute(
            "SELECT stem_ja, stem_furigana_html FROM questions WHERE id = ?", (qid,)
        ).fetchone()
        if row is not None and "<u>" not in (row["stem_ja"] or ""):
            sj = (row["stem_ja"] or "").replace(target_word, f"<u>{target_word}</u>", 1)
            sf = row["stem_furigana_html"] or ""
            if "<u>" not in sf and target_word in sf:
                sf = sf.replace(target_word, f"<u>{target_word}</u>", 1)
            conn.execute(
                "UPDATE questions SET stem_ja = ?, stem_furigana_html = ? WHERE id = ?",
                (sj, sf, qid),
            )

    # 9. Reclassify mislabeled Kanji M1 in Kanji M2 (564-567 + any M2 with Kanji stem & all-kana options)
    m2_kanji_rows = conn.execute(
        """
        SELECT id, stem_ja, options_json
        FROM questions
        WHERE status = 'active' AND skill_domain = 'kanji' AND mondai_number = 2
        """
    ).fetchall()
    m2_to_m1: list[tuple[int]] = []
    for r in m2_kanji_rows:
        qid = int(r["id"])
        opts = json.loads(r["options_json"] or "[]")
        if opts and all(_RE_ONLY_KANA.match(str(o).strip()) for o in opts):
            if qid != 568:
                m2_to_m1.append((qid,))
    if m2_to_m1:
        conn.executemany(
            "UPDATE questions SET mondai_number = 1 WHERE id = ?",
            m2_to_m1,
        )

    # 10. Trim merged stems 427, 498, 568 and quarantine broken 303, 429, 637, 1579, 1632
    conn.execute(
        """
        UPDATE questions
        SET stem_ja = '朝からおなかが<u>いたい</u>ので、午後は病院に行こうと思います。',
            stem_furigana_html = '朝からおなかが<u>いたい</u>ので、午後は病院に行こうと思います。'
        WHERE id = 427
        """
    )
    conn.execute(
        """
        UPDATE questions
        SET stem_ja = 'テスト中は、<u>しずかに</u>してください。',
            stem_furigana_html = 'テスト中は、<u>しずかに</u>してください。',
            correct_option = 3,
            explanation_vi = CASE
                WHEN explanation_vi LIKE '%駄かに%'
                THEN 'Đáp án đúng là (3) 静かに. Kiểm tra chính xác bộ thủ và nghĩa Hán tự phù hợp ngữ cảnh.'
                ELSE explanation_vi
            END
        WHERE id = 498
        """
    )
    conn.execute(
        """
        UPDATE questions
        SET mondai_number = 1,
            stem_ja = 'この記事では目立たないところで汗を流して<u>働いて</u>いる人々を取り上げている。',
            stem_furigana_html = 'この<ruby>記<rt>き</rt></ruby><ruby>事<rt>じ</rt></ruby>では目立たないところで汗を流して<u>働いて</u>いる人々を取り上げている。',
            correct_option = 1,
            explanation_vi = CASE
                WHEN explanation_vi LIKE '%かたむいて%'
                THEN 'Đáp án đúng là (1) はたらいて. Chú ý phân biệt trường âm, âm đục và biến âm Kanji.'
                ELSE explanation_vi
            END
        WHERE id = 568
        """
    )
    conn.execute(
        "UPDATE questions SET status = 'quarantine' WHERE id IN (303, 429, 637, 1579, 1632)"
    )

    conn.commit()
    print(
        f"[Step 2] Reclassified Exam 18 (1413-1447), Exam 20 (1658-1666), Exam 11 (942-946), "
        f"Exam 25 ({len(ex25_m2_ids)}q->M2), Kanji M2->M1 ({len(m2_to_m1)}q); "
        f"cleaned option spillover & quarantined 1690-1705, 821, 303, 429, 637, 1579, 1632"
    )


# ---------------------------------------------------------------------------
# Step 3: clean_rich_html & DB Tag/Punctuation Repair
# ---------------------------------------------------------------------------
def _balance_whitelisted_tags(text: str) -> str:
    parts = _RE_TOKEN.split(text)
    out: list[str] = []
    stack: list[str] = []

    for part in parts:
        if not part:
            continue
        low = part.lower()
        if low == "<br/>":
            out.append("<br/>")
        elif low.startswith("</") and low.endswith(">"):
            tag = low[2:-1]
            if tag in STACK_TAGS and tag in stack:
                while stack:
                    top = stack.pop()
                    out.append(f"</{top}>")
                    if top == tag:
                        break
            # Drop orphan closing tags not in stack
        elif low.startswith("<") and low.endswith(">"):
            tag = low[1:-1]
            if tag in STACK_TAGS:
                stack.append(tag)
                out.append(f"<{tag}>")
        else:
            out.append(part)

    while stack:
        top = stack.pop()
        out.append(f"</{top}>")

    return "".join(out)


def clean_rich_html(text: str, *, allow_br: bool = True) -> str:
    if not text:
        return ""

    s = _RE_CTRL.sub("", text)
    # Two-pass HTML entity unescape
    s = html.unescape(html.unescape(s))
    s = s.replace("\xa0", " ")

    # Normalize <br> first, then strip non-whitelisted tags & normalize whitelisted tags
    s = _RE_BR.sub("<br/>" if allow_br else "\n", s)
    s = _RE_NON_WHITELIST.sub("", s)
    s = _RE_OPEN_ATTRS.sub(lambda m: f"<{m.group(1).lower()}>", s)
    s = _RE_CLOSE_ATTRS.sub(lambda m: f"</{m.group(1).lower()}>", s)

    # Stack-balance tags
    s = _balance_whitelisted_tags(s)

    # Move trapped punctuation & whitespace outside <u>...</u> until fixed point
    for _ in range(10):
        prev = s
        s = s.replace("</u><u>", "")
        s = _RE_EMPTY_U.sub("", s)
        s = _RE_LEAD_PUNCT.sub(r"\1<u>", s)
        s = _RE_TRAIL_PUNCT.sub(r"</u>\1", s)
        s = _RE_EMPTY_U.sub("", s)
        if s == prev:
            break

    return s


def repair_all_rich_html(conn: sqlite3.Connection) -> None:
    q_rows = conn.execute(
        "SELECT id, stem_ja, stem_furigana_html, options_json, explanation_vi FROM questions"
    ).fetchall()
    q_updates: list[tuple[str, str, str, str, int]] = []
    for r in q_rows:
        stem_ja = clean_rich_html(r["stem_ja"] or "", allow_br=False)
        stem_furi = clean_rich_html(r["stem_furigana_html"] or "", allow_br=True)
        expl = clean_rich_html(r["explanation_vi"] or "", allow_br=True)
        try:
            opts = json.loads(r["options_json"] or "[]")
            if not isinstance(opts, list):
                opts = []
        except Exception:
            opts = []
        cleaned_opts = [clean_rich_html(str(o), allow_br=False) for o in opts]
        opts_json = json.dumps(cleaned_opts, ensure_ascii=False)
        if (
            stem_ja != (r["stem_ja"] or "")
            or stem_furi != (r["stem_furigana_html"] or "")
            or expl != (r["explanation_vi"] or "")
            or opts_json != (r["options_json"] or "")
        ):
            q_updates.append((stem_ja, stem_furi, opts_json, expl, int(r["id"])))

    if q_updates:
        conn.executemany(
            """
            UPDATE questions
            SET stem_ja = ?, stem_furigana_html = ?, options_json = ?, explanation_vi = ?
            WHERE id = ?
            """,
            q_updates,
        )

    p_rows = conn.execute(
        "SELECT id, content_ja, content_furigana_html, transcript_ja FROM passages"
    ).fetchall()
    p_updates: list[tuple[str, str, str, int]] = []
    for r in p_rows:
        c_ja = clean_rich_html(r["content_ja"] or "", allow_br=False)
        c_furi = clean_rich_html(r["content_furigana_html"] or "", allow_br=True)
        tr_ja = clean_rich_html(r["transcript_ja"] or "", allow_br=False)
        if (
            c_ja != (r["content_ja"] or "")
            or c_furi != (r["content_furigana_html"] or "")
            or tr_ja != (r["transcript_ja"] or "")
        ):
            p_updates.append((c_ja, c_furi, tr_ja, int(r["id"])))

    if p_updates:
        conn.executemany(
            """
            UPDATE passages
            SET content_ja = ?, content_furigana_html = ?, transcript_ja = ?
            WHERE id = ?
            """,
            p_updates,
        )

    conn.commit()
    print(
        f"[Step 3] clean_rich_html updated {len(q_updates)} questions and {len(p_updates)} passages"
    )


_RE_STEM_SCENE = re.compile(r"^[（(][^）)]{1,20}[）)]$")
_RE_STEM_SPEAKER = re.compile(r"^[^。、？！?!「」()（）]{1,16}\s*[:：]?\s*「")
_RE_STEM_SPEAKER_COLON = re.compile(
    r"^[A-ZＡ-Ｚ男女社員客店員教授学生友達母父兄弟姉夫妻子森山下南中川青木林][^。、]{0,8}\s*[:：]"
)
_RE_PURE_HIRAGANA = re.compile(r"^[\u3040-\u309fー]+$")


def _unwrap_stem_lines(text: str) -> str:
    """Join mid-sentence/mid-word PDF wraps in question stems while preserving scene/dialogue breaks."""
    if not text or "\n" not in text:
        return text
    plain_all = _plain_text(text)
    if plain_all.startswith("次の言葉の意味として"):
        return text
    raw_lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    if len(raw_lines) < 2:
        return text
    out: list[str] = [raw_lines[0]]
    for ln in raw_lines[1:]:
        prev = out[-1]
        prev_plain = _plain_text(prev)
        ln_plain = _plain_text(ln)
        if (
            _RE_STEM_SCENE.match(prev_plain)
            or _RE_STEM_SPEAKER.match(ln_plain)
            or _RE_STEM_SPEAKER_COLON.match(ln_plain)
            or re.match(r"^[1-4]", ln_plain)
            or re.match(r"^[1-4]", prev_plain)
            or ln_plain.startswith("「")
            or (_RE_PURE_HIRAGANA.match(prev_plain) and _RE_PURE_HIRAGANA.match(ln_plain))
            or (
                prev_plain.endswith(("。", "」", "？", "?", "！", "!"))
                and _RE_PURE_HIRAGANA.match(ln_plain)
            )
            or prev_plain.endswith(("。", "」", "？", "?", "！", "!", "）", ")"))
        ):
            out.append(ln)
        else:
            if prev_plain.endswith("(") and ln_plain.startswith(")"):
                sep = " "
            elif prev_plain.endswith("（") and ln_plain.startswith("）"):
                sep = " "
            elif (
                prev_plain
                and ln_plain
                and prev_plain[-1].isascii()
                and prev_plain[-1].isalnum()
                and ln_plain[0].isascii()
                and ln_plain[0].isalnum()
            ):
                sep = " "
            else:
                sep = ""
            out[-1] = prev + sep + ln
    res = "\n".join(out).replace("</u><u>", "")
    return res


def repair_wrapped_stem_newlines(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        """
        SELECT id, stem_ja, stem_furigana_html
        FROM questions
        WHERE status = 'active'
          AND (stem_ja LIKE '%' || char(10) || '%' OR stem_furigana_html LIKE '%<br%' OR stem_furigana_html LIKE '%' || char(10) || '%')
        """
    ).fetchall()
    updates: list[tuple[str, str, int]] = []
    for r in rows:
        orig_ja = r["stem_ja"] or ""
        new_ja = _unwrap_stem_lines(orig_ja)
        orig_furi = r["stem_furigana_html"] or ""
        new_furi = orig_furi
        if orig_furi.strip():
            used_br = "<br" in orig_furi.lower()
            as_nl = _RE_BR.sub("\n", orig_furi)
            unwrapped = _unwrap_stem_lines(as_nl)
            new_furi = unwrapped.replace("\n", "<br/>") if used_br else unwrapped
        if new_ja != orig_ja or new_furi != orig_furi:
            updates.append((new_ja, new_furi, int(r["id"])))
    if updates:
        conn.executemany(
            "UPDATE questions SET stem_ja = ?, stem_furigana_html = ? WHERE id = ?",
            updates,
        )
        conn.commit()
    print(f"[Step 3b] Unwrapped mid-sentence PDF line wraps on {len(updates)} question stems")


# ---------------------------------------------------------------------------
# Step 4: Grammar Mondai 2 (★) Frame Normalization
# ---------------------------------------------------------------------------
def _canonical_star_frame(star_idx: int) -> str:
    slots = ["＿＿", "＿＿", "＿＿", "＿＿"]
    slots[star_idx - 1] = "★"
    return "  ".join(slots)


def _normalize_m2_stem(text: str, frame: str) -> str:
    if not text:
        return text
    s = text
    # Strip <u>...</u> wrapping blanks/stars
    for _ in range(6):
        prev = s
        s = _RE_EMPTY_U.sub("", s)
        s = _RE_U_STRIP_OPEN_BLANK.sub(r"\1<u>", s)
        s = _RE_U_STRIP_CLOSE_BLANK.sub(r"</u>\1", s)
        s = _RE_EMPTY_U.sub("", s)
        if s == prev:
            break

    sentinel = "\uFFF0"
    if "★" in s or "☆" in s:
        s = _RE_STAR_CLUSTER.sub(f" {sentinel} ", s, count=1)
    else:
        s = _RE_BLANK_ONLY_CLUSTER.sub(f" {sentinel} ", s, count=1)

    # Clean spaces immediately around sentinel, preserving double spaces inside frame
    s = re.sub(rf"[ \t]*{sentinel}[ \t]*", f" {frame} ", s)
    # Trim space at line start or right after opening brackets
    s = re.sub(rf"(^|\n|[「『（(])[ \t]+(?={re.escape(frame)})", r"\1", s)
    # Trim space right before Japanese terminators/punctuation or newline
    s = re.sub(rf"(?<={re.escape(frame)})[ \t]+(?=[。、？！\n」』）)])", "", s)
    return s


def normalize_grammar_m2(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        """
        SELECT id, star_target_index, stem_ja, stem_furigana_html
        FROM questions
        WHERE skill_domain = 'grammar' AND mondai_number = 2
        """
    ).fetchall()

    updates: list[tuple[int, str, str, int]] = []
    for r in rows:
        qid = int(r["id"])
        raw_idx = r["star_target_index"]
        if raw_idx is None:
            if 1801 <= qid <= 1804:
                star_idx = 3
            elif qid == 1805:
                star_idx = 2
            else:
                star_idx = 3
        else:
            star_idx = max(1, min(4, int(raw_idx)))

        frame = _canonical_star_frame(star_idx)
        stem_ja = _normalize_m2_stem(r["stem_ja"] or "", frame)
        stem_furi = _normalize_m2_stem(r["stem_furigana_html"] or "", frame)

        if (
            raw_idx != star_idx
            or stem_ja != (r["stem_ja"] or "")
            or stem_furi != (r["stem_furigana_html"] or "")
        ):
            updates.append((star_idx, stem_ja, stem_furi, qid))

    if updates:
        conn.executemany(
            """
            UPDATE questions
            SET star_target_index = ?, stem_ja = ?, stem_furigana_html = ?
            WHERE id = ?
            """,
            updates,
        )
        conn.commit()
    print(f"[Step 4] Normalized {len(updates)} Grammar M2 questions")


# ---------------------------------------------------------------------------
# Step 5: Passage Paragraph Break (\n\n) Restoration
# ---------------------------------------------------------------------------
_RE_STRUCT_START = re.compile(
    r"^(?:宛名[:：]|あて先\s*[:：]|差出人[:：]|日時[:：]|送信日時\s*[:：]|件\s*名\s*[:：]|---|===|\*\*|■|●|◆|※|\*\s|【|\d+\s+(?!月|日|年|時|分|人|回|個|本|枚|円))"
)
_RE_SENTENCE_END = re.compile(r"(?:[。？！?!」』）)]|\(注\d+\)|（注\d+）)$")
_RE_CLOZE_END = re.compile(r"[（(]\s*\d{1,2}\s*[）)]$")
_RE_PARA_START = re.compile(
    r"^(?:「|\(中略\)|（中略）|しかし|ところで|また|それでは|ところが|でも|一方|さらに|したがって)"
)
_RE_MARKER_SPLIT = re.compile(r"(?<!\n)\s+(?=[◆■●※])")
_RE_LONG_BULLET_SPLIT = re.compile(r"(?<!\n)\s+(?=\*\s)")


def _plain_len(line: str) -> int:
    s = _RE_RUBY_RT.sub("", line)
    s = _RE_STRIP_TAGS.sub("", s)
    return len(s.strip())


def _plain_text(line: str) -> str:
    s = _RE_RUBY_RT.sub("", line)
    s = _RE_STRIP_TAGS.sub("", s)
    return s.strip()


def _is_structured_line(line: str) -> bool:
    plain = _plain_text(line)
    if not plain:
        return True
    if _RE_STRUCT_START.match(plain):
        return True
    if len(plain) <= 24 and not _RE_SENTENCE_END.search(plain):
        return True
    return False


def _restore_paragraphs_on_lines(text: str) -> str:
    s = text.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"\n{3,}", "\n\n", s)

    # Single-block long passages without newlines
    if "\n" not in s and _plain_len(s) > 180:
        s = _RE_MARKER_SPLIT.sub("\n\n", s)
        s = _RE_LONG_BULLET_SPLIT.sub("\n", s)
        # Split long prose blocks at 。 roughly every 140-240 chars
        blocks = s.split("\n\n")
        new_blocks: list[str] = []
        for blk in blocks:
            if _plain_len(blk) <= 240:
                new_blocks.append(blk.strip())
                continue
            # Split at 。 keeping 。 attached
            sents = re.split(r"(?<=。)", blk)
            cur = ""
            for sent in sents:
                if not sent:
                    continue
                if cur and _plain_len(cur) >= 140:
                    new_blocks.append(cur.strip())
                    cur = sent.lstrip()
                else:
                    cur += sent
            if cur.strip():
                new_blocks.append(cur.strip())
        s = "\n\n".join(b for b in new_blocks if b)

    # Process line-by-line joining/promotion
    raw_lines = s.split("\n")
    out_lines: list[str] = []
    cur_para = ""

    for idx, raw_line in enumerate(raw_lines):
        line = raw_line.strip()
        if not line:
            if cur_para:
                out_lines.append(cur_para)
                cur_para = ""
            if out_lines and out_lines[-1] != "":
                out_lines.append("")
            continue

        if not cur_para:
            cur_para = line
            if _is_structured_line(line):
                out_lines.append(cur_para)
                cur_para = ""
            continue

        prev_plain = _plain_text(cur_para)
        cur_plain = _plain_text(line)
        if _is_structured_line(line):
            out_lines.append(cur_para)
            out_lines.append("")
            out_lines.append(line)
            cur_para = ""
            continue

        if _RE_SENTENCE_END.search(prev_plain) and not _RE_CLOZE_END.search(prev_plain):
            if len(prev_plain) >= 90 or _RE_PARA_START.match(cur_plain):
                out_lines.append(cur_para)
                out_lines.append("")
                cur_para = line
            else:
                cur_para = cur_para + line
        else:
            # Mid-sentence PDF line wrap -> join seamlessly
            cur_para = cur_para + line

    if cur_para:
        out_lines.append(cur_para)

    # Split any resulting long paragraph (>260 chars) into \n\n paragraphs at 。
    final_blocks: list[str] = []
    for blk in "\n".join(out_lines).split("\n\n"):
        blk = blk.strip()
        if not blk:
            continue
        if "\n" not in blk and _plain_len(blk) > 260 and not _is_structured_line(blk):
            sents = re.split(r"(?<=。)", blk)
            cur = ""
            for sent in sents:
                if not sent:
                    continue
                if cur and _plain_len(cur) >= 140:
                    final_blocks.append(cur.strip())
                    cur = sent.lstrip()
                else:
                    cur += sent
            if cur.strip():
                final_blocks.append(cur.strip())
        else:
            final_blocks.append(blk)

    res = "\n\n".join(final_blocks)
    res = re.sub(r"\n{3,}", "\n\n", res).replace("</u><u>", "").strip()
    return res


def restore_passage_paragraphs(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT id, content_ja, content_furigana_html FROM passages WHERE trim(content_ja) != ''"
    ).fetchall()
    updates: list[tuple[str, str, int]] = []
    for r in rows:
        pid = int(r["id"])
        orig_ja = r["content_ja"] or ""
        new_ja = _restore_paragraphs_on_lines(orig_ja)

        orig_furi = r["content_furigana_html"] or ""
        new_furi = orig_furi
        if orig_furi.strip():
            # Convert <br/> to \n, restore paragraphs, then convert \n back to <br/>
            furi_as_nl = _RE_BR.sub("\n", orig_furi)
            furi_restored = _restore_paragraphs_on_lines(furi_as_nl)
            new_furi = furi_restored.replace("\n", "<br/>")

        if new_ja != orig_ja or new_furi != orig_furi:
            updates.append((new_ja, new_furi, pid))

    if updates:
        conn.executemany(
            "UPDATE passages SET content_ja = ?, content_furigana_html = ? WHERE id = ?",
            updates,
        )
        conn.commit()
    print(f"[Step 5] Restored paragraph breaks on {len(updates)} passages")


# ---------------------------------------------------------------------------
# Step 6: Deterministic Exam Packaging (full_mock + 7 mock_category types)
# ---------------------------------------------------------------------------
def _round_robin_pool(rows: list[sqlite3.Row]) -> list[sqlite3.Row]:
    """Deduplicate by content_hash and interleave evenly by exam_id."""
    seen_hashes: set[str] = set()
    by_exam: dict[int, deque[sqlite3.Row]] = defaultdict(deque)
    for r in rows:
        ch = r["content_hash"] or f"id:{r['id']}"
        if ch in seen_hashes:
            continue
        seen_hashes.add(ch)
        by_exam[int(r["exam_id"])].append(r)

    exam_ids = sorted(by_exam.keys())
    result: list[sqlite3.Row] = []
    while True:
        progressed = False
        for eid in exam_ids:
            if by_exam[eid]:
                result.append(by_exam[eid].popleft())
                progressed = True
        if not progressed:
            break
    return result


def _create_exam_with_section(
    conn: sqlite3.Connection,
    *,
    title: str,
    exam_type: str,
    is_official_format: int,
    description: str,
    mock_category: str,
) -> int:
    cur = conn.execute(
        """
        INSERT INTO exams (title, exam_type, is_official_format, description, mock_category)
        VALUES (?, ?, ?, ?, ?)
        """,
        (title, exam_type, is_official_format, description, mock_category),
    )
    return int(cur.lastrowid)


def _create_section_and_link(
    conn: sqlite3.Connection,
    *,
    exam_id: int,
    section_code: str,
    title: str,
    time_limit_sec: int,
    order_index: int,
    question_ids: list[int],
) -> int:
    cur = conn.execute(
        """
        INSERT INTO sections (exam_id, section_code, title, time_limit_sec, order_index)
        VALUES (?, ?, ?, ?, ?)
        """,
        (exam_id, section_code, title, time_limit_sec, order_index),
    )
    sec_id = int(cur.lastrowid)
    links = [
        (sec_id, int(qid), idx + 1, idx + 1)
        for idx, qid in enumerate(question_ids)
    ]
    conn.executemany(
        """
        INSERT INTO exam_section_questions (section_id, question_id, display_question_number, order_index)
        VALUES (?, ?, ?, ?)
        """,
        links,
    )
    return sec_id


def package_exams(conn: sqlite3.Connection) -> None:
    # Mark existing canonical exams cleanly
    conn.execute(
        "UPDATE exams SET mock_category = 'legacy_section_pack' WHERE id BETWEEN 1 AND 24 AND exam_type = 'section_pack'"
    )
    conn.execute(
        "UPDATE exams SET mock_category = 'skill_drill' WHERE id BETWEEN 25 AND 33 AND exam_type = 'skill_drill'"
    )
    conn.execute(
        "UPDATE exams SET mock_category = 'full_mock' WHERE id BETWEEN 34 AND 37 AND exam_type = 'full_mock'"
    )

    # Idempotent cleanup of previously packaged exams (preserving raw official source exams)
    conn.execute(
        """
        DELETE FROM exams
        WHERE id > 37
          AND (
            mock_category IN (
                'kanji_mock', 'vocab_mock', 'moji_goi_mock',
                'grammar_mock', 'reading_mock', 'bunpou_dokkai_mock', 'listening_mock'
            )
            OR title LIKE 'JLPT N3 Full Mock #05%'
            OR title LIKE 'JLPT N3 Chính thức % (+ Nghe%'
          )
        """
    )
    conn.commit()

    # 1. Full Mock #05 (Exam 1 Moji/Goi + Bunpou/Dokkai + Exam 33 Choukai subset)
    ex1_moji = [
        int(r["id"])
        for r in conn.execute(
            """
            SELECT q.id FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE s.exam_id = 1 AND s.section_code = 'moji_goi' AND q.status = 'active'
            ORDER BY q.mondai_number ASC, q.question_number ASC, q.id ASC
            """
        ).fetchall()
    ]
    ex1_bd = [
        int(r["id"])
        for r in conn.execute(
            """
            SELECT q.id FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE s.exam_id = 1 AND s.section_code = 'bunpou_dokkai' AND q.status = 'active'
            ORDER BY q.mondai_number ASC, q.question_number ASC, q.id ASC
            """
        ).fetchall()
    ]
    ex33_targets = {1: 6, 2: 6, 3: 3, 4: 4, 5: 9}
    ex33_choukai: list[int] = []
    for m_num, take_n in ex33_targets.items():
        rows = conn.execute(
            """
            SELECT q.id FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE s.exam_id = 33
              AND q.status = 'active'
              AND q.audio_path IS NOT NULL
              AND q.passage_id IS NOT NULL
              AND q.mondai_number = ?
            ORDER BY q.question_number ASC, q.id ASC
            LIMIT ?
            """,
            (m_num, take_n),
        ).fetchall()
        ex33_choukai.extend(int(r["id"]) for r in rows)

    fm5_id = _create_exam_with_section(
        conn,
        title="JLPT N3 Full Mock #05 (Đề 01 + Riki Choukai)",
        exam_type="full_mock",
        is_official_format=1,
        description="Đề thi thử JLPT N3 đầy đủ 3 phần (140 phút) tổng hợp từ Đề 01 và Riki Choukai.",
        mock_category="full_mock",
    )
    _create_section_and_link(
        conn,
        exam_id=fm5_id,
        section_code="moji_goi",
        title="Phần 1: Từ vựng · Kanji (文字・語彙)",
        time_limit_sec=1800,
        order_index=1,
        question_ids=ex1_moji,
    )
    _create_section_and_link(
        conn,
        exam_id=fm5_id,
        section_code="bunpou_dokkai",
        title="Phần 2: Ngữ pháp · Đọc hiểu (文法・読解)",
        time_limit_sec=4200,
        order_index=2,
        question_ids=ex1_bd,
    )
    _create_section_and_link(
        conn,
        exam_id=fm5_id,
        section_code="choukai",
        title="Phần 3: Nghe hiểu (聴解)",
        time_limit_sec=2400,
        order_index=3,
        question_ids=ex33_choukai,
    )

    # 1b. Official Past JLPT N3 Full Mocks (from ĐỀ THI official written + official Choukai)
    def _find_exam_id_by_title(exact_title: str) -> Optional[int]:
        row = conn.execute("SELECT id FROM exams WHERE title = ? ORDER BY id DESC LIMIT 1", (exact_title,)).fetchone()
        return int(row["id"]) if row is not None else None

    def _active_qids(eid: int, sec_code: str) -> list[int]:
        return [
            int(r["id"])
            for r in conn.execute(
                """
                SELECT q.id FROM questions q
                JOIN sections s ON s.id = q.section_id
                WHERE s.exam_id = ? AND s.section_code = ? AND q.status = 'active'
                ORDER BY q.mondai_number ASC, q.question_number ASC, q.id ASC
                """,
                (eid, sec_code),
            ).fetchall()
        ]

    official_full_specs = [
        (
            "JLPT N3 Chính thức 07/2016 (+ Nghe 07/2018)",
            "Đề thi JLPT N3 chính thức kỳ 07/2016 (ĐỀ THI gốc: 35 câu 文字・語彙 + 39 câu 文法・読解) kết hợp Nghe hiểu chính thức 07/2018 (28 câu + hình minh họa thật).",
            "JLPT N3 Chính thức 07/2016 (Đề gốc)",
            None,
            "JLPT N3 Chính thức 07/2018 (聴解)",
        ),
        (
            "JLPT N3 Chính thức 12/2016 (+ Nghe 12/2021)",
            "Đề thi JLPT N3 chính thức kỳ 12/2016 (ĐỀ THI gốc: 35 câu 文字・語彙 + 39 câu 文法・読解) kết hợp Nghe hiểu chính thức 12/2021 (28 câu + 8 hình minh họa thật).",
            "JLPT N3 Chính thức 12/2016 (Đề gốc)",
            None,
            "JLPT N3 Chính thức 12/2021 (聴解)",
        ),
        (
            "JLPT N3 Chính thức 07/2017 (+ Nghe 07/2023)",
            "Đề thi JLPT N3 chính thức kỳ 07/2017 (ĐỀ THI gốc: 35 câu 文字・語彙 + 39 câu 文法・読解) kết hợp Nghe hiểu chính thức 07/2023 (28 câu + 6 hình minh họa thật).",
            "JLPT N3 Chính thức 07/2017 (Đề gốc)",
            None,
            "JLPT N3 Chính thức 07/2023 (聴解)",
        ),
        (
            "JLPT N3 Chính thức 07/2010 (+ Nghe 07/2023)",
            "Đề thi JLPT N3 chính thức kỳ 07/2010 (DOCX chuẩn đáp án đỏ: 文字・語彙 + 文法・読解) kết hợp Nghe hiểu chính thức 07/2023 (28 câu có audio + hình minh họa thật).",
            None,
            22,
            "JLPT N3 Chính thức 07/2023 (聴解)",
        ),
    ]
    official_full_created = 0
    for fm_title, fm_desc, written_title, written_eid_fixed, choukai_title in official_full_specs:
        w_eid = written_eid_fixed if written_eid_fixed is not None else _find_exam_id_by_title(written_title or "")
        c_eid = _find_exam_id_by_title(choukai_title)
        if w_eid is None or c_eid is None:
            continue
        w_mg = _active_qids(w_eid, "moji_goi")
        w_bd = _active_qids(w_eid, "bunpou_dokkai")
        c_qs = _active_qids(c_eid, "choukai")
        if not (w_mg and w_bd and c_qs):
            continue
        ofm_id = _create_exam_with_section(
            conn,
            title=fm_title,
            exam_type="full_mock",
            is_official_format=1,
            description=fm_desc,
            mock_category="full_mock",
        )
        _create_section_and_link(
            conn,
            exam_id=ofm_id,
            section_code="moji_goi",
            title="Phần 1: Từ vựng · Kanji (文字・語彙)",
            time_limit_sec=1800,
            order_index=1,
            question_ids=w_mg,
        )
        _create_section_and_link(
            conn,
            exam_id=ofm_id,
            section_code="bunpou_dokkai",
            title="Phần 2: Ngữ pháp · Đọc hiểu (文法・読解)",
            time_limit_sec=4200,
            order_index=2,
            question_ids=w_bd,
        )
        _create_section_and_link(
            conn,
            exam_id=ofm_id,
            section_code="choukai",
            title="Phần 3: Nghe hiểu (聴解)",
            time_limit_sec=2400,
            order_index=3,
            question_ids=c_qs,
        )
        official_full_created += 1

    # 2. moji_goi_mock (24 distinct exams: Exams 1..20 + Full Mock #01..#04)
    mg_sources = list(range(1, 21)) + [34, 35, 36, 37]
    for idx, src_eid in enumerate(mg_sources, start=1):
        src_row = conn.execute("SELECT title FROM exams WHERE id = ?", (src_eid,)).fetchone()
        src_title = src_row["title"] if src_row else f"Exam {src_eid}"
        q_ids = [
            int(r["id"])
            for r in conn.execute(
                """
                SELECT q.id FROM questions q
                JOIN sections s ON s.id = q.section_id
                WHERE s.exam_id = ? AND s.section_code = 'moji_goi' AND q.status = 'active'
                ORDER BY q.mondai_number ASC, q.question_number ASC, q.id ASC
                """,
                (src_eid,),
            ).fetchall()
        ]
        eid = _create_exam_with_section(
            conn,
            title=f"Thi thử Moji·Goi · Đề #{idx}",
            exam_type="section_pack",
            is_official_format=1,
            description=f"Đề thi thử Từ vựng · Chữ Hán (30 phút · {len(q_ids)} câu M1–M5) — Nguồn: {src_title}",
            mock_category="moji_goi_mock",
        )
        _create_section_and_link(
            conn,
            exam_id=eid,
            section_code="moji_goi",
            title="Phần 1: Từ vựng · Kanji (文字・語彙)",
            time_limit_sec=1800,
            order_index=1,
            question_ids=q_ids,
        )

    # 3. kanji_mock (37 distinct exams: 12 M1 + 8 M2 = 20q, 900s)
    k_m1 = _round_robin_pool(
        conn.execute(
            """
            SELECT q.*, s.exam_id FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE q.status = 'active' AND q.skill_domain = 'kanji' AND q.mondai_number = 1
            ORDER BY q.id ASC
            """
        ).fetchall()
    )
    k_m2 = _round_robin_pool(
        conn.execute(
            """
            SELECT q.*, s.exam_id FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE q.status = 'active' AND q.skill_domain = 'kanji' AND q.mondai_number = 2
            ORDER BY q.id ASC
            """
        ).fetchall()
    )
    num_kanji = min(37, len(k_m1) // 12, len(k_m2) // 8)
    for i in range(num_kanji):
        q_ids = [int(r["id"]) for r in k_m1[i * 12 : (i + 1) * 12]] + [
            int(r["id"]) for r in k_m2[i * 8 : (i + 1) * 8]
        ]
        eid = _create_exam_with_section(
            conn,
            title=f"Thi thử Chữ Hán · Đề #{i + 1}",
            exam_type="section_pack",
            is_official_format=1,
            description="Đề thi thử Chữ Hán chuyên biệt (15 phút · 12 câu M1 Đọc Kanji + 8 câu M2 Viết Kanji).",
            mock_category="kanji_mock",
        )
        _create_section_and_link(
            conn,
            exam_id=eid,
            section_code="moji_goi",
            title="Thi thử Chữ Hán (M1–M2)",
            time_limit_sec=900,
            order_index=1,
            question_ids=q_ids,
        )

    # 4. vocab_mock (32 distinct exams: 11 M3 + 7 M4 + 7 M5 = 25q, 1200s)
    v_m3 = _round_robin_pool(
        conn.execute(
            """
            SELECT q.*, s.exam_id FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE q.status = 'active' AND q.skill_domain = 'vocab' AND q.mondai_number = 3
            ORDER BY q.id ASC
            """
        ).fetchall()
    )
    v_m4 = _round_robin_pool(
        conn.execute(
            """
            SELECT q.*, s.exam_id FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE q.status = 'active' AND q.skill_domain = 'vocab' AND q.mondai_number = 4
            ORDER BY q.id ASC
            """
        ).fetchall()
    )
    v_m5 = _round_robin_pool(
        conn.execute(
            """
            SELECT q.*, s.exam_id FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE q.status = 'active' AND q.skill_domain = 'vocab' AND q.mondai_number = 5
            ORDER BY q.id ASC
            """
        ).fetchall()
    )
    num_vocab = min(32, len(v_m3) // 11, len(v_m4) // 7, len(v_m5) // 7)
    for i in range(num_vocab):
        q_ids = (
            [int(r["id"]) for r in v_m3[i * 11 : (i + 1) * 11]]
            + [int(r["id"]) for r in v_m4[i * 7 : (i + 1) * 7]]
            + [int(r["id"]) for r in v_m5[i * 7 : (i + 1) * 7]]
        )
        eid = _create_exam_with_section(
            conn,
            title=f"Thi thử Từ vựng · Đề #{i + 1}",
            exam_type="section_pack",
            is_official_format=1,
            description="Đề thi thử Từ vựng chuyên biệt (20 phút · 11 câu M3 Ngữ cảnh + 7 câu M4 Đồng nghĩa + 7 câu M5 Cách dùng).",
            mock_category="vocab_mock",
        )
        _create_section_and_link(
            conn,
            exam_id=eid,
            section_code="moji_goi",
            title="Thi thử Từ vựng (M3–M5)",
            time_limit_sec=1200,
            order_index=1,
            question_ids=q_ids,
        )

    # 5. grammar_mock (22 distinct exams: 13 M1 + 5 M2 + 5 M3 w/ passage = 23q, 1200s)
    g_m1 = _round_robin_pool(
        conn.execute(
            """
            SELECT q.*, s.exam_id FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE q.status = 'active' AND q.skill_domain = 'grammar' AND q.mondai_number = 1
            ORDER BY q.id ASC
            """
        ).fetchall()
    )
    g_m2 = _round_robin_pool(
        conn.execute(
            """
            SELECT q.*, s.exam_id FROM questions q
            JOIN sections s ON s.id = q.section_id
            WHERE q.status = 'active' AND q.skill_domain = 'grammar' AND q.mondai_number = 2
            ORDER BY q.id ASC
            """
        ).fetchall()
    )
    g_m3_passages_raw = conn.execute(
        """
        SELECT p.id AS passage_id, COUNT(q.id) AS qcnt
        FROM passages p
        JOIN questions q ON q.passage_id = p.id
        WHERE q.status = 'active'
          AND q.skill_domain = 'grammar'
          AND q.mondai_number = 3
          AND trim(p.content_ja) != ''
        GROUP BY p.id
        HAVING qcnt = 5
        ORDER BY p.id ASC
        """
    ).fetchall()
    g_m3_sets: list[list[int]] = []
    for pr in g_m3_passages_raw:
        qs = conn.execute(
            """
            SELECT id FROM questions
            WHERE passage_id = ? AND status = 'active' AND skill_domain = 'grammar' AND mondai_number = 3
            ORDER BY question_number ASC, id ASC
            """,
            (int(pr["passage_id"]),),
        ).fetchall()
        g_m3_sets.append([int(q["id"]) for q in qs])

    num_grammar = min(len(g_m1) // 13, len(g_m2) // 5, len(g_m3_sets))
    grammar_sets: list[list[int]] = []
    for i in range(num_grammar):
        q_ids = (
            [int(r["id"]) for r in g_m1[i * 13 : (i + 1) * 13]]
            + [int(r["id"]) for r in g_m2[i * 5 : (i + 1) * 5]]
            + g_m3_sets[i]
        )
        grammar_sets.append(q_ids)
        eid = _create_exam_with_section(
            conn,
            title=f"Thi thử Ngữ pháp · Đề #{i + 1}",
            exam_type="section_pack",
            is_official_format=1,
            description="Đề thi thử Ngữ pháp chuyên biệt (20 phút · 13 câu M1 + 5 câu M2 ★ + 5 câu M3 đoạn văn).",
            mock_category="grammar_mock",
        )
        _create_section_and_link(
            conn,
            exam_id=eid,
            section_code="bunpou_dokkai",
            title="Thi thử Ngữ pháp (M1–M3)",
            time_limit_sec=1200,
            order_index=1,
            question_ids=q_ids,
        )

    # 6. reading_mock (15 distinct exams: 4 M4 + 2 M5 + 1 M6 + 1 M7 passages, 3000s)
    def _load_reading_passages(mondai: int, prefer_qcnt_order: str) -> list[list[int]]:
        rows = conn.execute(
            f"""
            SELECT p.id AS passage_id, p.content_ja, p.media_image_path, COUNT(q.id) AS qcnt
            FROM passages p
            JOIN questions q ON q.passage_id = p.id
            WHERE q.status = 'active'
              AND q.skill_domain = 'reading'
              AND q.mondai_number = ?
              AND (trim(p.content_ja) != '' OR p.media_image_path IS NOT NULL)
            GROUP BY p.id
            ORDER BY {prefer_qcnt_order}, p.id ASC
            """,
            (mondai,),
        ).fetchall()
        sets: list[list[int]] = []
        for r in rows:
            # Verify image exists if content_ja is empty
            if not (r["content_ja"] or "").strip() and r["media_image_path"]:
                rel = str(r["media_image_path"]).lstrip("/").split("/", 2)[-1]
                if not (DATA_DIR / "processed_media" / "images" / rel).is_file():
                    continue
            qs = conn.execute(
                """
                SELECT id FROM questions
                WHERE passage_id = ? AND status = 'active' AND skill_domain = 'reading' AND mondai_number = ?
                ORDER BY question_number ASC, id ASC
                """,
                (int(r["passage_id"]), mondai),
            ).fetchall()
            if qs:
                sets.append([int(q["id"]) for q in qs])
        return sets

    r_m4 = _load_reading_passages(4, "qcnt ASC")
    r_m5 = _load_reading_passages(5, "CASE WHEN qcnt IN (2,3) THEN 0 ELSE 1 END, qcnt DESC")
    r_m6 = _load_reading_passages(6, "qcnt DESC")
    r_m7 = _load_reading_passages(7, "qcnt DESC")

    num_reading = min(15, len(r_m4) // 4, len(r_m5) // 2, len(r_m6), len(r_m7))
    reading_sets: list[list[int]] = []
    for i in range(num_reading):
        q_ids: list[int] = []
        for p_qids in r_m4[i * 4 : (i + 1) * 4]:
            q_ids.extend(p_qids)
        for p_qids in r_m5[i * 2 : (i + 1) * 2]:
            q_ids.extend(p_qids)
        q_ids.extend(r_m6[i])
        q_ids.extend(r_m7[i])
        reading_sets.append(q_ids)

        eid = _create_exam_with_section(
            conn,
            title=f"Thi thử Đọc hiểu · Đề #{i + 1}",
            exam_type="section_pack",
            is_official_format=1,
            description=f"Đề thi thử Đọc hiểu chuyên biệt (50 phút · {len(q_ids)} câu chuẩn M4 Đoạn ngắn + M5 Trung văn + M6 Trường văn + M7 Tìm thông tin).",
            mock_category="reading_mock",
        )
        _create_section_and_link(
            conn,
            exam_id=eid,
            section_code="bunpou_dokkai",
            title="Thi thử Đọc hiểu (M4–M7)",
            time_limit_sec=3000,
            order_index=1,
            question_ids=q_ids,
        )

    # 7. bunpou_dokkai_mock (15 distinct exams: Grammar set i + Reading set i, 4200s)
    num_bd = min(15, len(grammar_sets), len(reading_sets))
    for i in range(num_bd):
        q_ids = grammar_sets[i] + reading_sets[i]
        eid = _create_exam_with_section(
            conn,
            title=f"Thi thử Ngữ pháp · Đọc hiểu · Đề #{i + 1}",
            exam_type="section_pack",
            is_official_format=1,
            description=f"Đề thi thử Phần 2 JLPT N3 (70 phút · {len(q_ids)} câu: Ngữ pháp M1–M3 + Đọc hiểu M4–M7).",
            mock_category="bunpou_dokkai_mock",
        )
        _create_section_and_link(
            conn,
            exam_id=eid,
            section_code="bunpou_dokkai",
            title="Phần 2: Ngữ pháp · Đọc hiểu (文法・読解)",
            time_limit_sec=4200,
            order_index=1,
            question_ids=q_ids,
        )

    # 8. listening_mock (6 distinct exams: 4 from Full Mock #01..#04 + 2 split from Exam 33)
    for idx, src_eid in enumerate([34, 35, 36, 37], start=1):
        q_ids = [
            int(r["id"])
            for r in conn.execute(
                """
                SELECT q.id FROM questions q
                JOIN sections s ON s.id = q.section_id
                WHERE s.exam_id = ?
                  AND s.section_code = 'choukai'
                  AND q.status = 'active'
                  AND q.audio_path IS NOT NULL
                  AND q.passage_id IS NOT NULL
                ORDER BY q.mondai_number ASC, q.question_number ASC, q.id ASC
                """,
                (src_eid,),
            ).fetchall()
        ]
        eid = _create_exam_with_section(
            conn,
            title=f"Thi thử Nghe hiểu · Đề #{idx}",
            exam_type="section_pack",
            is_official_format=1,
            description=f"Đề thi thử Nghe hiểu chuẩn JLPT N3 (40 phút · {len(q_ids)} câu M1–M5 có Audio thật).",
            mock_category="listening_mock",
        )
        _create_section_and_link(
            conn,
            exam_id=eid,
            section_code="choukai",
            title="Phần 3: Nghe hiểu (聴解)",
            time_limit_sec=2400,
            order_index=1,
            question_ids=q_ids,
        )

    riki_by_m: dict[int, list[int]] = {}
    for m_num in (1, 2, 3, 4, 5):
        riki_by_m[m_num] = [
            int(r["id"])
            for r in conn.execute(
                """
                SELECT q.id FROM questions q
                JOIN sections s ON s.id = q.section_id
                WHERE s.exam_id = 33
                  AND q.status = 'active'
                  AND q.audio_path IS NOT NULL
                  AND q.passage_id IS NOT NULL
                  AND q.mondai_number = ?
                ORDER BY q.question_number ASC, q.id ASC
                """,
                (m_num,),
            ).fetchall()
        ]

    # Đề #5: M1=4, M2=3, M3=4, M4=5, M5=8 (24q); Đề #6: remainder (23q)
    split_5 = {1: 4, 2: 3, 3: 4, 4: 5, 5: 8}
    l5_qids: list[int] = []
    l6_qids: list[int] = []
    for m_num in (1, 2, 3, 4, 5):
        n5 = split_5[m_num]
        l5_qids.extend(riki_by_m[m_num][:n5])
        l6_qids.extend(riki_by_m[m_num][n5:])

    for idx, q_ids in [(5, l5_qids), (6, l6_qids)]:
        eid = _create_exam_with_section(
            conn,
            title=f"Thi thử Nghe hiểu · Đề #{idx}",
            exam_type="section_pack",
            is_official_format=1,
            description=f"Đề thi thử Nghe hiểu chuẩn JLPT N3 (40 phút · {len(q_ids)} câu M1–M5 có Audio thật — Riki Choukai).",
            mock_category="listening_mock",
        )
        _create_section_and_link(
            conn,
            exam_id=eid,
            section_code="choukai",
            title="Phần 3: Nghe hiểu (聴解)",
            time_limit_sec=2400,
            order_index=1,
            question_ids=q_ids,
        )

    # 8b. Official Past JLPT N3 Listening Packs (from ĐỀ THI official Choukai)
    official_listening_specs = [
        ("JLPT N3 Chính thức 07/2018 (聴解)", "Thi thử Nghe hiểu · JLPT N3 07/2018 (Chính thức)"),
        ("JLPT N3 Chính thức 12/2021 (聴解)", "Thi thử Nghe hiểu · JLPT N3 12/2021 (Chính thức)"),
        ("JLPT N3 Chính thức 07/2023 (聴解)", "Thi thử Nghe hiểu · JLPT N3 07/2023 (Chính thức)"),
    ]
    official_listening_created = 0
    for src_ch_title, pack_title in official_listening_specs:
        c_eid = _find_exam_id_by_title(src_ch_title)
        if c_eid is None:
            continue
        c_qs = _active_qids(c_eid, "choukai")
        if not c_qs:
            continue
        eid = _create_exam_with_section(
            conn,
            title=pack_title,
            exam_type="section_pack",
            is_official_format=1,
            description=f"Đề thi thử Nghe hiểu JLPT N3 chính thức (40 phút · {len(c_qs)} câu M1–M5 từ ĐỀ THI gốc + hình minh họa thật + audio đa giọng).",
            mock_category="listening_mock",
        )
        _create_section_and_link(
            conn,
            exam_id=eid,
            section_code="choukai",
            title="Phần 3: Nghe hiểu (聴解)",
            time_limit_sec=2400,
            order_index=1,
            question_ids=c_qs,
        )
        official_listening_created += 1

    conn.commit()
    print(
        f"[Step 6] Packaged exams: full_mock={5 + official_full_created}, moji_goi_mock={len(mg_sources)}, kanji_mock={num_kanji}, "
        f"vocab_mock={num_vocab}, grammar_mock={num_grammar}, reading_mock={num_reading}, "
        f"bunpou_dokkai_mock={num_bd}, listening_mock={6 + official_listening_created}"
    )


# ---------------------------------------------------------------------------
# Step 7: Local Mazii-Style Enrichment (option_breakdown_json & explanation_vi)
# ---------------------------------------------------------------------------
def _strip_tags_plain(s: str) -> str:
    s = _RE_RUBY_RT.sub("", s)
    return _RE_STRIP_TAGS.sub("", s).strip()


_SKIP_GRAMMAR_VARIANTS = {
    "ている", "てある", "ていく", "てくる", "ておく", "てみる", "てしまう",
    "ない", "ます", "する", "なる", "ある", "いる", "こと", "もの", "とき", "ところ",
    "つう", "とお", "れる", "がる", "おする", "ごする", "もばも", "さえば", "ばほど",
    "出す", "直す", "始める", "続ける", "終わる", "込む", "抜く", "得る", "得ない",
    "頼む", "ほしい", "間", "間に", "い", "も", "ば",
}


def _clean_han_viet(raw: str) -> str:
    hv = (raw or "").strip()
    low = hv.lower()
    if not hv or "hiragana" in low or "katakana" in low or "thuannhat" in low:
        return ""
    return hv


def _split_outside_parens(text: str) -> list[str]:
    parts: list[str] = []
    cur: list[str] = []
    depth = 0
    for ch in text:
        if ch in "(（":
            depth += 1
        elif ch in ")）" and depth > 0:
            depth -= 1
        if ch in "/・" and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return parts


def _expand_grammar_variants(pattern_ja: str) -> list[str]:
    variants: list[str] = []
    for part in _split_outside_parens(pattern_ja):
        p = part.strip()
        p = p.replace("〜", "").replace("~", "").rstrip("。？?!！").strip()
        if not p or re.search(r"[A-Za-z0-9+]", p):
            continue
        # Reject broken fragments with unbalanced parens
        if p.count("(") != p.count(")") or p.count("（") != p.count("）"):
            continue
        no_paren = re.sub(r"[（(][^）)]*[）)]", "", p).strip()
        with_paren = re.sub(r"[（()）]", "", p).strip()
        for v in (no_paren, with_paren):
            v = v.rstrip("。？?!！").strip()
            if (
                len(v) >= 2
                and v not in _SKIP_GRAMMAR_VARIANTS
                and not re.search(r"[（()）/\s]", v)
                and v not in variants
            ):
                variants.append(v)
    return variants


def _primary_han_viet(raw: str) -> str:
    if not raw:
        return ""
    first = raw.split(",")[0].strip()
    return first


class LocalMaziiEnricher:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.tagger = fugashi.Tagger()
        self.kks = pykakasi.kakasi()

        # Vocab lookup: prefer jlpt_level='N3', audio_path IS NOT NULL
        self.vocab_by_word: dict[str, dict[str, str]] = {}
        self.vocab_by_kana: dict[str, list[dict[str, str]]] = defaultdict(list)

        v_rows = conn.execute(
            """
            SELECT word_ja, reading_kana, han_viet, meaning_vi, jlpt_level, audio_path
            FROM vocab_cards
            ORDER BY
                CASE WHEN trim(meaning_vi) != '' THEN 0 ELSE 1 END,
                CASE WHEN jlpt_level = 'N3' THEN 0 ELSE 1 END,
                CASE WHEN audio_path IS NOT NULL THEN 0 ELSE 1 END,
                id ASC
            """
        ).fetchall()
        for r in v_rows:
            w = (r["word_ja"] or "").strip()
            kana = (r["reading_kana"] or "").strip()
            entry = {
                "word_ja": w,
                "reading_kana": kana,
                "han_viet": _clean_han_viet(r["han_viet"] or ""),
                "meaning_vi": (r["meaning_vi"] or "").strip(),
            }
            if w and w not in self.vocab_by_word:
                self.vocab_by_word[w] = entry
            if kana:
                self.vocab_by_kana[kana].append(entry)

        self.kanji_by_char: dict[str, dict[str, str]] = {}
        for r in conn.execute(
            "SELECT literal, han_viet, meaning_vi FROM kanji_entries"
        ).fetchall():
            lit = (r["literal"] or "").strip()
            if lit:
                self.kanji_by_char[lit] = {
                    "han_viet": _primary_han_viet(r["han_viet"] or ""),
                    "meaning_vi": (r["meaning_vi"] or "").strip(),
                }

        variant_pairs: list[tuple[str, dict[str, str]]] = []
        for r in conn.execute(
            "SELECT pattern_ja, reading_kana, meaning_vi FROM grammar_points"
        ).fetchall():
            g_entry = {
                "pattern_ja": (r["pattern_ja"] or "").strip(),
                "reading_kana": (r["reading_kana"] or "").strip(),
                "meaning_vi": (r["meaning_vi"] or "").strip(),
            }
            for var in _expand_grammar_variants(g_entry["pattern_ja"]):
                variant_pairs.append((var, g_entry))
        # Longest match first
        variant_pairs.sort(key=lambda x: len(x[0]), reverse=True)
        self.grammar_variants = variant_pairs

    def _to_hiragana(self, text: str) -> str:
        if not text:
            return ""
        res = self.kks.convert(text)
        return "".join(item.get("hira", item.get("orig", "")) for item in res)

    def _fugashi_kana(self, text: str) -> str:
        if not text:
            return ""
        parts: list[str] = []
        for tok in self.tagger(text):
            kana = getattr(tok.feature, "kana", None)
            if kana and kana != "*":
                parts.append(self._to_hiragana(kana))
            else:
                parts.append(self._to_hiragana(tok.surface))
        return "".join(parts)

    def _assemble_han_viet(self, text: str) -> str:
        kanjis = _RE_KANJI.findall(text)
        if not kanjis:
            return ""
        hv_parts: list[str] = []
        for ch in kanjis:
            if ch == "々" and hv_parts:
                hv_parts.append(hv_parts[-1])
                continue
            k_info = self.kanji_by_char.get(ch)
            if k_info and k_info["han_viet"]:
                hv_parts.append(k_info["han_viet"])
        return " ".join(hv_parts)

    def _lookup_word_or_lemma(self, text: str) -> Optional[dict[str, str]]:
        clean = _strip_tags_plain(text)
        if not clean:
            return None
        if clean in self.vocab_by_word and self.vocab_by_word[clean]["meaning_vi"]:
            return self.vocab_by_word[clean]

        toks = list(self.tagger(clean))
        best_fallback: Optional[dict[str, str]] = self.vocab_by_word.get(clean)

        # 1. Try 3-token and 2-token idioms/compounds (e.g. 気に入る, 間に合う)
        for span in (3, 2):
            for i in range(0, len(toks) - span + 1):
                prefix = "".join(toks[j].surface for j in range(i, i + span - 1))
                last_tok = toks[i + span - 1]
                last_lemma = getattr(last_tok.feature, "lemma", "") or ""
                if "-" in last_lemma and not last_lemma.startswith("-"):
                    last_lemma = last_lemma.split("-", 1)[0]
                for cand in (prefix + last_tok.surface, prefix + last_lemma):
                    v = self.vocab_by_word.get(cand)
                    if v is not None:
                        if v["meaning_vi"]:
                            return v
                        if best_fallback is None:
                            best_fallback = v

        # 2. Primary content-word token lookup (名詞/動詞/形容詞/形状詞 BEFORE 副詞)
        for pos_group in (_PRIMARY_CONTENT_POS1, _SECONDARY_CONTENT_POS1):
            for tok in toks:
                pos1 = getattr(tok.feature, "pos1", "") or ""
                lemma = getattr(tok.feature, "lemma", "") or ""
                if "-" in lemma and not lemma.startswith("-"):
                    lemma = lemma.split("-", 1)[0]
                if pos1 in pos_group:
                    for cand in (tok.surface, lemma):
                        if len(toks) > 1 and cand in _LIGHT_VERBS_MULTI:
                            continue
                        v = self.vocab_by_word.get(cand)
                        if v is not None:
                            if v["meaning_vi"] and (len(cand) >= 2 or len(toks) == 1):
                                return v
                            if best_fallback is None:
                                best_fallback = v
        return best_fallback

    def _match_grammar(self, text: str, skill_domain: str = "") -> Optional[dict[str, str]]:
        clean = _strip_tags_plain(text).rstrip("。？?!！")
        if not clean:
            return None
        # Exact match first (safe for short functional particles like ほど, から, って)
        for var, g_entry in self.grammar_variants:
            if clean == var:
                return g_entry
        # Boundary / longer-pattern match (>= 4 chars, or >= 3 chars at end in grammar domain)
        for var, g_entry in self.grammar_variants:
            if len(var) >= 4 and var in clean:
                return g_entry
            if skill_domain == "grammar" and len(var) == 3 and clean.endswith(var):
                return g_entry
        return None

    def enrich_question(self, row: sqlite3.Row) -> tuple[str, str]:
        stem_ja = row["stem_ja"] or ""
        correct_opt = row["correct_option"]
        skill_domain = row["skill_domain"] or ""
        mondai_number = int(row["mondai_number"] or 1)

        try:
            options = [str(x) for x in json.loads(row["options_json"] or "[]")]
        except Exception:
            options = []

        # 1. Extract stem focus word <u>...</u>
        u_match = re.search(r"<u>(.*?)</u>", stem_ja)
        stem_focus = _strip_tags_plain(u_match.group(1)) if u_match else ""
        stem_vocab = self._lookup_word_or_lemma(stem_focus) if stem_focus else None

        # 2. Build option_breakdown
        breakdown: list[dict[str, Any]] = []
        for idx, opt in enumerate(options, start=1):
            opt_clean = _strip_tags_plain(opt)
            is_correct = bool(correct_opt is not None and int(correct_opt) == idx)

            # Purely numeric options (e.g., "1".."4") or Vietnamese prose options (Exam 32)
            if opt_clean.isdigit() or _RE_HAS_LATIN_OR_VI.search(opt_clean):
                breakdown.append(
                    {
                        "option_number": idx,
                        "text": opt_clean,
                        "reading_kana": "",
                        "han_viet": "",
                        "meaning_vi": "",
                        "is_correct": is_correct,
                    }
                )
                continue

            reading_kana = ""
            han_viet = ""
            meaning_vi = ""

            v_match = self.vocab_by_word.get(opt_clean)
            if v_match is None and len(opt_clean) <= 18:
                v_match = self._lookup_word_or_lemma(opt_clean)

            # Kana-only reading option ONLY in Kanji M1 (never overwrite Vocab M4 etc.)
            if _RE_ONLY_KANA.match(opt_clean) and (
                skill_domain == "kanji" and mondai_number == 1
            ):
                reading_kana = opt_clean
                if stem_focus:
                    for cand in self.vocab_by_kana.get(opt_clean, []):
                        if cand["word_ja"] == stem_focus:
                            han_viet = cand["han_viet"]
                            meaning_vi = cand["meaning_vi"]
                            break
                    if not han_viet and is_correct and _RE_KANJI.search(stem_focus):
                        han_viet = (
                            stem_vocab["han_viet"]
                            if stem_vocab and stem_vocab["han_viet"]
                            else self._assemble_han_viet(stem_focus)
                        )
                        if stem_vocab and stem_vocab["meaning_vi"]:
                            meaning_vi = stem_vocab["meaning_vi"]
                elif v_match and v_match["word_ja"] == opt_clean:
                    han_viet = v_match["han_viet"]
                    meaning_vi = v_match["meaning_vi"]
            else:
                g_match = self._match_grammar(opt_clean, skill_domain=skill_domain)
                if v_match is not None and v_match["word_ja"] == opt_clean and v_match["meaning_vi"]:
                    reading_kana = v_match["reading_kana"] or self._fugashi_kana(opt_clean)
                    han_viet = v_match["han_viet"] or self._assemble_han_viet(opt_clean)
                    meaning_vi = v_match["meaning_vi"]
                elif g_match is not None and (
                    skill_domain == "grammar"
                    or (v_match is None and len(opt_clean) <= 10)
                    or (v_match is not None and not v_match["meaning_vi"])
                ):
                    reading_kana = self._fugashi_kana(opt_clean)
                    han_viet = self._assemble_han_viet(opt_clean)
                    meaning_vi = f"[Ngữ pháp {g_match['pattern_ja']}] {g_match['meaning_vi']}"
                elif v_match is not None and v_match["meaning_vi"]:
                    reading_kana = self._fugashi_kana(opt_clean)
                    han_viet = self._assemble_han_viet(opt_clean) or v_match["han_viet"]
                    if len(opt_clean) <= 10:
                        meaning_vi = v_match["meaning_vi"]
                    else:
                        meaning_vi = f"{v_match['word_ja']}: {v_match['meaning_vi']}"
                elif g_match is not None:
                    reading_kana = self._fugashi_kana(opt_clean)
                    han_viet = self._assemble_han_viet(opt_clean)
                    meaning_vi = f"[Ngữ pháp {g_match['pattern_ja']}] {g_match['meaning_vi']}"
                elif _RE_HAS_JP.search(opt_clean):
                    reading_kana = self._fugashi_kana(opt_clean)
                    han_viet = self._assemble_han_viet(opt_clean)
                    if len(opt_clean) == 1 and opt_clean in self.kanji_by_char:
                        meaning_vi = self.kanji_by_char[opt_clean]["meaning_vi"]
                    elif v_match is not None and v_match["meaning_vi"]:
                        meaning_vi = v_match["meaning_vi"]

            # Clean concise meaning if very long
            if len(meaning_vi) > 220:
                meaning_vi = meaning_vi[:217].rstrip() + "..."

            breakdown.append(
                {
                    "option_number": idx,
                    "text": opt_clean,
                    "reading_kana": reading_kana,
                    "han_viet": han_viet,
                    "meaning_vi": meaning_vi,
                    "is_correct": is_correct,
                }
            )

        # 3. Update explanation_vi idempotently
        base_expl = _RE_PRIOR_MAZII_BLOCK.sub("", row["explanation_vi"] or "").strip()
        base_expl = _RE_INTERNAL_HV_LABEL.sub("", base_expl).strip()
        additions: list[str] = []

        if stem_focus:
            if stem_vocab is not None and (stem_vocab["meaning_vi"] or stem_vocab["han_viet"]):
                hv_part = f" · {stem_vocab['han_viet']}" if stem_vocab["han_viet"] else ""
                kana_part = (
                    stem_vocab["reading_kana"]
                    if stem_vocab["word_ja"] == stem_focus and stem_vocab["reading_kana"]
                    else self._fugashi_kana(stem_focus)
                )
                m_part = f": {stem_vocab['meaning_vi']}" if stem_vocab["meaning_vi"] else ""
                if stem_focus not in base_expl or len(base_expl) < 60:
                    additions.append(
                        f"Từ trọng tâm: {stem_focus} ({kana_part}{hv_part}){m_part}"
                    )
            elif _RE_KANJI.search(stem_focus):
                hv = self._assemble_han_viet(stem_focus)
                kana_part = self._fugashi_kana(stem_focus)
                if hv and (stem_focus not in base_expl or len(base_expl) < 60):
                    additions.append(f"Từ trọng tâm: {stem_focus} ({kana_part} · {hv})")

        if len(base_expl) < 45 and correct_opt is not None and 1 <= int(correct_opt) <= len(breakdown):
            c_item = breakdown[int(correct_opt) - 1]
            c_meta = [x for x in (c_item["reading_kana"], c_item["han_viet"]) if x]
            meta_str = f" ({' · '.join(c_meta)})" if c_meta else ""
            if c_item["meaning_vi"]:
                additions.append(
                    f"Đáp án ({correct_opt}) {c_item['text']}{meta_str}: {c_item['meaning_vi']}"
                )

        if additions:
            mazii_block = "[Mazii Phân Tích] " + " | ".join(additions)
            final_expl = f"{base_expl}\n{mazii_block}".strip() if base_expl else mazii_block
        else:
            final_expl = base_expl

        # Ensure final explanation is also clean HTML
        final_expl = clean_rich_html(final_expl, allow_br=True)
        return json.dumps(breakdown, ensure_ascii=False), final_expl


def enrich_all_active_questions(conn: sqlite3.Connection) -> None:
    enricher = LocalMaziiEnricher(conn)
    rows = conn.execute(
        """
        SELECT id, skill_domain, mondai_number, stem_ja, options_json, correct_option,
               explanation_vi, option_breakdown_json
        FROM questions
        WHERE status = 'active'
        ORDER BY id ASC
        """
    ).fetchall()

    updates: list[tuple[str, str, int]] = []
    for r in rows:
        bd_json, expl_vi = enricher.enrich_question(r)
        if bd_json != (r["option_breakdown_json"] or "") or expl_vi != (r["explanation_vi"] or ""):
            updates.append((bd_json, expl_vi, int(r["id"])))

    if updates:
        conn.executemany(
            "UPDATE questions SET option_breakdown_json = ?, explanation_vi = ? WHERE id = ?",
            updates,
        )
        conn.commit()
    print(f"[Step 7] Enriched {len(updates)} / {len(rows)} active questions locally")


def main() -> None:
    ensure_backup()
    conn = open_db()
    try:
        upgrade_schema(conn)
        fix_misclassified_and_spillover(conn)
        repair_all_rich_html(conn)
        repair_wrapped_stem_newlines(conn)
        normalize_grammar_m2(conn)
        restore_passage_paragraphs(conn)
        package_exams(conn)
        enrich_all_active_questions(conn)
    finally:
        conn.close()
    print("[Done] repair_and_package_db.py completed cleanly.")


if __name__ == "__main__":
    main()
