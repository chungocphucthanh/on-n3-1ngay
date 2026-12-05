"""Portable media path resolution and Japanese TTS fallback for Streamlit Cloud & local."""

from __future__ import annotations

import html
import io
import json
import os
from pathlib import Path
from typing import Optional

import streamlit as st

from streamlit_ui.db import DATA_DIR, PROCESSED_AUDIO_DIR, PROCESSED_IMAGES_DIR


def resolve_repo_media(stored_path: Optional[str], kind: str) -> Optional[Path]:
    """Resolve a DB media path to an existing file without hardcoded OS paths."""
    if not stored_path:
        return None
    norm = str(stored_path).strip().replace("\\", "/")
    if not norm:
        return None

    if kind == "audio":
        bucket_root = PROCESSED_AUDIO_DIR
        prefixes = ("/media/audio/", "media/audio/", "data/processed_audio/")
    elif kind == "images":
        bucket_root = PROCESSED_IMAGES_DIR
        prefixes = ("/media/images/", "media/images/", "data/processed_media/images/")
    elif kind == "anki":
        env_dir = os.environ.get("ANKI_AUDIO_DIR", "").strip()
        bucket_root = Path(env_dir) if env_dir else (DATA_DIR / "anki_audio")
        prefixes = ("/media/anki/", "media/anki/")
    else:
        return None

    rel = norm
    for pref in prefixes:
        if rel.startswith(pref):
            rel = rel[len(pref) :]
            break
    rel = rel.lstrip("/")
    if not rel:
        return None

    try:
        root_resolved = bucket_root.resolve()
        target = (root_resolved / rel).resolve()
        if not target.is_relative_to(root_resolved):
            return None
        if target.is_file():
            return target
    except OSError:
        return None
    return None


@st.cache_data(max_entries=256, show_spinner=False)
def synthesize_japanese_mp3(text: str) -> Optional[bytes]:
    """Generate cached Japanese MP3 audio bytes via gTTS (works on Streamlit Cloud)."""
    clean = (text or "").strip()
    if not clean:
        return None
    try:
        from gtts import gTTS

        buf = io.BytesIO()
        tts = gTTS(text=clean, lang="ja", slow=False)
        tts.write_to_fp(buf)
        return buf.getvalue()
    except Exception:
        return None


def render_web_speech_button(text: str, label: str = "🔊 Đọc (Trình duyệt)") -> None:
    """Render a zero-latency Japanese Web Speech API button (works offline & on Cloud)."""
    clean = (text or "").strip()
    if not clean:
        return
    js_text = json.dumps(clean)
    safe_label = html.escape(label)
    snippet = f"""
    <div style="margin:0;padding:0;display:flex;align-items:center;">
      <button type="button"
        onclick='(function(){{
          try {{
            if (!("speechSynthesis" in window)) return;
            window.speechSynthesis.cancel();
            var u = new SpeechSynthesisUtterance({js_text});
            u.lang = "ja-JP";
            u.rate = 0.92;
            var voices = window.speechSynthesis.getVoices() || [];
            var jp = voices.find(function(v){{ return v.lang && v.lang.toLowerCase().indexOf("ja") === 0; }});
            if (jp) u.voice = jp;
            window.speechSynthesis.speak(u);
          }} catch (e) {{}}
        }})()'
        style="background:#eff6ff;color:#1565c0;border:1px solid #bfdbfe;border-radius:10px;
               padding:6px 14px;font-family:Inter,sans-serif;font-size:13px;font-weight:600;
               cursor:pointer;display:inline-flex;align-items:center;gap:6px;transition:all .15s;"
        onmouseover="this.style.background='#dbeafe'"
        onmouseout="this.style.background='#eff6ff'">
        {safe_label}
      </button>
    </div>
    """
    if hasattr(st, "iframe"):
        st.iframe(snippet, height=42)
    else:
        import streamlit.components.v1 as components

        components.html(snippet, height=42)


def render_vocab_pronunciation(
    word_ja: str,
    reading_kana: str = "",
    audio_path: Optional[str] = None,
    key_prefix: str = "tts",
) -> None:
    """Play local vocab MP3 if available, otherwise provide cached gTTS MP3 + browser voice."""
    local_mp3 = resolve_repo_media(audio_path, "anki")
    if local_mp3 is not None:
        st.audio(str(local_mp3), format="audio/mp3")
        return

    spoken_text = (reading_kana or word_ja or "").strip()
    if not spoken_text:
        return

    state_key = f"tts_active_{key_prefix}"
    c1, c2 = st.columns([1.2, 1.3], gap="small")
    with c1:
        if st.button("🔊 Tạo audio MP3 (JP)", key=f"btn_{state_key}", width="stretch"):
            st.session_state[state_key] = spoken_text
    with c2:
        render_web_speech_button(spoken_text, label="🗣️ Đọc nhanh (JA)")

    if st.session_state.get(state_key) == spoken_text:
        mp3_bytes = synthesize_japanese_mp3(spoken_text)
        if mp3_bytes:
            st.audio(mp3_bytes, format="audio/mp3")
        else:
            st.caption("Không thể kết nối gTTS lúc này — hãy dùng nút Đọc nhanh (JA) bên cạnh.")
