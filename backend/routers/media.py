"""Media streaming router supporting strict allowlists and HTTP 206 Range requests."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Header
from fastapi.responses import Response, StreamingResponse

from backend.services.media import (
    guess_media_type,
    iter_file_range,
    parse_range_header,
    resolve_media_path,
)

router = APIRouter(prefix="/media", tags=["media"])


@router.get("/{bucket}/{filepath:path}")
def stream_media(
    bucket: str,
    filepath: str,
    range_header: Optional[str] = Header(default=None, alias="Range"),
) -> Response:
    target = resolve_media_path(bucket, filepath)
    file_size = target.stat().st_size
    media_type = guess_media_type(target)

    if range_header:
        start, end = parse_range_header(range_header, file_size)
        content_length = end - start + 1
        headers = {
            "Accept-Ranges": "bytes",
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Content-Length": str(content_length),
        }
        return StreamingResponse(
            iter_file_range(target, start, end),
            status_code=206,
            media_type=media_type,
            headers=headers,
        )

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(file_size),
    }
    return StreamingResponse(
        iter_file_range(target, 0, max(0, file_size - 1)) if file_size > 0 else iter(()),
        status_code=200,
        media_type=media_type,
        headers=headers,
    )
