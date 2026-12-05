"""Read-only scanner for local JLPT N3 study materials.

Never modifies, moves, renames, or deletes any file in user directories.
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path
import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = PROJECT_ROOT / "data" / "local_inventory.json"

SEARCH_ROOTS = [
    Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3"),
    Path(r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\anki"),
    Path(r"C:\Users\THANH\Downloads"),
]

KEYWORDS = (
    "n3", "jlpt", "mazii", "anki", "kanji", "goi", "bunpou", "dokkai",
    "choukai", "mimi", "doriru", "shinkanzen", "soumatome", "de thi",
    "dethi", "từ vựng", "ngữ pháp", "đề", "phó từ", "từ láy", "kanji",
)

RELEVANT_EXTS = {".pdf", ".csv", ".tsv", ".apkg", ".docx", ".xlsx", ".json", ".txt", ".zip", ".mp3", ".wav", ".m4a", ".png"}


def classify_pdf(path: Path) -> tuple[str, int]:
    try:
        doc = pymupdf.open(path)
        pages = len(doc)
        sample_chars = sum(len(doc[i].get_text("text").strip()) for i in range(min(5, pages)))
        doc.close()
        return ("pdf_text" if sample_chars > 120 else "pdf_scan", pages)
    except Exception:
        return ("pdf_error", 0)


def count_csv_rows(path: Path) -> int:
    try:
        with open(path, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
            return sum(1 for _ in csv.reader(f))
    except Exception:
        return 0


def main() -> None:
    items = []
    audio_dirs: dict[str, dict] = {}
    seen_paths: set[str] = set()

    for root in SEARCH_ROOTS:
        if not root.exists():
            continue
        is_downloads = root.name.lower() == "downloads"
        for dirpath, dirnames, filenames in os.walk(root):
            # Skip unrelated deep folders in Downloads
            if is_downloads:
                rel_parts = Path(dirpath).relative_to(root).parts
                if len(rel_parts) > 2:
                    dirnames[:] = []
                    continue
                if any(skip in dirpath.lower() for skip in ("yt-dlp", "node_modules", ".git", "lazerexport")):
                    dirnames[:] = []
                    continue

            for fname in filenames:
                fpath = Path(dirpath) / fname
                ext = fpath.suffix.lower()
                if ext not in RELEVANT_EXTS:
                    continue
                full_str = str(fpath)
                if full_str in seen_paths:
                    continue
                if is_downloads:
                    low = fname.lower()
                    if not any(kw in low for kw in KEYWORDS):
                        continue
                    # Skip N2-only files in Downloads
                    if ("n2" in low and "n3" not in low) and "cận n2" not in low:
                        continue
                    if ext in (".msi", ".exe"):
                        continue

                seen_paths.add(full_str)
                if ext in (".mp3", ".wav", ".m4a"):
                    bucket = audio_dirs.setdefault(dirpath, {"dir": dirpath, "count": 0, "size_mb": 0.0, "samples": []})
                    bucket["count"] += 1
                    bucket["size_mb"] = round(bucket["size_mb"] + fpath.stat().st_size / (1024 * 1024), 2)
                    if len(bucket["samples"]) < 5:
                        bucket["samples"].append(fname)
                    continue

                entry: dict = {
                    "path": full_str,
                    "name": fname,
                    "ext": ext,
                    "size_mb": round(fpath.stat().st_size / (1024 * 1024), 3),
                }
                if ext == ".pdf":
                    kind, pages = classify_pdf(fpath)
                    entry["kind"] = kind
                    entry["pages"] = pages
                elif ext in (".csv", ".tsv"):
                    entry["kind"] = "csv_vocab"
                    entry["rows"] = count_csv_rows(fpath)
                elif ext == ".docx":
                    entry["kind"] = "docx"
                elif ext == ".xlsx":
                    entry["kind"] = "xlsx"
                elif ext in (".txt", ".zip"):
                    entry["kind"] = f"{ext.lstrip('.')}_deck"
                else:
                    entry["kind"] = ext.lstrip(".")
                items.append(entry)

    payload = {
        "roots_scanned": [str(r) for r in SEARCH_ROOTS],
        "non_audio_files_count": len(items),
        "audio_directories_count": len(audio_dirs),
        "total_audio_files": sum(d["count"] for d in audio_dirs.values()),
        "files": sorted(items, key=lambda x: (x["kind"], x["path"])),
        "audio_directories": sorted(audio_dirs.values(), key=lambda x: x["dir"]),
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_PATH}: {len(items)} files, {payload['total_audio_files']} audio clips across {len(audio_dirs)} dirs.")


if __name__ == "__main__":
    main()
