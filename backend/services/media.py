"""Secure media resolution and HTTP 206 Partial Content Range streaming."""

from __future__ import annotations

import mimetypes
import re
from pathlib import Path
from typing import Iterator, Optional, Tuple

from fastapi import HTTPException

from backend.config import MEDIA_BUCKETS

_RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")
_CHUNK_SIZE = 64 * 1024


def resolve_media_path(bucket: str, filepath: str) -> Path:
    """Resolve a media filepath within an allowlisted bucket, preventing traversal."""
    root = MEDIA_BUCKETS.get(bucket)
    if root is None:
        raise HTTPException(status_code=404, detail=f"Unknown media bucket: {bucket}")

    clean_rel = filepath.lstrip("/\\")
    if not clean_rel:
        raise HTTPException(status_code=404, detail="Empty media path")

    root_resolved = root.resolve()
    try:
        target = (root_resolved / clean_rel).resolve()
    except OSError as exc:
        raise HTTPException(status_code=400, detail="Invalid media path") from exc

    if not target.is_relative_to(root_resolved):
        raise HTTPException(status_code=403, detail="Path traversal forbidden")

    if not target.is_file():
        raise HTTPException(status_code=404, detail="Media file not found")

    return target


def guess_media_type(path: Path) -> str:
    """Return an accurate MIME type for audio, image, and PDF/text assets."""
    ext = path.suffix.lower()
    overrides = {
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
        ".ogg": "audio/ogg",
        ".m4a": "audio/mp4",
        ".webm": "audio/webm",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
        ".pdf": "application/pdf",
    }
    if ext in overrides:
        return overrides[ext]
    guessed, _ = mimetypes.guess_type(str(path))
    return guessed or "application/octet-stream"


def parse_range_header(range_header: str, file_size: int) -> Tuple[int, int]:
    """Parse HTTP Range header into inclusive (start, end) byte offsets."""
    if file_size <= 0:
        raise HTTPException(
            status_code=416,
            detail="Requested range not satisfiable",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    match = _RANGE_RE.match(range_header.strip())
    if not match:
        raise HTTPException(
            status_code=416,
            detail="Malformed Range header",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    start_str, end_str = match.group(1), match.group(2)
    if not start_str and not end_str:
        raise HTTPException(
            status_code=416,
            detail="Empty byte range",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    if not start_str:
        # Suffix byte range: bytes=-N
        suffix_len = int(end_str)
        if suffix_len <= 0:
            raise HTTPException(
                status_code=416,
                detail="Invalid suffix range",
                headers={"Content-Range": f"bytes */{file_size}"},
            )
        start = max(0, file_size - suffix_len)
        end = file_size - 1
    else:
        start = int(start_str)
        end = int(end_str) if end_str else file_size - 1
        if end >= file_size:
            end = file_size - 1
        if start >= file_size or start > end:
            raise HTTPException(
                status_code=416,
                detail="Requested range not satisfiable",
                headers={"Content-Range": f"bytes */{file_size}"},
            )

    return start, end


def iter_file_range(path: Path, start: int, end: int) -> Iterator[bytes]:
    """Stream bytes [start..end] inclusive from disk in chunks."""
    remaining = end - start + 1
    with path.open("rb") as f:
        f.seek(start)
        while remaining > 0:
            chunk = f.read(min(_CHUNK_SIZE, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


def format_media_url(stored_path: Optional[str], default_bucket: str) -> Optional[str]:
    """Normalize stored DB media paths to /media/{bucket}/... without double prefixing."""
    if not stored_path:
        return None
    p = stored_path.strip().replace("\\", "/")
    if not p:
        return None
    if p.startswith("/media/"):
        return p
    if p.startswith("media/"):
        return "/" + p
    return f"/media/{default_bucket}/{p.lstrip('/')}"
