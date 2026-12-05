"""Web researcher & TTS Choukai synthesizer for N3 Mazii Local Exam Hub.

Downloads & caches open Japanese dictionary/Kanji/SVG datasets into `data/raw_web/`,
normalizes them into `data/staging/web_research/`, exports the curated Vietnamese
JLPT N3 grammar bank, and synthesizes 2 complete N3 Choukai Mock Listening Sets
using `edge-tts` + `pydub` into `data/processed_audio/tts_choukai/`.

Never touches `data/n3_exam_hub.db` or user original study folders.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import io
import json
import re
import subprocess
import time
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import edge_tts
from lxml import etree
import pykakasi
from pydub import AudioSegment
import requests

from backend.ingestion.n3_grammar_bank import N3_GRAMMAR_PATTERNS
from backend.ingestion.tts_choukai_scripts import CHOUKAI_MOCKS

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_WEB_DIR = PROJECT_ROOT / "data" / "raw_web"
STAGING_DIR = PROJECT_ROOT / "data" / "staging" / "web_research"
TTS_AUDIO_DIR = PROJECT_ROOT / "data" / "processed_audio" / "tts_choukai"

USER_AGENT = "n3-mazii-local/1.0"

DATASETS: dict[str, dict[str, str]] = {
    "jmdict_common": {
        "url": "https://github.com/scriptin/jmdict-simplified/releases/download/3.6.2%2B20261201004531/jmdict-eng-common-3.6.2%2B20261201004531.json.zip",
        "filename": "jmdict-eng-common.json.zip",
    },
    "kanjidic2_en": {
        "url": "https://github.com/scriptin/jmdict-simplified/releases/download/3.6.2%2B20261201004531/kanjidic2-en-3.6.2%2B20261201004531.json.zip",
        "filename": "kanjidic2-en.json.zip",
    },
    "kanjidic_vn_index": {
        "url": "https://github.com/trungnt2910/KanjiDictVN/releases/download/trungnt2910.hannom.20251225-154650.kanjidic2.2025-345/KANJIDIC_vietnamese.json",
        "filename": "KANJIDIC_vietnamese.json",
    },
    "kanjidic_vn_zip": {
        "url": "https://github.com/trungnt2910/KanjiDictVN/releases/download/trungnt2910.hannom.20251225-154650.kanjidic2.2025-345/KANJIDIC_vietnamese.zip",
        "filename": "KANJIDIC_vietnamese.zip",
    },
    "kanjivg_stripped": {
        "url": "https://github.com/KanjiVG/kanjivg/releases/download/r20260714/kanjivg-20260714-stripped.zip",
        "filename": "kanjivg-stripped.zip",
    },
    "open_anki_n3_csv": {
        "url": "https://raw.githubusercontent.com/jamsinclair/open-anki-jlpt-decks/main/src/n3.csv",
        "filename": "n3.csv",
    },
}

# Safe XML parser: strictly disables DTD loading and external entity resolution.
SAFE_XML_PARSER = etree.XMLParser(
    resolve_entities=False,
    load_dtd=False,
    no_network=True,
    recover=False,
)

VOICE_MAP: dict[str, str] = {
    "narrator": "ja-JP-KeitaNeural",
    "male": "ja-JP-KeitaNeural",
    "female": "ja-JP-NanamiNeural",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def strip_vi_accents(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def is_katakana_only(text: str) -> bool:
    if not text:
        return False
    for ch in text:
        if not ("\u30a0" <= ch <= "\u30ff" or ch == "ー"):
            return False
    return True


def is_kanji(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9fff"


def download_with_cache(
    url: str,
    dest: Path,
    refresh: bool = False,
    max_retries: int = 4,
    timeout: int = 120,
) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0 and not refresh:
        return dest

    headers = {"User-Agent": USER_AGENT}
    last_err: Exception | None = None
    for attempt in range(max_retries):
        try:
            with requests.get(
                url,
                headers=headers,
                stream=True,
                timeout=timeout,
                allow_redirects=True,
            ) as resp:
                resp.raise_for_status()
                tmp = dest.with_suffix(dest.suffix + ".part")
                with open(tmp, "wb") as out:
                    for chunk in resp.iter_content(chunk_size=65536):
                        if chunk:
                            out.write(chunk)
                tmp.replace(dest)
                return dest
        except Exception as exc:
            last_err = exc
            if attempt < max_retries - 1:
                time.sleep(1.5 * (2 ** attempt))
    raise RuntimeError(f"Failed to download {url}: {last_err}")


def fetch_all_raw_datasets(refresh: bool = False) -> dict[str, dict[str, Any]]:
    meta: dict[str, dict[str, Any]] = {}
    for key, spec in DATASETS.items():
        dest = RAW_WEB_DIR / spec["filename"]
        download_with_cache(spec["url"], dest, refresh=refresh)
        meta[key] = {
            "url": spec["url"],
            "path": str(dest.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "size_bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
        }

    # Verify KANJIDIC_vietnamese.json index schema points to KANJIDIC_vietnamese.zip
    vn_index_path = RAW_WEB_DIR / "KANJIDIC_vietnamese.json"
    vn_index = json.loads(vn_index_path.read_text(encoding="utf-8"))
    meta["kanjidic_vn_index"]["schema_revision"] = vn_index.get("revision", "")
    meta["kanjidic_vn_index"]["download_url"] = vn_index.get("downloadUrl", "")
    return meta


def load_n3_csv(csv_path: Path) -> tuple[list[dict[str, str]], set[tuple[str, str]], set[str], set[str]]:
    rows: list[dict[str, str]] = []
    exact_pairs: set[tuple[str, str]] = set()
    expr_set: set[str] = set()
    n3_kanjis: set[str] = set()

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            expr = (row.get("expression") or "").strip()
            reading = (row.get("reading") or "").strip()
            meaning = (row.get("meaning") or "").strip()
            if not expr and not reading:
                continue
            rows.append({
                "expression": expr,
                "reading": reading,
                "meaning": meaning,
                "tags": (row.get("tags") or "").strip(),
            })
            exact_pairs.add((expr, reading))
            if expr:
                expr_set.add(expr)
                for ch in expr:
                    if is_kanji(ch):
                        n3_kanjis.add(ch)

    return rows, exact_pairs, expr_set, n3_kanjis


def _to_romaji(kks: pykakasi.kakasi, text: str) -> str:
    if not text:
        return ""
    return "".join(part.get("hepburn", "") for part in kks.convert(text)).strip()


def _derive_category_tags(word_ja: str, pos_list: list[str]) -> str:
    tags: list[str] = []
    if is_katakana_only(word_ja):
        tags.append("Katakana")
    if any(p.startswith("adv") for p in pos_list):
        tags.append("Phó từ")
    # Detect simple reduplicated onomatopoeia / mimetic words (ABAB in kana)
    if len(word_ja) == 4 and word_ja[:2] == word_ja[2:] and not any(is_kanji(c) for c in word_ja):
        tags.append("Từ láy")
    return ", ".join(tags)


def build_jmdict_vocab(
    jmdict_zip_path: Path,
    n3_rows: list[dict[str, str]],
    n3_exact: set[tuple[str, str]],
    n3_exprs: set[str],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    with zipfile.ZipFile(jmdict_zip_path, "r") as zf:
        json_names = [n for n in zf.namelist() if n.endswith(".json")]
        if not json_names:
            raise RuntimeError("No JSON file found inside jmdict zip")
        jdata = json.loads(zf.read(json_names[0]).decode("utf-8"))

    kks = pykakasi.kakasi()
    vocab_entries: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()
    matched_n3_pairs: set[tuple[str, str]] = set()
    matched_n3_exprs: set[str] = set()

    for word in jdata.get("words", []):
        kanji_forms = word.get("kanji", [])
        kana_forms = word.get("kana", [])

        # Primary written form
        common_kanji = [k["text"] for k in kanji_forms if k.get("common")]
        all_kanji = [k["text"] for k in kanji_forms]
        common_kana = [k["text"] for k in kana_forms if k.get("common")]
        all_kana = [k["text"] for k in kana_forms]

        if common_kanji:
            word_ja = common_kanji[0]
        elif all_kanji:
            word_ja = all_kanji[0]
        elif common_kana:
            word_ja = common_kana[0]
        elif all_kana:
            word_ja = all_kana[0]
        else:
            continue

        # Primary reading matching word_ja if kanji exists
        reading_kana = ""
        if all_kanji:
            for k in kana_forms:
                applies = k.get("appliesToKanji", ["*"])
                if k.get("common") and ("*" in applies or word_ja in applies):
                    reading_kana = k["text"]
                    break
            if not reading_kana:
                for k in kana_forms:
                    applies = k.get("appliesToKanji", ["*"])
                    if "*" in applies or word_ja in applies:
                        reading_kana = k["text"]
                        break
        if not reading_kana:
            reading_kana = common_kana[0] if common_kana else (all_kana[0] if all_kana else word_ja)

        dedup_key = (word_ja, reading_kana)
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)

        # Cross-tag N3 across all kanji/kana forms of this JMdict entry
        is_n3 = False
        candidate_forms = all_kanji if all_kanji else all_kana
        for kform in candidate_forms:
            for rform in all_kana:
                if (kform, rform) in n3_exact:
                    is_n3 = True
                    matched_n3_pairs.add((kform, rform))
                    matched_n3_exprs.add(kform)
            if kform in n3_exprs:
                is_n3 = True
                matched_n3_exprs.add(kform)
        if not all_kanji:
            for rform in all_kana:
                if (rform, rform) in n3_exact or (rform, "") in n3_exact:
                    is_n3 = True
                    matched_n3_exprs.add(rform)

        glosses: list[str] = []
        pos_list: list[str] = []
        for sense in word.get("sense", []):
            for p in sense.get("partOfSpeech", []):
                if p not in pos_list:
                    pos_list.append(p)
            for g in sense.get("gloss", []):
                if g.get("lang", "eng") == "eng":
                    txt = g.get("text", "").strip()
                    if txt and txt not in glosses:
                        glosses.append(txt)
                if len(glosses) >= 6:
                    break
            if len(glosses) >= 6:
                break

        vocab_entries.append({
            "jmdict_id": str(word.get("id", "")),
            "word_ja": word_ja,
            "reading_kana": reading_kana,
            "romaji": _to_romaji(kks, reading_kana or word_ja),
            "meaning_en": "; ".join(glosses),
            "pos_tags": ", ".join(pos_list),
            "category_tags": _derive_category_tags(word_ja, pos_list),
            "jlpt_level": "N3" if is_n3 else "",
        })

    # Append any unmatched entries from open-anki n3.csv so 100% of N3 list is included
    added_from_n3_csv = 0
    for row in n3_rows:
        expr = row["expression"] or row["reading"]
        reading = row["reading"] or expr
        if (expr, reading) in seen_keys or (expr in matched_n3_exprs):
            continue
        seen_keys.add((expr, reading))
        added_from_n3_csv += 1
        vocab_entries.append({
            "jmdict_id": "",
            "word_ja": expr,
            "reading_kana": reading,
            "romaji": _to_romaji(kks, reading),
            "meaning_en": row["meaning"],
            "pos_tags": "",
            "category_tags": _derive_category_tags(expr, []),
            "jlpt_level": "N3",
        })

    n3_tagged_total = sum(1 for v in vocab_entries if v["jlpt_level"] == "N3")
    stats = {
        "total_vocab": len(vocab_entries),
        "jmdict_base_count": len(vocab_entries) - added_from_n3_csv,
        "added_from_n3_csv": added_from_n3_csv,
        "jlpt_n3_tagged": n3_tagged_total,
    }
    return vocab_entries, stats


def parse_kanjivg_svgs(kanjivg_zip_path: Path) -> dict[str, list[str]]:
    svg_map: dict[str, list[str]] = {}
    hex_re = re.compile(r"([0-9a-fA-F]{4,6})\.svg$")

    with zipfile.ZipFile(kanjivg_zip_path, "r") as zf:
        for name in zf.namelist():
            m = hex_re.search(name)
            if not m:
                continue
            code_hex = m.group(1)
            codepoint = int(code_hex, 16)
            literal = chr(codepoint)
            raw_svg = zf.read(name)
            root = etree.fromstring(raw_svg, parser=SAFE_XML_PARSER)

            paths: list[str] = []
            # Locate <g id="kvg:StrokePaths_..."> and collect all descendant <path d="..."/>
            stroke_group = None
            for g in root.iter():
                if etree.QName(g).localname == "g":
                    gid = g.get("id", "")
                    if gid.startswith("kvg:StrokePaths_"):
                        stroke_group = g
                        break

            search_root = stroke_group if stroke_group is not None else root
            for el in search_root.iter():
                if etree.QName(el).localname == "path":
                    d_attr = el.get("d")
                    if d_attr:
                        paths.append(d_attr.strip())

            if paths:
                svg_map[literal] = paths

    return svg_map


def _format_han_viet(raw_hv: str) -> str:
    tokens = [t.strip() for t in raw_hv.split() if t.strip()]
    seen: list[str] = []
    for tok in tokens:
        titled = tok.capitalize()
        if titled not in seen:
            seen.append(titled)
    return ", ".join(seen)


def build_kanji_merged(
    kanjidic2_zip_path: Path,
    kanjidic_vn_zip_path: Path,
    kanjivg_zip_path: Path,
    n3_kanjis: set[str],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    with zipfile.ZipFile(kanjidic2_zip_path, "r") as zf:
        json_names = [n for n in zf.namelist() if n.endswith(".json")]
        k2_data = json.loads(zf.read(json_names[0]).decode("utf-8"))

    # Parse Yomitan kanji_bank_*.json files from KANJIDIC_vietnamese.zip
    vn_map: dict[str, dict[str, Any]] = {}
    with zipfile.ZipFile(kanjidic_vn_zip_path, "r") as zf:
        for name in sorted(zf.namelist()):
            if not name.startswith("kanji_bank_") or not name.endswith(".json"):
                continue
            bank = json.loads(zf.read(name).decode("utf-8"))
            for row in bank:
                if not isinstance(row, list) or len(row) < 6:
                    continue
                literal = row[0]
                hv_raw = str(row[1] or "")
                meanings_vi = [str(m).strip() for m in (row[4] or []) if str(m).strip()]
                stats = row[5] if isinstance(row[5], dict) else {}
                vn_map[literal] = {
                    "han_viet": _format_han_viet(hv_raw),
                    "meanings_vi": meanings_vi,
                    "radical": str(stats.get("Radical", "")).strip(),
                    "strokes": stats.get("Strokes"),
                }

    svg_map = parse_kanjivg_svgs(kanjivg_zip_path)

    merged: list[dict[str, Any]] = []
    with_vn = 0
    with_svg = 0
    jlpt_n3_count = 0

    for char in k2_data.get("characters", []):
        literal = char.get("literal", "")
        if not literal:
            continue

        misc = char.get("misc", {})
        stroke_counts = misc.get("strokeCounts") or []
        stroke_count = int(stroke_counts[0]) if stroke_counts else 0
        grade = misc.get("grade")
        old_jlpt = misc.get("jlptLevel")

        if old_jlpt == 4:
            jlpt_level = "N5"
        elif old_jlpt == 3:
            jlpt_level = "N4"
        elif old_jlpt == 2:
            jlpt_level = "N3" if literal in n3_kanjis else "N2"
        elif old_jlpt == 1:
            jlpt_level = "N1"
        else:
            jlpt_level = "N3" if (literal in n3_kanjis and grade is not None and grade <= 6) else ""

        if jlpt_level == "N3":
            jlpt_n3_count += 1

        onyomi: list[str] = []
        kunyomi: list[str] = []
        vietnam_fallback: list[str] = []
        meanings_en: list[str] = []

        rm = char.get("readingMeaning") or {}
        for group in rm.get("groups", []):
            for r in group.get("readings", []):
                rtype = r.get("type")
                val = (r.get("value") or "").strip()
                if not val:
                    continue
                if rtype == "ja_on" and val not in onyomi:
                    onyomi.append(val)
                elif rtype == "ja_kun" and val not in kunyomi:
                    kunyomi.append(val)
                elif rtype == "vietnam" and val not in vietnam_fallback:
                    vietnam_fallback.append(val)
            for m in group.get("meanings", []):
                if m.get("lang", "en") == "en":
                    val = (m.get("value") or "").strip()
                    if val and val not in meanings_en:
                        meanings_en.append(val)

        vn = vn_map.get(literal)
        han_viet = vn["han_viet"] if vn and vn["han_viet"] else ", ".join(vietnam_fallback)
        han_viet_ascii = strip_vi_accents(han_viet)
        meaning_vi = "; ".join(vn["meanings_vi"]) if vn and vn["meanings_vi"] else ""
        if vn and (han_viet or meaning_vi):
            with_vn += 1

        radical = vn["radical"] if vn and vn["radical"] else ""
        if not radical:
            rads = char.get("radicals", [])
            if rads:
                radical = f"Bộ {rads[0].get('value', '')}"

        if stroke_count == 0 and vn and vn.get("strokes"):
            try:
                stroke_count = int(vn["strokes"])
            except (TypeError, ValueError):
                pass

        svg_paths = svg_map.get(literal, [])
        if svg_paths:
            with_svg += 1

        merged.append({
            "literal": literal,
            "han_viet": han_viet,
            "han_viet_ascii": han_viet_ascii,
            "onyomi": onyomi,
            "kunyomi": kunyomi,
            "radical": radical,
            "stroke_count": stroke_count,
            "jlpt_level": jlpt_level,
            "meaning_vi": meaning_vi,
            "meaning_en": "; ".join(meanings_en),
            "svg_paths": svg_paths,
        })

    stats = {
        "total_kanji": len(merged),
        "with_vietnamese": with_vn,
        "with_svg_paths": with_svg,
        "jlpt_n3_kanji": jlpt_n3_count,
    }
    return merged, stats


def build_grammar_bank() -> list[dict[str, Any]]:
    validated: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in N3_GRAMMAR_PATTERNS:
        pat = item["pattern_ja"].strip()
        if not pat or pat in seen:
            continue
        seen.add(pat)
        examples = item.get("examples", [])
        if len(examples) < 2:
            raise ValueError(f"Grammar pattern {pat} has fewer than 2 examples")
        validated.append({
            "pattern_ja": pat,
            "reading_kana": item["reading_kana"].strip(),
            "meaning_vi": item["meaning_vi"].strip(),
            "formation_rule": item["formation_rule"].strip(),
            "explanation_vi": item["explanation_vi"].strip(),
            "examples": [{"ja": ex["ja"].strip(), "vi": ex["vi"].strip()} for ex in examples],
            "jlpt_level": "N3",
        })
    return validated


def _decode_mp3_bytes_to_segment(mp3_bytes: bytes) -> AudioSegment:
    """Decode MP3 bytes via ffmpeg.exe directly (avoids ffprobe dependency in pydub)."""
    proc = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "mp3",
            "-i",
            "pipe:0",
            "-f",
            "wav",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "24000",
            "-ac",
            "1",
            "pipe:1",
        ],
        input=mp3_bytes,
        capture_output=True,
        check=True,
    )
    return AudioSegment.from_wav(io.BytesIO(proc.stdout))


def _probe_mp3_duration_sec(mp3_path: Path) -> float:
    seg = _decode_mp3_bytes_to_segment(mp3_path.read_bytes())
    return round(len(seg) / 1000.0, 2)


async def _synthesize_turn_bytes(text: str, voice: str, max_retries: int = 4) -> bytes:
    last_err: Exception | None = None
    for attempt in range(max_retries):
        try:
            comm = edge_tts.Communicate(text, voice)
            buf = bytearray()
            async for chunk in comm.stream():
                if chunk.get("type") == "audio":
                    buf.extend(chunk["data"])
            if not buf:
                raise RuntimeError("Empty audio buffer returned by edge-tts")
            return bytes(buf)
        except Exception as exc:
            last_err = exc
            if attempt < max_retries - 1:
                await asyncio.sleep(1.2 * (2 ** attempt))
    raise RuntimeError(f"edge-tts failed for '{text[:30]}': {last_err}")


async def synthesize_one_question(q: dict[str, Any], force_tts: bool = False) -> dict[str, Any]:
    TTS_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    out_mp3 = TTS_AUDIO_DIR / q["audio_filename"]

    if out_mp3.exists() and out_mp3.stat().st_size > 1000 and not force_tts:
        duration_sec = _probe_mp3_duration_sec(out_mp3)
    else:
        combined = AudioSegment.silent(duration=250, frame_rate=24000)
        for role, text, pause_ms in q["turns"]:
            voice = VOICE_MAP.get(role, "ja-JP-NanamiNeural")
            mp3_bytes = await _synthesize_turn_bytes(text, voice)
            seg = _decode_mp3_bytes_to_segment(mp3_bytes)
            combined += seg
            if pause_ms > 0:
                combined += AudioSegment.silent(duration=pause_ms, frame_rate=24000)
        combined.export(str(out_mp3), format="mp3", bitrate="128k")
        duration_sec = round(len(combined) / 1000.0, 2)

    exported = dict(q)
    exported.pop("turns", None)
    exported["audio_duration_sec"] = duration_sec
    return exported


async def build_tts_choukai_mocks(force_tts: bool = False) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    sem = asyncio.Semaphore(3)

    async def _worker(q: dict[str, Any]) -> dict[str, Any]:
        async with sem:
            return await synthesize_one_question(q, force_tts=force_tts)

    results = await asyncio.gather(*[_worker(q) for q in CHOUKAI_MOCKS])

    exams_map: dict[str, dict[str, Any]] = {}
    for item in results:
        title = item["exam_title"]
        if title not in exams_map:
            exams_map[title] = {
                "exam_title": title,
                "exam_type": "section_pack",
                "is_official_format": True,
                "section_code": "choukai",
                "time_limit_sec": 2400,
                "description": f"Full-format JLPT N3 Choukai Mock Listening Test ({title}) synthesized via edge-tts.",
                "questions": [],
            }
        exams_map[title]["questions"].append(item)

    exams_list = list(exams_map.values())
    total_dur = round(sum(q["audio_duration_sec"] for q in results), 2)
    stats = {
        "total_mocks": len(exams_list),
        "total_questions": len(results),
        "total_audio_files": len(results),
        "total_audio_duration_sec": total_dur,
        "mondai_counts": {
            f"mondai_{m}": sum(1 for q in results if q["mondai_number"] == m)
            for m in range(1, 6)
        },
        "hide_option_text_m4_m5_verified": all(
            q["hide_option_text_in_exam"] is True and len(q["options"]) == 3
            for q in results
            if q["mondai_number"] in (4, 5)
        ),
    }
    return exams_list, stats


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def run_pipeline(refresh_web: bool = False, force_tts: bool = False) -> dict[str, Any]:
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    RAW_WEB_DIR.mkdir(parents=True, exist_ok=True)
    TTS_AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/5] Downloading & caching open datasets in data/raw_web/...")
    raw_meta = fetch_all_raw_datasets(refresh=refresh_web)

    print("[2/5] Parsing open-anki n3.csv & JMdict Common JSON...")
    n3_rows, n3_exact, n3_exprs, n3_kanjis = load_n3_csv(RAW_WEB_DIR / "n3.csv")
    vocab_entries, vocab_stats = build_jmdict_vocab(
        RAW_WEB_DIR / "jmdict-eng-common.json.zip",
        n3_rows,
        n3_exact,
        n3_exprs,
    )
    write_json(STAGING_DIR / "jmdict_vocab.json", vocab_entries)

    print("[3/5] Merging KANJIDIC2 EN + KANJIDIC Vietnamese + KanjiVG SVG paths...")
    kanji_entries, kanji_stats = build_kanji_merged(
        RAW_WEB_DIR / "kanjidic2-en.json.zip",
        RAW_WEB_DIR / "KANJIDIC_vietnamese.zip",
        RAW_WEB_DIR / "kanjivg-stripped.zip",
        n3_kanjis,
    )
    write_json(STAGING_DIR / "kanji_merged.json", kanji_entries)

    print("[4/5] Exporting curated Vietnamese N3 grammar bank...")
    grammar_entries = build_grammar_bank()
    write_json(STAGING_DIR / "grammar_n3_web.json", grammar_entries)

    print("[5/5] Synthesizing 2 JLPT N3 Choukai Mock Listening Sets via edge-tts + pydub...")
    choukai_mocks, tts_stats = asyncio.run(build_tts_choukai_mocks(force_tts=force_tts))
    write_json(STAGING_DIR / "tts_choukai_mocks.json", choukai_mocks)

    manifest = {
        "worker": "web_researcher",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_downloads": raw_meta,
        "outputs": {
            "jmdict_vocab.json": vocab_stats,
            "kanji_merged.json": kanji_stats,
            "grammar_n3_web.json": {
                "total_grammar_points": len(grammar_entries),
                "all_have_2_examples": all(len(g["examples"]) >= 2 for g in grammar_entries),
            },
            "tts_choukai_mocks.json": tts_stats,
        },
    }
    write_json(STAGING_DIR / "manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Run N3 web dataset & TTS Choukai pipeline.")
    parser.add_argument("--refresh-web", action="store_true", help="Re-download cached raw datasets.")
    parser.add_argument("--force-tts", action="store_true", help="Re-synthesize all TTS MP3 files.")
    args = parser.parse_args()

    manifest = run_pipeline(refresh_web=args.refresh_web, force_tts=args.force_tts)
    print(json.dumps(manifest["outputs"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
