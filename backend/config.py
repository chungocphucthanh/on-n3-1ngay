"""Application configuration and external path allowlists."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = PROJECT_ROOT / "data"
DB_PATH: Path = DATA_DIR / "n3_exam_hub.db"
PROCESSED_AUDIO_DIR: Path = DATA_DIR / "processed_audio"
PROCESSED_IMAGES_DIR: Path = DATA_DIR / "processed_media" / "images"
TMP_AUDIO_DIR: Path = DATA_DIR / "tmp_audio"
FRONTEND_DIST_DIR: Path = PROJECT_ROOT / "frontend" / "dist"

# Read-only allowlisted external media roots
ANKI_AUDIO_DIR: Path = Path(
    r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\anki\anki_audio_temp"
)
RIKI_DIR: Path = Path(
    r"C:\Users\THANH\Documents\Study\02_TiengNhat_JLPT\JLPT_N3\riki"
)

MEDIA_BUCKETS: dict[str, Path] = {
    "audio": PROCESSED_AUDIO_DIR,
    "images": PROCESSED_IMAGES_DIR,
    "anki": ANKI_AUDIO_DIR,
    "riki": RIKI_DIR,
}

ALLOWED_CORS_ORIGINS: list[str] = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:8000",
]

FFMPEG_FALLBACK_PATH: Path = Path(
    r"D:\ffmpeg-2025-12-31-git-38e89fe502-full_build\bin\ffmpeg.exe"
)


def resolve_ffmpeg() -> Optional[str]:
    """Return the path to ffmpeg from PATH or the known local build, else None."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    if FFMPEG_FALLBACK_PATH.is_file():
        return str(FFMPEG_FALLBACK_PATH)
    return None
