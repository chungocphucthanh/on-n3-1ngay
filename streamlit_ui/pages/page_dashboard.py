"""Tổng quan (Dashboard & Sổ tay câu sai) page."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from streamlit_ui.audio_tts import resolve_repo_media
from streamlit_ui.db import (
    get_vocab_summary,
    init_user_state,
    load_db_overview_stats,
    load_mistake_items,
    load_recent_db_attempts,
    review_session_mistake,
)
from streamlit_ui.scoring import skill_label_vi
from streamlit_ui.styles import render_safe_jp_html, render_html


def render_dashboard_page() -> None:
    stats = load_db_overview_stats()
    vocab_sum = get_vocab_summary()
    user_state = init_user_state()
    mistakes = load_mistake_items()
    session_attempts = user_state.get("session_attempts", [])
    db_attempts = load_recent_db_attempts(limit=6)

    render_html("""
        <div class="mz-header">
            <div>
                <div class="mz-header-title">📊 Tổng quan &amp; Sổ tay câu sai</div>
                <div class="mz-header-sub">
                    Thống kê kho dữ liệu JLPT N3, lịch sử làm bài và ôn lại các câu hỏi đã làm sai
                </div>
            </div>
        </div>
        """)

    # Top KPI cards
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    kpis = [
        (k1, "Đề thi thử N3", f"{stats['total_exams']}", f"{stats['full_mocks']} Full Mock · {stats['section_packs']} Đề phần", "#1d6ae5"),
        (k2, "Ngân hàng câu hỏi", f"{stats['active_questions']:,}", f"{stats['listening_clips']} clip nghe + hình ảnh gốc", "#7c3aed"),
        (k3, "Kho từ vựng & Hán tự", f"{stats['vocab_cards']:,}", f"{stats['kanji_entries']:,} Kanji · {stats['grammar_points']} Ngữ pháp", "#0891b2"),
        (k4, "Câu sai cần ôn", f"{len(mistakes)}", f"FlashCard đã lưu: {vocab_sum['saved_count']} từ", "#ef4444"),
    ]
    for col, title, val, sub, color in kpis:
        with col:
            render_html(f"""
                <div class="mz-mastery-card" style="min-height:92px;">
                    <div class="mz-mastery-bar" style="background:{color};height:54px;"></div>
                    <div>
                        <div class="mz-mastery-label">{title}</div>
                        <div class="mz-mastery-val">{val}</div>
                        <div style="font-size:11.5px;color:#64748b;margin-top:2px;">{sub}</div>
                    </div>
                </div>
                """)

    render_html("<div style='height:14px;'></div>")

    # Split: Left = Skill Bank Distribution + Recent Attempts, Right = Quick Actions
    left_c, right_c = st.columns([1.45, 1.0], gap="large")
    with left_c:
        render_html(
            "<div style='font-size:16px;font-weight:800;color:#0f172a;margin-bottom:8px;'>📈 Lịch sử làm bài gần đây</div>"
        )
        combined = list(session_attempts[:8]) + [a for a in db_attempts[:5]]
        if not combined:
            st.info("Chưa có bài thi nào hoàn thành. Hãy thử làm một đề Full Mock ở mục **Thi thử**!")
        else:
            for att in combined[:8]:
                passed = att.get("passed")
                badge = (
                    '<span class="mz-badge mz-badge-green">Đạt</span>'
                    if passed is True
                    else ('<span class="mz-badge mz-badge-red">Chưa đạt</span>' if passed is False else '<span class="mz-badge">Hoàn thành</span>')
                )
                score_txt = ""
                if att.get("total_180") is not None:
                    score_txt = f"<strong>{att['total_180']}/180</strong> (NN {att.get('col1_score', 0)} · Đọc {att.get('col2_score', 0)} · Nghe {att.get('col3_score', 0)})"
                elif att.get("total_score") is not None:
                    score_txt = f"<strong>{att['total_score']}/180</strong>"
                elif att.get("correct") is not None:
                    score_txt = f"<strong>{att['correct']}/{att['total']} câu đúng</strong>"
                else:
                    score_txt = "Đã hoàn thành"
                render_html(f"""
                    <div class="mz-card" style="padding:11px 15px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
                        <div>
                            <div style="font-size:14px;font-weight:700;color:#0f172a;">{html.escape(str(att.get('title', 'Bài thi N3')))}</div>
                            <div style="font-size:12px;color:#64748b;margin-top:2px;">{score_txt} · {html.escape(str(att.get('completed_at', ''))[:16])}</div>
                        </div>
                        {badge}
                    </div>
                    """)

    with right_c:
        render_html(
            "<div style='font-size:16px;font-weight:800;color:#0f172a;margin-bottom:8px;'>🎯 Phân bố câu hỏi theo kỹ năng</div>"
        )
        by_skill = stats["by_skill"]
        max_s = max(by_skill.values()) if by_skill else 1
        bars_html = []
        for sk in ("kanji", "vocab", "grammar", "reading", "listening"):
            cnt = by_skill.get(sk, 0)
            pct = max(4, round((cnt / max_s) * 100))
            bars_html.append(
                f"""
                <div style="margin-bottom:10px;">
                    <div style="display:flex;justify-content:space-between;font-size:13px;font-weight:600;color:#334155;margin-bottom:4px;">
                        <span>{html.escape(skill_label_vi(sk))}</span>
                        <span style="color:#1565c0;">{cnt:,} câu</span>
                    </div>
                    <div style="height:8px;background:#e2e8f0;border-radius:99px;overflow:hidden;">
                        <div style="width:{pct}%;height:100%;background:#1d6ae5;border-radius:99px;"></div>
                    </div>
                </div>
                """
            )
        render_html(f'<div class="mz-card">{"".join(bars_html)}</div>')

    # Mistake Notebook Review Section
    render_html("<div style='height:8px;'></div>")
    render_html(f"""
        <div style="font-size:17px;font-weight:800;color:#0f172a;margin-bottom:10px;">
            🩹 Sổ tay câu sai cần ôn lại ({len(mistakes)} câu)
        </div>
        """)

    if not mistakes:
        st.success("Tuyệt vời! Bạn không còn câu sai nào tồn đọng cần ôn lại.")
        return

    for item in mistakes[:15]:
        q: dict[str, Any] = item["question"]
        qid = int(q["id"])
        with st.container(border=True):
            render_html(f"""
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;flex-wrap:wrap;gap:6px;">
                    <span class="mz-badge mz-badge-blue">{html.escape(skill_label_vi(q['skill_domain']))} · Mondai {q['mondai_number']}</span>
                    <span class="mz-badge mz-badge-red">Sai {item['mistake_count']} lần · Đúng liên tiếp: {item['consecutive_correct']}/2</span>
                </div>
                <div class="mz-q-stem" style="margin-bottom:8px;">{render_safe_jp_html(q['stem_ja'])}</div>
                """)

            audio_f = resolve_repo_media(q.get("audio_path"), "audio")
            if audio_f is not None:
                st.audio(str(audio_f), format="audio/mp3")
            img_f = resolve_repo_media(q.get("image_path"), "images")
            if img_f is not None:
                st.image(str(img_f), width=420)

            opts = q["options"] or ["1", "2", "3", "4"]
            chosen = st.radio(
                label=f"Mistake {qid}",
                options=list(range(1, len(opts) + 1)),
                format_func=lambda idx, o=opts: f"({idx}) {o[idx - 1]}",
                index=None,
                key=f"mistake_radio_{qid}",
                label_visibility="collapsed",
            )

            mc1, mc2 = st.columns([1.2, 2.5], gap="small")
            with mc1:
                if st.button("✔ Kiểm tra lại", key=f"mistake_check_{qid}", disabled=(chosen is None), width="stretch"):
                    ok = q.get("correct_option") is not None and int(chosen) == int(q["correct_option"])
                    res = review_session_mistake(qid, ok)
                    st.session_state[f"mistake_feedback_{qid}"] = (ok, res.get("graduated", False))
                    st.rerun()

            fb = st.session_state.get(f"mistake_feedback_{qid}")
            if fb is not None:
                ok, grad = fb
                if ok:
                    msg = "✅ Chính xác! Câu hỏi đã tốt nghiệp khỏi sổ tay sai." if grad else "✅ Chính xác! Đúng thêm 1 lần nữa để tốt nghiệp."
                    st.success(msg)
                else:
                    st.error(f"❌ Chưa đúng. Đáp án đúng là ({q.get('correct_option')}).")
                if q.get("explanation_vi"):
                    render_html(f"<div style='font-size:13.5px;color:#334155;background:#f8fafc;padding:9px 12px;border-radius:9px;'>"
                        f"{render_safe_jp_html(q['explanation_vi'])}</div>")
