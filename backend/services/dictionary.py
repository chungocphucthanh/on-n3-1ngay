"""Sub-10ms Mazii-style FTS5 dictionary search and Japanese morphological analyzer."""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import time
import unicodedata
from typing import Any, Optional

import fugashi
import pykakasi

from backend.services.media import format_media_url

_KATAKANA_START = ord("ァ")
_KATAKANA_END = ord("ヶ")
_HIRAGANA_OFFSET = ord("ぁ") - _KATAKANA_START

_KANJI_RE = re.compile(r"[\u4e00-\u9fff々]")
_HAS_JP_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
_FTS_STRIP_RE = re.compile(r"[\"'*():^+\-/\\.,?!;~〜～・\[\]{}<>「」『』（）=]+")
_PAREN_RE = re.compile(r"[（(][^）)]*[）)]")
_FTS_RESERVED = {"AND", "OR", "NOT", "NEAR"}

_nlp_lock = threading.Lock()
_tagger: Optional[fugashi.Tagger] = None
_kakasi: Optional[pykakasi.kakasi] = None
_grammar_cache: Optional[list[dict[str, Any]]] = None


def _get_tagger() -> fugashi.Tagger:
    global _tagger
    if _tagger is None:
        with _nlp_lock:
            if _tagger is None:
                _tagger = fugashi.Tagger()
    return _tagger


def _get_kakasi() -> pykakasi.kakasi:
    global _kakasi
    if _kakasi is None:
        with _nlp_lock:
            if _kakasi is None:
                _kakasi = pykakasi.kakasi()
    return _kakasi


def katakana_to_hiragana(text: str) -> str:
    """Convert katakana characters to hiragana while leaving other characters intact."""
    out: list[str] = []
    for ch in text:
        code = ord(ch)
        if _KATAKANA_START <= code <= _KATAKANA_END:
            out.append(chr(code + _HIRAGANA_OFFSET))
        else:
            out.append(ch)
    return "".join(out)


def to_hiragana(text: str) -> str:
    """Convert any Japanese text (Kanji/Katakana/Hiragana) into Hiragana."""
    if not text:
        return ""
    items = _get_kakasi().convert(text)
    return "".join(katakana_to_hiragana(item.get("hira", item.get("orig", ""))) for item in items)


def strip_vi_accents(text: str) -> str:
    """Strip Vietnamese diacritics including đ/Đ -> d/D for ASCII matching."""
    if not text:
        return ""
    s = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def _safe_json_list(raw: Any) -> list[Any]:
    if isinstance(raw, list):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, list) else []
        except Exception:
            return []
    return []


def _format_vocab_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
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
        "audio_url": format_media_url(row["audio_path"], "anki"),
        "jlpt_level": row["jlpt_level"] or "N3",
        "is_user_saved": bool(row["is_user_saved"]),
    }


def _format_kanji_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "literal": row["literal"] or "",
        "han_viet": row["han_viet"] or "",
        "onyomi": [str(x) for x in _safe_json_list(row["onyomi_json"])],
        "kunyomi": [str(x) for x in _safe_json_list(row["kunyomi_json"])],
        "radical": row["radical"] or "",
        "stroke_count": int(row["stroke_count"] or 0),
        "jlpt_level": row["jlpt_level"] or "",
        "meaning_vi": row["meaning_vi"] or "",
        "meaning_en": row["meaning_en"] or "",
        "svg_paths": [str(x) for x in _safe_json_list(row["svg_paths_json"])],
    }


def _format_grammar_row(row: sqlite3.Row) -> dict[str, Any]:
    raw_examples = _safe_json_list(row["examples_json"])
    examples: list[dict[str, str]] = []
    for ex in raw_examples:
        if isinstance(ex, dict):
            examples.append(
                {"ja": str(ex.get("ja", "")), "vi": str(ex.get("vi", ""))}
            )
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


def build_fts_query(raw_query: str, *, use_prefix: bool = True) -> Optional[str]:
    """Sanitize any user query into a syntax-error-proof SQLite FTS5 MATCH string."""
    # Replace đ/Đ -> d/D because FTS5 unicode61 remove_diacritics does not fold đ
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


def _search_vocab(conn: sqlite3.Connection, q_clean: str, limit: int) -> list[dict[str, Any]]:
    seen: dict[int, dict[str, Any]] = {}
    q_ascii = strip_vi_accents(q_clean).lower()
    has_jp = bool(_HAS_JP_RE.search(q_clean))

    # 1. Indexed exact & prefix matches for Japanese queries
    if has_jp:
        exact_rows = conn.execute(
            """
            SELECT *
            FROM vocab_cards
            WHERE word_ja = ? OR reading_kana = ?
            ORDER BY is_user_saved DESC, (audio_path IS NOT NULL) DESC, id ASC
            LIMIT ?
            """,
            (q_clean, q_clean, limit),
        ).fetchall()
        for r in exact_rows:
            seen[int(r["id"])] = _format_vocab_row(r)

        if len(seen) < limit and len(q_ascii) >= 2:
            prefix_rows = conn.execute(
                """
                SELECT *
                FROM vocab_cards
                WHERE word_ja LIKE ? || '%' OR reading_kana LIKE ? || '%'
                ORDER BY length(word_ja) ASC, id ASC
                LIMIT ?
                """,
                (q_clean, q_clean, limit),
            ).fetchall()
            for r in prefix_rows:
                rid = int(r["id"])
                if rid not in seen:
                    seen[rid] = _format_vocab_row(r)
                if len(seen) >= limit:
                    break

    # 2. Sub-10ms FTS5 search (exact phrase/tokens first, then prefix)
    if len(seen) < limit:
        for use_prefix in (False, True):
            if len(seen) >= limit:
                break
            fts_q = build_fts_query(q_clean, use_prefix=use_prefix)
            if not fts_q:
                continue
            try:
                fts_rows = conn.execute(
                    """
                    SELECT v.*
                    FROM dict_vocab_fts f
                    JOIN vocab_cards v ON v.id = f.vocab_id
                    WHERE dict_vocab_fts MATCH ?
                    ORDER BY bm25(dict_vocab_fts) ASC
                    LIMIT ?
                    """,
                    (fts_q, limit * 2),
                ).fetchall()
                for r in fts_rows:
                    rid = int(r["id"])
                    if rid not in seen:
                        seen[rid] = _format_vocab_row(r)
                    if len(seen) >= limit:
                        break
            except sqlite3.OperationalError:
                pass

    # 3. Japanese substring fallback (e.g. searching single kanji inside compound)
    if len(seen) < limit and has_jp:
        like_rows = conn.execute(
            """
            SELECT *
            FROM vocab_cards
            WHERE word_ja LIKE '%' || ? || '%'
               OR reading_kana LIKE '%' || ? || '%'
            ORDER BY length(word_ja) ASC, id ASC
            LIMIT ?
            """,
            (q_clean, q_clean, limit),
        ).fetchall()
        for r in like_rows:
            rid = int(r["id"])
            if rid not in seen:
                seen[rid] = _format_vocab_row(r)
            if len(seen) >= limit:
                break

    return list(seen.values())[:limit]


def _search_kanji(conn: sqlite3.Connection, q_clean: str, limit: int) -> list[dict[str, Any]]:
    seen: dict[int, dict[str, Any]] = {}
    q_ascii = strip_vi_accents(q_clean).lower()

    # 1. Any Kanji literal characters present in query
    kanji_chars = list(dict.fromkeys(_KANJI_RE.findall(q_clean)))
    if kanji_chars:
        placeholders = ",".join("?" for _ in kanji_chars)
        rows = conn.execute(
            f"SELECT * FROM kanji_entries WHERE literal IN ({placeholders})",
            kanji_chars,
        ).fetchall()
        by_lit = {r["literal"]: r for r in rows}
        for ch in kanji_chars:
            if ch in by_lit:
                r = by_lit[ch]
                seen[int(r["id"])] = _format_kanji_row(r)

    # 2. Exact Hán Việt match (single or multi-token like 'nhật bản' -> 'nhat' or 'ban')
    if len(seen) < limit and q_ascii:
        exact_rows = conn.execute(
            """
            SELECT *
            FROM kanji_entries
            WHERE LOWER(han_viet_ascii) = ?
               OR LOWER(han_viet_ascii) LIKE ? || ',%'
               OR LOWER(han_viet_ascii) LIKE '%, ' || ?
            ORDER BY (jlpt_level != '') DESC, stroke_count ASC
            LIMIT ?
            """,
            (q_ascii, q_ascii, q_ascii, limit),
        ).fetchall()
        for r in exact_rows:
            rid = int(r["id"])
            if rid not in seen:
                seen[rid] = _format_kanji_row(r)

    # 3. FTS5 search
    if len(seen) < limit:
        fts_q = build_fts_query(q_clean, use_prefix=True)
        if fts_q:
            try:
                fts_rows = conn.execute(
                    """
                    SELECT k.*
                    FROM dict_kanji_fts f
                    JOIN kanji_entries k ON k.id = f.kanji_id
                    WHERE dict_kanji_fts MATCH ?
                    ORDER BY bm25(dict_kanji_fts) ASC
                    LIMIT ?
                    """,
                    (fts_q, limit * 2),
                ).fetchall()
                for r in fts_rows:
                    rid = int(r["id"])
                    if rid not in seen:
                        seen[rid] = _format_kanji_row(r)
                    if len(seen) >= limit:
                        break
            except sqlite3.OperationalError:
                pass

    # 4. Multi-word Hán Việt fallback (e.g. 'nhật bản' -> match 'nhật' OR 'bản')
    if len(seen) < limit and " " in q_ascii:
        tokens = [t for t in q_ascii.split() if len(t) >= 2]
        if tokens:
            or_query = " OR ".join(f'"{t}"*' for t in tokens[:4])
            try:
                or_rows = conn.execute(
                    """
                    SELECT k.*
                    FROM dict_kanji_fts f
                    JOIN kanji_entries k ON k.id = f.kanji_id
                    WHERE dict_kanji_fts MATCH ?
                    ORDER BY bm25(dict_kanji_fts) ASC
                    LIMIT ?
                    """,
                    (or_query, limit),
                ).fetchall()
                for r in or_rows:
                    rid = int(r["id"])
                    if rid not in seen:
                        seen[rid] = _format_kanji_row(r)
                    if len(seen) >= limit:
                        break
            except sqlite3.OperationalError:
                pass

    return list(seen.values())[:limit]


def _search_grammar(conn: sqlite3.Connection, q_clean: str, limit: int) -> list[dict[str, Any]]:
    seen: dict[int, dict[str, Any]] = {}

    # 1. Direct pattern substring match
    like_rows = conn.execute(
        """
        SELECT *
        FROM grammar_points
        WHERE pattern_ja LIKE '%' || ? || '%'
           OR reading_kana LIKE '%' || ? || '%'
        ORDER BY length(pattern_ja) ASC, id ASC
        LIMIT ?
        """,
        (q_clean, q_clean, limit),
    ).fetchall()
    for r in like_rows:
        seen[int(r["id"])] = _format_grammar_row(r)

    # 2. FTS5 search
    if len(seen) < limit:
        fts_q = build_fts_query(q_clean, use_prefix=True)
        if fts_q:
            try:
                fts_rows = conn.execute(
                    """
                    SELECT g.*
                    FROM dict_grammar_fts f
                    JOIN grammar_points g ON g.id = f.grammar_id
                    WHERE dict_grammar_fts MATCH ?
                    ORDER BY bm25(dict_grammar_fts) ASC
                    LIMIT ?
                    """,
                    (fts_q, limit * 2),
                ).fetchall()
                for r in fts_rows:
                    rid = int(r["id"])
                    if rid not in seen:
                        seen[rid] = _format_grammar_row(r)
                    if len(seen) >= limit:
                        break
            except sqlite3.OperationalError:
                pass

    return list(seen.values())[:limit]


def search_dictionary(
    conn: sqlite3.Connection,
    q: str,
    tab: str = "all",
    limit: int = 20,
) -> dict[str, Any]:
    """Execute unified sub-10ms dictionary search across vocab, kanji, and grammar."""
    t0 = time.perf_counter()
    q_clean = q.strip()
    vocab: list[dict[str, Any]] = []
    kanji: list[dict[str, Any]] = []
    grammar: list[dict[str, Any]] = []

    if q_clean:
        if tab in ("all", "vocab"):
            vocab = _search_vocab(conn, q_clean, limit)
        if tab in ("all", "kanji"):
            kanji = _search_kanji(conn, q_clean, limit)
        if tab in ("all", "grammar"):
            grammar = _search_grammar(conn, q_clean, limit)

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "query": q,
        "latency_ms": latency_ms,
        "vocab": vocab,
        "kanji": kanji,
        "grammar": grammar,
    }


def get_kanji_detail(
    conn: sqlite3.Connection, literal: str, vocab_limit: int = 15
) -> Optional[dict[str, Any]]:
    """Fetch a single kanji entry plus related vocabulary containing that kanji."""
    ch = literal.strip()
    if not ch:
        return None
    row = conn.execute(
        "SELECT * FROM kanji_entries WHERE literal = ?", (ch[0],)
    ).fetchone()
    if row is None:
        return None

    vocab_rows = conn.execute(
        """
        SELECT *
        FROM vocab_cards
        WHERE word_ja LIKE '%' || ? || '%'
        ORDER BY (jlpt_level = 'N3') DESC, (audio_path IS NOT NULL) DESC, length(word_ja) ASC
        LIMIT ?
        """,
        (ch[0], vocab_limit),
    ).fetchall()

    return {
        "kanji": _format_kanji_row(row),
        "related_vocab": [_format_vocab_row(r) for r in vocab_rows],
    }


def _compile_grammar_variants(pattern_ja: str) -> list[list[str]]:
    """Split a grammar pattern like '〜に対して / 〜に対する' into ordered matchable parts."""
    cleaned = _PAREN_RE.sub("", pattern_ja)
    raw_alts = re.split(r"[/／・]", cleaned)
    variants: list[list[str]] = []
    for idx, alt in enumerate(raw_alts):
        alt = alt.strip()
        if not alt:
            continue
        # Skip conjugation-note suffixes after '/' like 'Vる', 'ている', 'Nの'
        if idx > 0 and (
            re.match(r"^[VNAvna]", alt)
            or alt in {"ている", "てある", "ておく", "ない", "ます", "た"}
        ):
            continue
        # Split on wave dash 〜 / ～ to handle discontinuous patterns
        frags = [f.strip() for f in re.split(r"[〜～~]+", alt) if f.strip()]
        if not frags:
            continue
        if all(len(f) >= 2 for f in frags):
            variants.append(frags)
    return variants


def _get_grammar_cache(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    global _grammar_cache
    if _grammar_cache is None:
        with _nlp_lock:
            if _grammar_cache is None:
                rows = conn.execute("SELECT * FROM grammar_points").fetchall()
                compiled: list[dict[str, Any]] = []
                for r in rows:
                    entry = _format_grammar_row(r)
                    variants = _compile_grammar_variants(entry["pattern_ja"])
                    kana_variants = _compile_grammar_variants(entry["reading_kana"])
                    compiled.append(
                        {
                            "entry": entry,
                            "variants": variants,
                            "kana_variants": kana_variants,
                        }
                    )
                _grammar_cache = compiled
    return _grammar_cache


def _match_fragments_in_order(text: str, frags: list[str]) -> bool:
    pos = 0
    for frag in frags:
        idx = text.find(frag, pos)
        if idx == -1:
            return False
        pos = idx + len(frag)
    return True


def analyze_selection(conn: sqlite3.Connection, text: str) -> dict[str, Any]:
    """Morphologically tokenize Japanese text and return vocab, kanji, and grammar matches."""
    tagger = _get_tagger()
    tokens: list[dict[str, str]] = []
    candidate_words: list[str] = []
    seen_candidates: set[str] = set()

    for word in tagger(text):
        surface = word.surface
        if not surface or surface.isspace():
            continue

        raw_lemma = getattr(word.feature, "lemma", None)
        lemma = raw_lemma.split("-")[0] if raw_lemma else surface
        if not lemma:
            lemma = surface

        raw_kana = getattr(word.feature, "kana", None)
        if raw_kana and raw_kana != "*":
            reading_kana = katakana_to_hiragana(raw_kana)
        else:
            reading_kana = to_hiragana(surface)

        pos1 = getattr(word.feature, "pos1", None) or ""

        tokens.append(
            {
                "surface": surface,
                "lemma": lemma,
                "reading_kana": reading_kana,
                "pos": pos1,
            }
        )

        if pos1 != "補助記号":
            for cand in (lemma, surface):
                if cand and cand not in seen_candidates:
                    seen_candidates.add(cand)
                    candidate_words.append(cand)

    # Vocab lookup in a single batch query
    vocab_matches: list[dict[str, Any]] = []
    if candidate_words:
        placeholders = ",".join("?" for _ in candidate_words)
        rows = conn.execute(
            f"""
            SELECT *
            FROM vocab_cards
            WHERE word_ja IN ({placeholders})
            ORDER BY (jlpt_level = 'N3') DESC, (audio_path IS NOT NULL) DESC, id ASC
            """,
            candidate_words,
        ).fetchall()
        by_word: dict[str, sqlite3.Row] = {}
        for r in rows:
            w = r["word_ja"]
            if w not in by_word:
                by_word[w] = r

        seen_vocab_ids: set[int] = set()
        for cand in candidate_words:
            row = by_word.get(cand)
            if row is not None:
                vid = int(row["id"])
                if vid not in seen_vocab_ids:
                    seen_vocab_ids.add(vid)
                    vocab_matches.append(_format_vocab_row(row))
                    if len(vocab_matches) >= 30:
                        break

    # Kanji character breakdown in appearance order
    kanji_chars = list(dict.fromkeys(_KANJI_RE.findall(text)))
    kanji_breakdown: list[dict[str, Any]] = []
    if kanji_chars:
        placeholders = ",".join("?" for _ in kanji_chars)
        k_rows = conn.execute(
            f"SELECT * FROM kanji_entries WHERE literal IN ({placeholders})",
            kanji_chars,
        ).fetchall()
        by_lit = {r["literal"]: r for r in k_rows}
        for ch in kanji_chars:
            if ch in by_lit:
                kanji_breakdown.append(_format_kanji_row(by_lit[ch]))

    # N3 grammar pattern detection
    text_hira = to_hiragana(text)
    grammar_matches: list[dict[str, Any]] = []
    for item in _get_grammar_cache(conn):
        matched = any(
            _match_fragments_in_order(text, frags) for frags in item["variants"]
        )
        if not matched and text_hira:
            matched = any(
                _match_fragments_in_order(text_hira, frags)
                for frags in item["kana_variants"]
            )
        if matched:
            grammar_matches.append(item["entry"])
            if len(grammar_matches) >= 15:
                break

    return {
        "text": text,
        "tokens": tokens,
        "vocab_matches": vocab_matches,
        "kanji_breakdown": kanji_breakdown,
        "grammar_matches": grammar_matches,
    }
