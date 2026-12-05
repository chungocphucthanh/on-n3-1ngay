"""Mazii-styled JLPT N3 Exam Hub & Learning Suite — Streamlit Community Cloud Entrypoint."""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Mazii N3 · Luyện thi JLPT N3",
    page_icon="🇯🇵",
    layout="wide",
    initial_sidebar_state="expanded",
)

from streamlit_ui.db import init_user_state, load_db_overview_stats  # noqa: E402
from streamlit_ui.pages.page_dashboard import render_dashboard_page  # noqa: E402
from streamlit_ui.pages.page_drills import render_drills_page  # noqa: E402
from streamlit_ui.pages.page_exams import render_exams_page  # noqa: E402
from streamlit_ui.pages.page_lookup import render_lookup_page  # noqa: E402
from streamlit_ui.pages.page_study import render_study_page  # noqa: E402
from streamlit_ui.styles import inject_mazii_css, render_html# noqa: E402

NAV_ITEMS = [
    ("exams", "📝  Thi thử"),
    ("study", "📚  Học tập & FlashCard"),
    ("lookup", "🔍  Tra cứu"),
    ("drills", "⚡  Luyện kỹ năng"),
    ("dashboard", "📊  Tổng quan"),
]


def main() -> None:
    inject_mazii_css()
    init_user_state()

    if "nav_page" not in st.session_state:
        st.session_state["nav_page"] = "exams"

    with st.sidebar:
        render_html("""
            <div class="mz-brand">
                <div class="mz-logo-text">
                    <span>m</span><span class="mz-logo-a">あ</span><span>zii</span>
                </div>
                <span class="mz-n3-pill">N3</span>
            </div>
            """)

        current_page = st.session_state["nav_page"]
        for page_id, label in NAV_ITEMS:
            if st.button(
                label,
                key=f"nav_{page_id}",
                type="primary" if current_page == page_id else "secondary",
                width="stretch",
            ):
                st.session_state["nav_page"] = page_id
                st.rerun()

        try:
            stats = load_db_overview_stats()
            render_html(f"""
                <div class="mz-sidebar-stat">
                    <div style="font-weight:800;font-size:12.5px;margin-bottom:4px;">Kho dữ liệu JLPT N3</div>
                    <div>• {stats['total_exams']} đề thi ({stats['full_mocks']} Full Mock)</div>
                    <div>• {stats['active_questions']:,} câu hỏi chuẩn JLPT</div>
                    <div>• {stats['vocab_cards']:,} từ vựng · {stats['kanji_entries']:,} Kanji</div>
                    <div>• {stats['grammar_points']} mẫu ngữ pháp N3</div>
                </div>
                """)
        except Exception:
            pass

    active = st.session_state["nav_page"]
    if active == "exams":
        render_exams_page()
    elif active == "study":
        render_study_page()
    elif active == "lookup":
        render_lookup_page()
    elif active == "drills":
        render_drills_page()
    else:
        render_dashboard_page()


if __name__ == "__main__":
    main()
