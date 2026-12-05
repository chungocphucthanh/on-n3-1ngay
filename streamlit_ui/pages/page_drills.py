"""Luyện kỹ năng (Skill Drills) page — Quick targeted practice with instant grading & explanations."""

from __future__ import annotations

import html
import random
from typing import Any

import streamlit as st

from streamlit_ui.audio_tts import resolve_repo_media
from streamlit_ui.db import (
    load_drill_questions,
    record_session_attempt,
    record_session_mistakes,
    utc_now_str,
)
from streamlit_ui.scoring import get_mondai_banner, skill_label_vi
from streamlit_ui.styles import render_safe_jp_html, render_html

DRILL_SKILLS = [
    ("kanji", "🈳 Chữ Hán (Kanji)"),
    ("vocab", "📝 Từ vựng (Moji·Goi)"),
    ("grammar", "📐 Ngữ pháp (Bunpou)"),
    ("star_puzzle", "⭐ Ghép sao (Mondai 2)"),
    ("reading", "📖 Đọc hiểu (Dokkai)"),
    ("listening", "🎧 Nghe hiểu (Choukai)"),
]


def _start_drill(skill: str, count: int) -> None:
    seed = random.randint(1, 999_999)
    questions, passages = load_drill_questions(skill, limit=count, seed=seed)
    st.session_state["drill_active"] = True
    st.session_state["drill_skill"] = skill
    st.session_state["drill_questions"] = questions
    st.session_state["drill_passages"] = passages
    st.session_state["drill_checked"] = {}
    st.session_state["drill_submitted"] = False
    st.session_state["drill_seed"] = seed


def render_drills_page() -> None:
    render_html("""
        <div class="mz-header">
            <div>
                <div class="mz-header-title">⚡ Luyện kỹ năng JLPT N3</div>
                <div class="mz-header-sub">
                    Tạo nhanh bộ câu hỏi theo từng kỹ năng (5 / 10 / 20 câu) · Chấm đáp án &amp; xem giải thích tức thì
                </div>
            </div>
        </div>
        """)

    skill_labels = {k: v for k, v in DRILL_SKILLS}

    # Generator bar
    with st.container(border=True):
        c1, c2, c3 = st.columns([2.2, 1.0, 1.2], gap="medium")
        with c1:
            chosen_skill = st.selectbox(
                "Chọn kỹ năng muốn luyện",
                options=[k for k, _ in DRILL_SKILLS],
                format_func=lambda k: skill_labels[k],
                key="drill_skill_select",
            )
        with c2:
            chosen_count = st.selectbox(
                "Số lượng câu",
                options=[5, 10, 20],
                index=1,
                key="drill_count_select",
            )
        with c3:
            render_html("<div style='height:27px;'></div>")
            if st.button("🚀 Tạo bài luyện tập", type="primary", width="stretch"):
                _start_drill(chosen_skill, chosen_count)
                st.rerun()

    if not st.session_state.get("drill_active"):
        st.info("Chọn kỹ năng và số lượng câu phía trên, sau đó nhấn **Tạo bài luyện tập** để bắt đầu ngay!")
        return

    questions: list[dict[str, Any]] = st.session_state.get("drill_questions", [])
    passages: dict[int, dict[str, Any]] = st.session_state.get("drill_passages", {})
    checked: dict[int, int] = st.session_state.setdefault("drill_checked", {})
    submitted: bool = bool(st.session_state.get("drill_submitted", False))
    seed = st.session_state.get("drill_seed", 0)
    drill_skill = st.session_state.get("drill_skill", "kanji")

    if not questions:
        st.warning("Chưa có câu hỏi khả dụng cho kỹ năng này.")
        return

    # Summary progress bar
    correct_so_far = sum(
        1
        for q in questions
        if q["id"] in checked
        and q.get("correct_option") is not None
        and int(checked[q["id"]]) == int(q["correct_option"])
    )
    render_html(f"""
        <div class="mz-card" style="padding:12px 16px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
            <div>
                <strong>Bài luyện: {html.escape(skill_label_vi(drill_skill))}</strong>
                <span class="mz-badge mz-badge-blue" style="margin-left:8px;">{len(questions)} câu</span>
            </div>
            <div style="font-size:13.5px;font-weight:700;color:#1565c0;">
                Đã kiểm tra: {len(checked)}/{len(questions)} · Đúng: {correct_so_far}
            </div>
        </div>
        """)

    is_listening = drill_skill == "listening"

    for q in questions:
        qid = int(q["id"])
        qnum = q["question_number"]
        pid = q.get("passage_id")
        passage = passages.get(pid) if pid is not None else None
        is_checked = submitted or (qid in checked)
        correct_opt = q.get("correct_option")

        with st.container(border=True):
            title_ja, _ = get_mondai_banner(q["section_code"], q["skill_domain"], q["mondai_number"])
            render_html(f"<div style='font-size:11.5px;font-weight:700;color:#64748b;margin-bottom:6px;'>{html.escape(title_ja)}</div>")

            # Reading passage if any
            if not is_listening and passage is not None:
                if passage.get("content_ja"):
                    render_html(f'<div class="mz-passage">{render_safe_jp_html(passage["content_ja"])}</div>')
                p_img = resolve_repo_media(passage.get("media_image_path"), "images")
                if p_img is not None:
                    st.image(str(p_img), width="stretch")

            render_html(f"""
                <div class="mz-q-header">
                    <span class="mz-q-num">{qnum}</span>
                    <div class="mz-q-stem">{render_safe_jp_html(q['stem_ja'])}</div>
                </div>
                """)

            # Star puzzle visual slots
            if q.get("star_target_index") is not None:
                target = int(q["star_target_index"])
                slots = [
                    '<span class="mz-star-slot mz-star-slot-target">★ Vị trí chọn</span>'
                    if si == target
                    else f'<span class="mz-star-slot">Ô {si}</span>'
                    for si in range(1, 5)
                ]
                render_html(f'<div class="mz-star-row">{"".join(slots)}</div>')

            # Listening audio & image
            audio_f = resolve_repo_media(q.get("audio_path"), "audio")
            if audio_f is not None:
                st.audio(str(audio_f), format="audio/mp3")
            img_f = resolve_repo_media(
                q.get("image_path") or (passage.get("media_image_path") if (is_listening and passage) else None),
                "images",
            )
            if img_f is not None:
                ic1, ic2, ic3 = st.columns([0.15, 0.7, 0.15])
                with ic2:
                    st.image(str(img_f), width="stretch")

            opts = q["options"] or ["1", "2", "3", "4"]
            chosen = st.radio(
                label=f"Drill Q{qnum}",
                options=list(range(1, len(opts) + 1)),
                format_func=lambda idx, o=opts: f"({idx}) {o[idx - 1]}",
                index=(checked[qid] - 1) if (qid in checked and 1 <= checked[qid] <= len(opts)) else None,
                key=f"drill_{seed}_q_{qid}",
                label_visibility="collapsed",
                disabled=is_checked,
            )

            if not is_checked:
                if st.button("✔ Kiểm tra câu này", key=f"check_drill_{seed}_{qid}", disabled=(chosen is None)):
                    checked[qid] = int(chosen)
                    if correct_opt is not None and int(chosen) != int(correct_opt):
                        record_session_mistakes([qid])
                    st.rerun()
            else:
                sel = checked.get(qid, chosen)
                ok = sel is not None and correct_opt is not None and int(sel) == int(correct_opt)
                bg = "#f0fdf4" if ok else "#fef2f2"
                bd = "#bbf7d0" if ok else "#fecaca"
                banner = (
                    f"<strong>✅ Chính xác!</strong> Đáp án ({correct_opt})."
                    if ok
                    else f"<strong>❌ Chưa đúng.</strong> Đáp án đúng là <strong>({correct_opt})</strong>."
                )
                exp = q.get("explanation_vi", "")
                render_html(f"""
                    <div style="background:{bg};border:1px solid {bd};border-radius:10px;
                                padding:10px 14px;margin-top:8px;font-size:13.5px;line-height:1.6;">
                        {banner}
                        {f'<div style="margin-top:5px;">{render_safe_jp_html(exp)}</div>' if exp else ''}
                    </div>
                    """)

    if not submitted:
        if st.button("🏁 Chấm tất cả & Lưu kết quả", type="primary", width="stretch"):
            wrong_ids = []
            cor_cnt = 0
            for q in questions:
                qid = int(q["id"])
                sel = checked.get(qid)
                if sel is None:
                    wval = st.session_state.get(f"drill_{seed}_q_{qid}")
                    if wval is not None:
                        sel = int(wval)
                        checked[qid] = sel
                if sel is not None and q.get("correct_option") is not None and int(sel) == int(q["correct_option"]):
                    cor_cnt += 1
                else:
                    wrong_ids.append(qid)
            st.session_state["drill_submitted"] = True
            record_session_mistakes(wrong_ids)
            record_session_attempt(
                {
                    "exam_id": None,
                    "title": f"Luyện kỹ năng · {skill_label_vi(drill_skill)}",
                    "mode": "skill_drill",
                    "is_full_mock": False,
                    "col1_score": None,
                    "col2_score": None,
                    "col3_score": None,
                    "total_180": None,
                    "correct": cor_cnt,
                    "total": len(questions),
                    "passed": (cor_cnt / len(questions) >= 0.6) if questions else False,
                    "completed_at": utc_now_str(),
                }
            )
            st.rerun()
