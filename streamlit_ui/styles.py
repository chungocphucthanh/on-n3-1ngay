"""Mazii-inspired global CSS theme and safe Japanese HTML rendering helpers."""

from __future__ import annotations

import html
import re
import streamlit as st

_SAFE_TAG_RE = re.compile(r"</?(u|ruby|rt|b|strong|mark|br)\s*/?>", re.IGNORECASE)


def render_safe_jp_html(raw: str) -> str:
    """Safely render Japanese stems/passages preserving <u>, <ruby>, <rt>, <b>, <mark>, <br>."""
    if not raw:
        return ""
    tokens: list[str] = []
    pos = 0
    for m in _SAFE_TAG_RE.finditer(raw):
        if m.start() > pos:
            tokens.append(html.escape(raw[pos : m.start()]))
        tag_text = m.group(0).lower()
        tag_name = m.group(1).lower()
        if tag_name == "br":
            tokens.append("<br/>")
        elif tag_text.startswith("</"):
            tokens.append(f"</{tag_name}>")
        else:
            if tag_name == "u":
                tokens.append('<u class="mz-u">')
            elif tag_name == "mark":
                tokens.append('<mark class="mz-mark">')
            else:
                tokens.append(f"<{tag_name}>")
        pos = m.end()
    if pos < len(raw):
        tokens.append(html.escape(raw[pos:]))
    return "".join(tokens).replace("\n", "<br/>")


def render_html(markup: str) -> None:
    """Render HTML cleanly via st.markdown without CommonMark 4-space code-block glitches."""
    compact = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


def inject_mazii_css() -> None:
    """Inject cohesive Mazii N3 design system CSS."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Noto+Sans+JP:wght@400;500;600;700&display=swap');

        :root {
            --mz-blue: #1565c0;
            --mz-blue-bright: #1d6ae5;
            --mz-blue-dark: #0c449a;
            --mz-bg: #eef2f6;
            --mz-card: #ffffff;
            --mz-border: #e2e8f0;
            --mz-text: #1e293b;
            --mz-muted: #64748b;
        }

        html, body, [class*="css"], .stApp {
            font-family: 'Inter', 'Noto Sans JP', -apple-system, BlinkMacSystemFont, sans-serif !important;
            color: var(--mz-text);
        }

        .stApp {
            background-color: var(--mz-bg) !important;
        }

        /* Clean up default Streamlit chrome while keeping sidebar toggle usable */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        [data-testid="stDeployButton"],
        [data-testid="stAppDeployButton"],
        .stAppDeployButton,
        [data-testid="stMainMenu"] {
            display: none !important;
        }
        header[data-testid="stHeader"] {
            background: transparent !important;
            pointer-events: none !important;
        }
        header[data-testid="stHeader"] button,
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapseButton"],
        [data-testid="stExpandSidebarButton"] {
            pointer-events: auto !important;
        }

        html {
            scroll-padding-top: 4.5rem !important;
        }

        /* Main content padding cleanly below 60px stHeader */
        .block-container {
            padding-top: 4.3rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1320px !important;
        }

        /* ================= ROYAL-BLUE MAZII SIDEBAR ================= */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #1672d9 0%, #0c449a 100%) !important;
            border-right: none !important;
            box-shadow: 4px 0 18px rgba(12, 68, 154, 0.14);
        }
        section[data-testid="stSidebar"] > div {
            padding-top: 1.1rem !important;
        }
        section[data-testid="stSidebar"] * {
            color: #ffffff;
        }

        /* Mazii brand block */
        .mz-brand {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 6px 8px 18px 8px;
            margin-bottom: 10px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.18);
        }
        .mz-logo-text {
            font-size: 27px;
            font-weight: 800;
            letter-spacing: -0.5px;
            color: #ffffff !important;
            line-height: 1;
            display: inline-flex;
            align-items: center;
            gap: 2px;
        }
        .mz-logo-a {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 30px;
            height: 30px;
            border-radius: 9px;
            background: linear-gradient(135deg, #fbbf24 0%, #f97316 100%);
            color: #ffffff !important;
            font-family: 'Noto Sans JP', sans-serif;
            font-size: 19px;
            font-weight: 700;
            margin: 0 1px;
            box-shadow: 0 3px 8px rgba(0, 0, 0, 0.18);
        }
        .mz-n3-pill {
            background: rgba(255, 255, 255, 0.22);
            border: 1px solid rgba(255, 255, 255, 0.35);
            color: #ffffff !important;
            font-size: 11px;
            font-weight: 800;
            padding: 3px 8px;
            border-radius: 999px;
            letter-spacing: 0.5px;
        }

        /* Sidebar Navigation Buttons */
        section[data-testid="stSidebar"] .stButton > button {
            width: 100% !important;
            justify-content: flex-start !important;
            text-align: left !important;
            border-radius: 11px !important;
            padding: 0.62rem 0.95rem !important;
            font-size: 0.94rem !important;
            font-weight: 600 !important;
            margin-bottom: 2px !important;
            transition: all 0.16s ease !important;
        }
        section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
            background: rgba(255, 255, 255, 0.06) !important;
            border: 1px solid transparent !important;
            color: rgba(255, 255, 255, 0.92) !important;
        }
        section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
            background: rgba(255, 255, 255, 0.18) !important;
            color: #ffffff !important;
        }
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background: #ffffff !important;
            border: 1px solid #ffffff !important;
            color: #1565c0 !important;
            box-shadow: 0 4px 12px rgba(8, 36, 90, 0.22) !important;
            font-weight: 700 !important;
        }
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] p,
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] span {
            color: #1565c0 !important;
            font-weight: 700 !important;
        }

        .mz-sidebar-stat {
            margin-top: 18px;
            padding: 12px 14px;
            border-radius: 12px;
            background: rgba(255, 255, 255, 0.12);
            border: 1px solid rgba(255, 255, 255, 0.2);
            font-size: 12px;
            line-height: 1.65;
        }

        /* ================= GLOBAL CARDS & HEADERS ================= */
        .mz-header {
            background: #ffffff;
            border: 1px solid var(--mz-border);
            border-radius: 14px;
            padding: 16px 22px;
            margin-bottom: 16px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 10px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        .mz-header-title {
            font-size: 20px;
            font-weight: 800;
            color: #0f172a;
            margin: 0;
        }
        .mz-header-sub {
            font-size: 13px;
            color: #64748b;
            margin: 2px 0 0 0;
        }

        .mz-card {
            background: #ffffff;
            border: 1px solid var(--mz-border);
            border-radius: 14px;
            padding: 18px 20px;
            margin-bottom: 14px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }

        /* Exam Picker Card */
        .mz-exam-card {
            background: #ffffff;
            border: 1px solid var(--mz-border);
            border-radius: 14px;
            padding: 16px 18px 12px 18px;
            margin-bottom: 8px;
            min-height: 148px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            transition: border-color 0.15s ease, box-shadow 0.15s ease;
        }
        .mz-exam-card:hover {
            border-color: #93c5fd;
            box-shadow: 0 6px 18px rgba(21, 101, 192, 0.08);
        }
        .mz-exam-title {
            font-size: 14.5px;
            font-weight: 700;
            color: #0f172a;
            line-height: 1.4;
            margin: 4px 0 6px 0;
        }
        .mz-exam-meta {
            font-size: 12.5px;
            color: #64748b;
            margin-bottom: 8px;
        }
        .mz-badge-row {
            display: flex;
            flex-wrap: wrap;
            gap: 5px;
        }
        .mz-badge {
            display: inline-block;
            font-size: 11px;
            font-weight: 600;
            padding: 2px 8px;
            border-radius: 999px;
            background: #f1f5f9;
            color: #334155;
            border: 1px solid #e2e8f0;
        }
        .mz-badge-blue {
            background: #eff6ff;
            color: #1565c0;
            border-color: #bfdbfe;
        }
        .mz-badge-amber {
            background: #fffbeb;
            color: #b45309;
            border-color: #fde68a;
        }
        .mz-badge-green {
            background: #f0fdf4;
            color: #15803d;
            border-color: #bbf7d0;
        }
        .mz-badge-red {
            background: #fef2f2;
            color: #b91c1c;
            border-color: #fecaca;
        }

        /* ================= LIVE EXAM UI ================= */
        .mz-section-banner {
            background: #ffffff;
            border: 1px solid var(--mz-border);
            border-left: 4px solid var(--mz-blue-bright);
            border-radius: 14px;
            padding: 14px 18px;
            margin-bottom: 14px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .mz-section-ja {
            font-family: 'Noto Sans JP', sans-serif;
            font-size: 18px;
            font-weight: 700;
            color: #1565c0;
        }
        .mz-mondai-bar {
            background: #f8fafc;
            border: 1px solid #dbe4f0;
            border-radius: 12px;
            padding: 11px 16px;
            margin: 18px 0 12px 0;
        }
        .mz-mondai-ja {
            font-family: 'Noto Sans JP', sans-serif;
            font-size: 15px;
            font-weight: 700;
            color: #0f172a;
        }
        .mz-mondai-vi {
            font-size: 12.5px;
            color: #475569;
            margin-top: 2px;
        }
        .mz-passage {
            background: #fdfefe;
            border: 1px solid #cbd5e1;
            border-left: 4px solid #3b82f6;
            border-radius: 12px;
            padding: 16px 20px;
            margin: 10px 0 14px 0;
            font-family: 'Noto Sans JP', 'Inter', sans-serif;
            font-size: 15.5px;
            line-height: 1.95;
            color: #0f172a;
        }
        .mz-q-header {
            display: flex;
            align-items: flex-start;
            gap: 10px;
            margin-bottom: 6px;
        }
        .mz-q-num {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 28px;
            height: 28px;
            border-radius: 8px;
            background: #eff6ff;
            color: #1565c0;
            font-weight: 800;
            font-size: 13px;
            border: 1px solid #bfdbfe;
            flex-shrink: 0;
        }
        .mz-q-stem {
            font-family: 'Noto Sans JP', 'Inter', sans-serif;
            font-size: 16px;
            line-height: 1.75;
            color: #0f172a;
            font-weight: 500;
        }
        u.mz-u {
            text-decoration: underline !important;
            text-underline-offset: 5px !important;
            text-decoration-thickness: 2px !important;
            text-decoration-color: #1565c0 !important;
            font-weight: 700;
        }
        mark.mz-mark {
            background: #fef08a;
            color: #0f172a;
            padding: 1px 4px;
            border-radius: 4px;
        }
        .mz-star-row {
            display: flex;
            align-items: center;
            gap: 8px;
            margin: 8px 0 6px 38px;
            flex-wrap: wrap;
        }
        .mz-star-slot {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-width: 58px;
            height: 30px;
            border-radius: 8px;
            border: 1.5px dashed #94a3b8;
            background: #f8fafc;
            color: #475569;
            font-size: 12.5px;
            font-weight: 700;
        }
        .mz-star-slot-target {
            border: 2px solid #f59e0b;
            background: #fffbeb;
            color: #b45309;
        }

        /* Right-side Question Status Map Grid */
        .mz-map-card {
            background: #ffffff;
            border: 1px solid var(--mz-border);
            border-radius: 14px;
            padding: 14px 14px 16px 14px;
            margin-bottom: 12px;
        }
        .mz-map-title {
            font-family: 'Noto Sans JP', sans-serif;
            font-size: 13.5px;
            font-weight: 700;
            color: #0f172a;
            margin-bottom: 10px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .mz-map-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 6px;
        }
        .mz-map-cell {
            height: 32px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 12px;
            font-weight: 700;
            border: 1px solid #e2e8f0;
            background: #f8fafc;
            color: #475569;
        }
        .mz-map-answered {
            background: #1d6ae5;
            border-color: #1565c0;
            color: #ffffff;
        }
        .mz-map-correct {
            background: #16a34a;
            border-color: #15803d;
            color: #ffffff;
        }
        .mz-map-wrong {
            background: #dc2626;
            border-color: #b91c1c;
            color: #ffffff;
        }

        /* ================= STUDY & FLASHCARD ================= */
        .mz-mastery-card {
            background: #ffffff;
            border: 1px solid var(--mz-border);
            border-radius: 12px;
            padding: 14px 16px;
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .mz-mastery-bar {
            width: 4px;
            height: 44px;
            border-radius: 99px;
            flex-shrink: 0;
        }
        .mz-mastery-label {
            font-size: 12.5px;
            color: #64748b;
            font-weight: 600;
        }
        .mz-mastery-val {
            font-size: 21px;
            font-weight: 800;
            color: #0f172a;
            line-height: 1.2;
        }

        .mz-deck-card {
            background: #ffffff;
            border: 1px solid var(--mz-border);
            border-radius: 13px;
            padding: 14px 16px 10px 16px;
            margin-bottom: 6px;
            min-height: 108px;
        }
        .mz-deck-title {
            font-size: 14.5px;
            font-weight: 700;
            color: #0f172a;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .mz-deck-sub {
            font-size: 12px;
            color: #64748b;
            margin-top: 4px;
        }

        /* Iconic Mazii Royal-Blue Patterned Border FlashCard */
        .mz-fc-frame {
            max-width: 470px;
            margin: 12px auto 14px auto;
            padding: 14px;
            border-radius: 22px;
            background-color: #1d6ae5;
            background-image:
                radial-gradient(rgba(255,255,255,0.22) 1.5px, transparent 1.5px),
                radial-gradient(rgba(255,255,255,0.14) 1.5px, #1d6ae5 1.5px);
            background-size: 18px 18px;
            background-position: 0 0, 9px 9px;
            box-shadow: 0 14px 32px rgba(21, 101, 192, 0.24);
        }
        .mz-fc-inner {
            background: #ffffff;
            border-radius: 14px;
            min-height: 330px;
            padding: 28px 26px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            position: relative;
        }
        .mz-fc-word {
            font-family: 'Noto Sans JP', sans-serif;
            font-size: 46px;
            font-weight: 700;
            color: #1d6ae5;
            line-height: 1.2;
            margin-bottom: 12px;
        }
        .mz-fc-hv {
            font-size: 13.5px;
            font-weight: 700;
            letter-spacing: 0.8px;
            color: #475569;
            margin-bottom: 6px;
        }
        .mz-fc-reading {
            font-family: 'Noto Sans JP', sans-serif;
            font-size: 18px;
            font-weight: 500;
            color: #334155;
            margin-bottom: 8px;
        }
        .mz-fc-meaning {
            font-size: 20px;
            font-weight: 700;
            color: #0f172a;
            line-height: 1.45;
            margin-bottom: 12px;
        }
        .mz-fc-example {
            width: 100%;
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 11px;
            padding: 12px 14px;
            text-align: left;
            font-size: 13.5px;
            line-height: 1.6;
        }
        .mz-fc-watermark {
            position: absolute;
            bottom: 10px;
            right: 12px;
            background: #eff6ff;
            color: #60a5fa;
            font-size: 10px;
            font-weight: 800;
            padding: 2px 7px;
            border-radius: 6px;
        }

        /* ================= KANJI DETAIL & SVG BOX ================= */
        .mz-kanji-box {
            position: relative;
            background: #f4f7fc;
            border: 1px solid #dbe4f0;
            border-radius: 16px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto;
        }
        .mz-kanji-counter {
            position: absolute;
            bottom: 8px;
            right: 10px;
            background: rgba(255, 255, 255, 0.92);
            color: #64748b;
            font-size: 11px;
            font-weight: 700;
            padding: 2px 7px;
            border-radius: 6px;
            border: 1px solid #e2e8f0;
        }
        .mz-kanji-big {
            font-family: 'Noto Sans JP', sans-serif;
            font-size: 56px;
            font-weight: 700;
            color: #1d6ae5;
            line-height: 1.05;
        }
        .mz-kun {
            font-family: 'Noto Sans JP', sans-serif;
            color: #1d6ae5;
            font-weight: 600;
            font-size: 15px;
        }
        .mz-on {
            font-family: 'Noto Sans JP', sans-serif;
            color: #e11d48;
            font-weight: 600;
            font-size: 15px;
        }

        /* Streamlit Tabs & Buttons Polish */
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            background: #ffffff;
            padding: 6px;
            border-radius: 12px;
            border: 1px solid #e2e8f0;
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 8px !important;
            padding: 7px 16px !important;
            font-weight: 600 !important;
            color: #475569 !important;
        }
        .stTabs [aria-selected="true"] {
            background: #1d6ae5 !important;
            color: #ffffff !important;
        }
        .stTabs [data-baseweb="tab-highlight"] {
            display: none !important;
        }

        /* Radio option cards inside questions */
        div[role="radiogroup"] > label {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 9px 14px !important;
            margin-bottom: 6px !important;
            transition: border-color 0.14s ease, background 0.14s ease;
        }
        div[role="radiogroup"] > label:hover {
            border-color: #93c5fd;
            background: #f8fbff;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
