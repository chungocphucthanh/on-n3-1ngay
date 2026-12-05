"""Thi thử (Mock Exams) page — Exam Picker + Focused Mazii Live Exam & Review UI."""

from __future__ import annotations

import html
import math
from typing import Any, Optional

import streamlit as st

from streamlit_ui.audio_tts import resolve_repo_media
from streamlit_ui.db import (
    init_user_state,
    load_all_exams,
    load_exam_payload,
    record_session_attempt,
    record_session_mistakes,
    utc_now_str,
)
from streamlit_ui.scoring import (
    get_mondai_banner,
    grade_exam,
    section_short_vi,
    section_title_ja,
)
from streamlit_ui.styles import render_safe_jp_html, render_html

SKILL_CATEGORY_OPTIONS = [
    ("all", "Tất cả kỹ năng"),
    ("kanji_mock", "Chữ Hán (Kanji)"),
    ("vocab_mock", "Từ vựng"),
    ("moji_goi_mock", "Moji · Goi"),
    ("grammar_mock", "Ngữ pháp"),
    ("reading_mock", "Đọc hiểu"),
    ("bunpou_dokkai_mock", "NP · Đọc 70p"),
    ("skill_drill", "Bài luyện ngắn"),
    ("legacy_section_pack", "Bộ đề tổng hợp"),
]


def _fmt_minutes(sec: int) -> str:
    mins = max(1, round(sec / 60))
    return f"{mins} phút"


def _start_exam_session(exam_id: int) -> None:
    payload = load_exam_payload(exam_id)
    st.session_state["active_exam_id"] = exam_id
    st.session_state["active_exam_section"] = (
        payload["sections"][0]["section_code"] if payload["sections"] else "moji_goi"
    )
    st.session_state["exam_answers"] = {}
    st.session_state["exam_submitted"] = False
    st.session_state["exam_result"] = None
    # Clear old radio widget keys for this exam
    prefix = f"exam_{exam_id}_q_"
    for k in list(st.session_state.keys()):
        if isinstance(k, str) and k.startswith(prefix):
            del st.session_state[k]


def _exit_exam_session() -> None:
    st.session_state["active_exam_id"] = None
    st.session_state["exam_submitted"] = False
    st.session_state["exam_result"] = None


def _render_exam_card(exam: dict[str, Any], session_best: Optional[dict[str, Any]]) -> None:
    eid = exam["id"]
    is_official = exam["is_official_format"] or ("Chính thức" in exam["title"])
    badges_html = []
    if is_official:
        badges_html.append('<span class="mz-badge mz-badge-amber">⭐ Đề chuẩn JLPT</span>')
    for s in exam["sections"]:
        badges_html.append(f'<span class="mz-badge mz-badge-blue">{html.escape(section_title_ja(s["section_code"]))}</span>')

    if session_best is not None:
        if session_best.get("passed"):
            lbl = (
                f"✓ Đạt {session_best['total_180']}/180"
                if session_best.get("is_full_mock")
                else f"✓ Đạt {session_best['correct']}/{session_best['total']}"
            )
            badges_html.append(f'<span class="mz-badge mz-badge-green">{html.escape(lbl)}</span>')
        else:
            lbl = (
                f"✗ {session_best['total_180']}/180"
                if session_best.get("is_full_mock")
                else f"✗ {session_best['correct']}/{session_best['total']}"
            )
            badges_html.append(f'<span class="mz-badge mz-badge-red">{html.escape(lbl)}</span>')

    render_html(f"""
        <div class="mz-exam-card">
            <div>
                <div style="font-size:12px;color:#1565c0;font-weight:700;">📄 Đề JLPT N3</div>
                <div class="mz-exam-title">{html.escape(exam['title'])}</div>
                <div class="mz-exam-meta">
                    <strong>{exam['total_questions']} câu</strong> &nbsp;·&nbsp; {_fmt_minutes(exam['total_duration_sec'])}
                </div>
            </div>
            <div class="mz-badge-row">{"".join(badges_html)}</div>
        </div>
        """)
    if st.button("Bắt đầu làm bài", key=f"start_exam_{eid}", type="primary", width="stretch"):
        _start_exam_session(eid)
        st.rerun()


def _render_exam_picker() -> None:
    exams = load_all_exams()
    user_state = init_user_state()

    # Map session attempts by exam_id
    best_by_exam: dict[int, dict[str, Any]] = {}
    for att in user_state.get("session_attempts", []):
        eid = att.get("exam_id")
        if eid is not None and eid not in best_by_exam:
            best_by_exam[int(eid)] = att

    full_mocks = [e for e in exams if e["exam_type"] == "full_mock"]
    listening_mocks = [e for e in exams if e["mock_category"] == "listening_mock"]
    skill_exams = [
        e for e in exams
        if e["exam_type"] != "full_mock" and e["mock_category"] != "listening_mock"
    ]

    render_html(f"""
        <div class="mz-header">
            <div>
                <div class="mz-header-title">📝 Thi thử JLPT N3</div>
                <div class="mz-header-sub">
                    Kho {len(exams)} đề thi chuẩn cấu trúc JLPT N3 · {len(full_mocks)} Full Mock (gồm đề chính thức 07/2016, 12/2016, 07/2017, 07/2010) &amp; {len(listening_mocks)} đề Nghe hiểu có Audio + Tranh gốc
                </div>
            </div>
            <div class="mz-badge-row">
                <span class="mz-badge mz-badge-blue">Cấp độ: JLPT N3</span>
                <span class="mz-badge mz-badge-green">Chấm điểm 3 cột /180</span>
            </div>
        </div>
        """)

    if "exam_picker_tab" not in st.session_state:
        st.session_state["exam_picker_tab"] = "full_mock"

    tabs_spec = [
        ("full_mock", f"JLPT Full Mock ({len(full_mocks)})"),
        ("listening", f"Đề nghe ({len(listening_mocks)})"),
        ("skills", f"Đề theo kỹ năng ({len(skill_exams)})"),
        ("all", f"Tất cả đề ({len(exams)})"),
    ]
    tcols = st.columns(4, gap="small")
    for idx, (tid, label) in enumerate(tabs_spec):
        with tcols[idx]:
            is_active = st.session_state["exam_picker_tab"] == tid
            if st.button(
                label,
                key=f"exam_tab_{tid}",
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                st.session_state["exam_picker_tab"] = tid
                st.session_state["exam_picker_page"] = 1
                st.rerun()

    active_tab = st.session_state["exam_picker_tab"]

    # Search & category filter bar
    fcol1, fcol2 = st.columns([2.2, 1.3], gap="medium")
    with fcol1:
        search_q = st.text_input(
            "Tìm kiếm đề thi",
            placeholder="Tìm theo tên đề, năm thi (vd: 07/2017, 12/2016, Riki, Kanji)...",
            label_visibility="collapsed",
            key="exam_search_input",
        ).strip().lower()

    selected_skill_cat = "all"
    with fcol2:
        if active_tab == "skills":
            cat_labels = {k: v for k, v in SKILL_CATEGORY_OPTIONS}
            selected_skill_cat = st.selectbox(
                "Phân loại kỹ năng",
                options=[k for k, _ in SKILL_CATEGORY_OPTIONS],
                format_func=lambda k: cat_labels[k],
                label_visibility="collapsed",
                key="exam_skill_cat_select",
            )
        else:
            render_html(
                '<div style="padding-top:8px;font-size:12.5px;color:#64748b;text-align:right;">'
                "Mẹo: Nhấn <b>Bắt đầu làm bài</b> để vào phòng thi mô phỏng</div>"
            )

    if active_tab == "full_mock":
        filtered = list(full_mocks)
    elif active_tab == "listening":
        filtered = list(listening_mocks)
    elif active_tab == "skills":
        filtered = [
            e for e in skill_exams
            if selected_skill_cat == "all" or e["mock_category"] == selected_skill_cat
        ]
    else:
        filtered = list(exams)

    if search_q:
        filtered = [
            e for e in filtered
            if search_q in e["title"].lower() or search_q in e["description"].lower()
        ]

    if not filtered:
        st.info("Không tìm thấy đề thi nào khớp với từ khóa của bạn.")
        return

    # Pagination for large tabs
    page_size = 18
    total_pages = max(1, math.ceil(len(filtered) / page_size))
    cur_page = min(total_pages, max(1, int(st.session_state.get("exam_picker_page", 1))))
    start_i = (cur_page - 1) * page_size
    page_items = filtered[start_i : start_i + page_size]

    # 3-column Mazii card grid
    for row_start in range(0, len(page_items), 3):
        cols = st.columns(3, gap="medium")
        for c_idx in range(3):
            item_idx = row_start + c_idx
            if item_idx < len(page_items):
                with cols[c_idx]:
                    ex = page_items[item_idx]
                    _render_exam_card(ex, best_by_exam.get(ex["id"]))

    if total_pages > 1:
        p1, p2, p3 = st.columns([1, 2, 1])
        with p1:
            if st.button("← Trang trước", disabled=(cur_page <= 1), width="stretch"):
                st.session_state["exam_picker_page"] = cur_page - 1
                st.rerun()
        with p2:
            render_html(
                f"<div style='text-align:center;padding-top:6px;font-weight:600;color:#475569;'>"
                f"Trang {cur_page} / {total_pages} ({len(filtered)} đề)</div>"
            )
        with p3:
            if st.button("Trang sau →", disabled=(cur_page >= total_pages), width="stretch"):
                st.session_state["exam_picker_page"] = cur_page + 1
                st.rerun()


def _sync_widget_answers(exam_id: int, sections: list[dict[str, Any]]) -> dict[int, int]:
    answers: dict[int, int] = st.session_state.setdefault("exam_answers", {})
    for sec in sections:
        for q in sec["questions"]:
            qid = int(q["id"])
            wkey = f"exam_{exam_id}_q_{qid}"
            if wkey in st.session_state and st.session_state[wkey] is not None:
                answers[qid] = int(st.session_state[wkey])
    return answers


def _render_result_certificate(result: dict[str, Any], exam_title: str) -> None:
    passed = result["passed"]
    status_bg = "#f0fdf4" if passed else "#fef2f2"
    status_border = "#86efac" if passed else "#fecaca"
    status_color = "#15803d" if passed else "#b91c1c"
    status_label = "🎉 ĐẠT CHUẨN JLPT N3" if passed else "⚠️ CHƯA ĐẠT CHUẨN JLPT N3"

    render_html(f"""
        <div class="mz-card" style="background:{status_bg};border:1.5px solid {status_border};">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
                <div>
                    <div style="font-size:12px;font-weight:700;color:{status_color};letter-spacing:0.5px;">
                        KẾT QUẢ CHẤM ĐIỂM · {html.escape(exam_title)}
                    </div>
                    <div style="font-size:24px;font-weight:800;color:{status_color};margin-top:2px;">
                        {status_label}
                    </div>
                    <div style="font-size:13.5px;color:#334155;margin-top:4px;">
                        Trả lời đúng <strong>{result['total_correct']}/{result['total_questions']}</strong> câu ({result['accuracy_pct']}%)
                        · Đã tự động lưu <strong>{len(result['wrong_question_ids'])}</strong> câu sai vào Sổ tay câu sai
                    </div>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:34px;font-weight:800;color:{status_color};line-height:1;">
                        {result['total_180'] if result['is_full_mock'] else next(iter(result['section_results'].values()))['scaled_60']}
                        <span style="font-size:16px;font-weight:600;color:#64748b;">
                            /{'180' if result['is_full_mock'] else '60'}
                        </span>
                    </div>
                    <div style="font-size:12px;color:#64748b;">
                        {'Chuẩn đỗ: ≥ 95/180 & mỗi cột ≥ 19/60' if result['is_full_mock'] else 'Chuẩn đạt phần thi: ≥ 32/60'}
                    </div>
                </div>
            </div>
        </div>
        """)

    if result["is_full_mock"]:
        c1, c2, c3 = st.columns(3, gap="medium")
        cols_meta = [
            (c1, "Kiến thức ngôn ngữ (Từ vựng · NP)", result["col1_language"], "#2563eb"),
            (c2, "Đọc hiểu (Dokkai)", result["col2_reading"], "#7c3aed"),
            (c3, "Nghe hiểu (Choukai)", result["col3_listening"], "#0891b2"),
        ]
        for col_widget, title, score, bar_color in cols_meta:
            ok_cut = score >= 19
            cut_badge = (
                '<span class="mz-badge mz-badge-green">≥ 19 ✓</span>'
                if ok_cut
                else '<span class="mz-badge mz-badge-red">&lt; 19 Liệt</span>'
            )
            pct = min(100, max(0, round((score / 60) * 100)))
            with col_widget:
                render_html(f"""
                    <div class="mz-card" style="padding:14px 16px;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span style="font-size:12.5px;font-weight:700;color:#475569;">{title}</span>
                            {cut_badge}
                        </div>
                        <div style="font-size:24px;font-weight:800;color:#0f172a;margin:6px 0;">
                            {score} <span style="font-size:13px;color:#64748b;font-weight:600;">/ 60</span>
                        </div>
                        <div style="height:7px;background:#e2e8f0;border-radius:99px;overflow:hidden;">
                            <div style="width:{pct}%;height:100%;background:{bar_color};border-radius:99px;"></div>
                        </div>
                    </div>
                    """)

    if result["fail_reasons"]:
        reasons_html = "".join(f"<li>{html.escape(r)}</li>" for r in result["fail_reasons"])
        render_html(f"""
            <div style="background:#fff7ed;border:1px solid #fed7aa;border-radius:12px;padding:12px 16px;margin-bottom:14px;font-size:13px;color:#9a3412;">
                <strong>Lý do chưa đạt chuẩn:</strong>
                <ul style="margin:6px 0 0 18px;padding:0;">{reasons_html}</ul>
            </div>
            """)


def _render_question_block(
    exam_id: int,
    q: dict[str, Any],
    passage: Optional[dict[str, Any]],
    answers: dict[int, int],
    submitted: bool,
    is_choukai: bool,
) -> None:
    qid = int(q["id"])
    qnum = q["question_number"]
    selected = answers.get(qid)
    correct_opt = q.get("correct_option")
    is_correct = (
        selected is not None and correct_opt is not None and int(selected) == int(correct_opt)
    )

    with st.container(border=True):
        # Question header with badge + properly rendered <u> underlined Japanese stem
        stem_html = render_safe_jp_html(q["stem_ja"])
        status_pill = ""
        if submitted:
            if is_correct:
                status_pill = '<span class="mz-badge mz-badge-green" style="margin-left:auto;">✓ Đúng</span>'
            elif selected is None:
                status_pill = f'<span class="mz-badge mz-badge-red" style="margin-left:auto;">Chưa làm · Đáp án ({correct_opt})</span>'
            else:
                status_pill = f'<span class="mz-badge mz-badge-red" style="margin-left:auto;">✗ Sai · Đáp án ({correct_opt})</span>'

        render_html(f"""
            <div class="mz-q-header">
                <span class="mz-q-num">{qnum}</span>
                <div class="mz-q-stem">{stem_html}</div>
                {status_pill}
            </div>
            """)

        # Star puzzle visual ordering frame for Grammar Mondai 2
        if q.get("star_target_index") is not None:
            target = int(q["star_target_index"])
            slots_html = []
            for slot_i in range(1, 5):
                if slot_i == target:
                    slots_html.append('<span class="mz-star-slot mz-star-slot-target">★ Vị trí chọn</span>')
                else:
                    slots_html.append(f'<span class="mz-star-slot">Ô {slot_i}</span>')
            render_html(f'<div class="mz-star-row">{"".join(slots_html)}</div>')

        # Listening audio player
        audio_file = resolve_repo_media(q.get("audio_path"), "audio")
        if audio_file is not None:
            st.audio(str(audio_file), format="audio/mp3")

        # Listening / Question official illustration (deduplicated with passage image)
        img_raw = q.get("image_path") or (
            passage.get("media_image_path") if (is_choukai and passage) else None
        )
        img_file = resolve_repo_media(img_raw, "images")
        if img_file is not None:
            ic1, ic2, ic3 = st.columns([0.12, 0.76, 0.12])
            with ic2:
                st.image(str(img_file), width="stretch")

        # Options list (respect hide_option_text_in_exam during live exam, reveal in review)
        raw_opts = q["options"] or ["1", "2", "3", "4"]
        if q.get("hide_option_text_in_exam") and not submitted:
            display_opts = [str(i + 1) for i in range(len(raw_opts))]
        else:
            display_opts = raw_opts

        radio_idx = (
            selected - 1
            if (selected is not None and 1 <= selected <= len(display_opts))
            else None
        )

        def _fmt_opt(opt_num: int, opts: list[str] = display_opts) -> str:
            text = opts[opt_num - 1]
            if submitted:
                if correct_opt is not None and opt_num == int(correct_opt):
                    return f"✅ ({opt_num}) {text}"
                if selected is not None and opt_num == int(selected) and not is_correct:
                    return f"❌ ({opt_num}) {text}"
            return f"({opt_num}) {text}"

        chosen = st.radio(
            label=f"Câu {qnum}",
            options=list(range(1, len(display_opts) + 1)),
            format_func=_fmt_opt,
            index=radio_idx,
            key=f"exam_{exam_id}_q_{qid}",
            label_visibility="collapsed",
            disabled=submitted,
        )
        if not submitted and chosen is not None:
            answers[qid] = int(chosen)

        # Detailed explanation & option breakdown in Review mode
        if submitted:
            exp_vi = q.get("explanation_vi", "").strip()
            ev_ja = q.get("evidence_quote_ja", "").strip()
            breakdown = q.get("option_breakdown") or []

            if exp_vi or ev_ja or breakdown:
                exp_parts = []
                if exp_vi:
                    exp_parts.append(
                        f"<div><strong>💡 Giải thích:</strong> {render_safe_jp_html(exp_vi)}</div>"
                    )
                if ev_ja:
                    exp_parts.append(
                        f"<div style='margin-top:6px;'><strong>📌 Dẫn chứng:</strong> "
                        f"<mark class='mz-mark'>{html.escape(ev_ja)}</mark></div>"
                    )
                if breakdown:
                    rows_html = []
                    for b in breakdown:
                        if not isinstance(b, dict):
                            continue
                        b_num = b.get("option_number", "")
                        b_txt = html.escape(str(b.get("text", "")))
                        b_kana = html.escape(str(b.get("reading_kana", "")))
                        b_hv = html.escape(str(b.get("han_viet", "")))
                        b_vi = html.escape(str(b.get("meaning_vi", "")))
                        if not (b_vi or b_hv):
                            continue
                        tag_ok = "✓ " if b.get("is_correct") else ""
                        hv_span = f" · <b>{b_hv.upper()}</b>" if b_hv else ""
                        kana_span = f" ({b_kana})" if b_kana and b_kana != b_txt else ""
                        rows_html.append(
                            f"<div style='font-size:12.5px;margin-top:3px;'>"
                            f"<strong>{tag_ok}({b_num}) {b_txt}</strong>{kana_span}{hv_span}: {b_vi}</div>"
                        )
                    if rows_html:
                        exp_parts.append(
                            f"<div style='margin-top:8px;padding-top:6px;border-top:1px dashed #cbd5e1;'>"
                            f"{''.join(rows_html)}</div>"
                        )

                bg_box = "#f0fdf4" if is_correct else "#fef2f2"
                bd_box = "#bbf7d0" if is_correct else "#fecaca"
                render_html(f"""
                    <div style="background:{bg_box};border:1px solid {bd_box};border-radius:10px;
                                padding:10px 14px;margin-top:8px;font-size:13.5px;line-height:1.6;color:#1e293b;">
                        {"".join(exp_parts)}
                    </div>
                    """)

            # Listening script & translation inside review expander
            if is_choukai and passage and (passage.get("transcript_ja") or passage.get("transcript_vi")):
                with st.expander("📜 Xem Script nghe & Dịch tiếng Việt"):
                    if passage.get("transcript_ja"):
                        render_html(f"<div style='font-family:\"Noto Sans JP\",sans-serif;font-size:14px;line-height:1.85;'>"
                            f"{render_safe_jp_html(passage['transcript_ja'])}</div>")
                    if passage.get("transcript_vi"):
                        st.markdown("---")
                        render_html(f"<div style='font-size:13.5px;line-height:1.7;color:#334155;'>"
                            f"{render_safe_jp_html(passage['transcript_vi'])}</div>")


def _render_live_exam(exam_id: int) -> None:
    payload = load_exam_payload(exam_id)
    sections = payload["sections"]
    if not sections:
        st.warning("Đề thi này chưa có câu hỏi.")
        if st.button("← Quay lại danh sách"):
            _exit_exam_session()
            st.rerun()
        return

    submitted = bool(st.session_state.get("exam_submitted", False))
    answers = _sync_widget_answers(exam_id, sections)

    total_q = sum(len(s["questions"]) for s in sections)
    total_answered = sum(
        1 for s in sections for q in s["questions"] if answers.get(int(q["id"])) is not None
    )
    total_dur = sum(s["time_limit_sec"] for s in sections)

    # Focused Top Status Bar
    tb1, tb2, tb3, tb4 = st.columns([1.25, 3.0, 1.35, 1.15], gap="small")
    with tb1:
        if st.button("← Quay lại danh sách", key="exam_back_btn", width="stretch"):
            _exit_exam_session()
            st.rerun()
    with tb2:
        render_html(f"""
            <div style="background:#ffffff;border:1px solid #e2e8f0;border-radius:10px;
                        padding:7px 14px;display:flex;align-items:center;justify-content:space-between;gap:8px;">
                <span style="font-weight:800;font-size:14.5px;color:#0f172a;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                    {html.escape(payload['title'])}
                </span>
                <span class="mz-badge mz-badge-amber">⏱ {_fmt_minutes(total_dur)}</span>
            </div>
            """)
    with tb3:
        render_html(f"""
            <div style="background:#ffffff;border:1px solid #e2e8f0;border-radius:10px;
                        padding:8px 12px;text-align:center;font-size:13.5px;font-weight:700;color:#1565c0;">
                Đã làm: {total_answered}/{total_q}
            </div>
            """)
    with tb4:
        if not submitted:
            if st.button("Nộp bài", key="exam_submit_btn", type="primary", width="stretch"):
                res = grade_exam(
                    sections,
                    answers,
                    is_full_mock=(payload["exam_type"] == "full_mock"),
                )
                st.session_state["exam_submitted"] = True
                st.session_state["exam_result"] = res
                record_session_mistakes(res["wrong_question_ids"])
                record_session_attempt(
                    {
                        "exam_id": exam_id,
                        "title": payload["title"],
                        "mode": payload["exam_type"],
                        "is_full_mock": res["is_full_mock"],
                        "col1_score": res["col1_language"],
                        "col2_score": res["col2_reading"],
                        "col3_score": res["col3_listening"],
                        "total_180": res["total_180"],
                        "correct": res["total_correct"],
                        "total": res["total_questions"],
                        "passed": res["passed"],
                        "completed_at": utc_now_str(),
                    }
                )
                st.rerun()
        else:
            if st.button("🔄 Làm lại", key="exam_retry_btn", type="primary", width="stretch"):
                _start_exam_session(exam_id)
                st.rerun()

    # Result Certificate Banner when submitted
    if submitted and st.session_state.get("exam_result"):
        _render_result_certificate(st.session_state["exam_result"], payload["title"])

    # Section selector bar for multi-section exams
    active_sec_code = st.session_state.get("active_exam_section", sections[0]["section_code"])
    sec_codes = [s["section_code"] for s in sections]
    if active_sec_code not in sec_codes:
        active_sec_code = sec_codes[0]

    if len(sections) > 1:
        scols = st.columns(len(sections), gap="small")
        for idx, s in enumerate(sections):
            sc = s["section_code"]
            s_ans = sum(1 for q in s["questions"] if answers.get(int(q["id"])) is not None)
            s_tot = len(s["questions"])
            btn_lbl = f"{section_title_ja(sc)} ({s_ans}/{s_tot})"
            with scols[idx]:
                if st.button(
                    btn_lbl,
                    key=f"sec_switch_{exam_id}_{sc}",
                    type="primary" if sc == active_sec_code else "secondary",
                    width="stretch",
                ):
                    st.session_state["active_exam_section"] = sc
                    st.rerun()

    active_sec = next(s for s in sections if s["section_code"] == active_sec_code)
    is_choukai = active_sec["section_code"] == "choukai"

    # Main 2-column Mazii Exam Layout ([3.2, 1.15])
    left_col, right_col = st.columns([3.2, 1.15], gap="large")

    with left_col:
        render_html(f"""
            <div class="mz-section-banner">
                <div>
                    <div class="mz-section-ja">{html.escape(section_title_ja(active_sec['section_code']))}</div>
                    <div style="font-size:12.5px;color:#64748b;margin-top:2px;">
                        {html.escape(section_short_vi(active_sec['section_code']))}
                    </div>
                </div>
                <div style="text-align:right;">
                    <span class="mz-badge mz-badge-blue">{len(active_sec['questions'])} câu</span>
                    <span class="mz-badge">{_fmt_minutes(active_sec['time_limit_sec'])}</span>
                </div>
            </div>
            """)

        # Group questions by Mondai, and within Mondai render shared reading passages cleanly
        passages_map = active_sec["passages"]
        last_mondai: Optional[int] = None
        rendered_passages: set[int] = set()

        for q in active_sec["questions"]:
            mnum = int(q["mondai_number"])
            if mnum != last_mondai:
                title_ja, sub_vi = get_mondai_banner(
                    active_sec["section_code"], q["skill_domain"], mnum
                )
                render_html(f"""
                    <div class="mz-mondai-bar">
                        <div class="mz-mondai-ja">{html.escape(title_ja)}</div>
                        <div class="mz-mondai-vi">{html.escape(sub_vi)}</div>
                    </div>
                    """)
                last_mondai = mnum

            pid = q.get("passage_id")
            passage = passages_map.get(pid) if pid is not None else None

            # Render shared reading passage (text and/or M7 official notice poster image) once
            if (
                not is_choukai
                and passage is not None
                and pid is not None
                and pid not in rendered_passages
            ):
                rendered_passages.add(pid)
                p_title = passage.get("title", "").strip()
                p_text = passage.get("content_ja", "").strip()
                p_img = resolve_repo_media(passage.get("media_image_path"), "images")

                if p_title or p_text or p_img is not None:
                    title_html = (
                        f"<div style='font-size:12.5px;font-weight:700;color:#1565c0;margin-bottom:8px;'>"
                        f"📖 {html.escape(p_title)}</div>"
                        if p_title
                        else ""
                    )
                    if p_text:
                        render_html(f'<div class="mz-passage">{title_html}{render_safe_jp_html(p_text)}</div>')
                    elif p_title:
                        render_html(f'<div class="mz-passage" style="padding:10px 16px;">{title_html}</div>')

                    if p_img is not None:
                        st.image(str(p_img), caption=p_title or "Tài liệu đề thi chính thức", width="stretch")

                    if submitted and passage.get("translation_vi"):
                        with st.expander("🇻🇳 Xem bản dịch đoạn văn"):
                            render_html(f"<div style='font-size:13.5px;line-height:1.75;color:#334155;'>"
                                f"{render_safe_jp_html(passage['translation_vi'])}</div>")

            _render_question_block(
                exam_id=exam_id,
                q=q,
                passage=passage,
                answers=answers,
                submitted=submitted,
                is_choukai=is_choukai,
            )

        # Bottom convenient Submit / Switch Section bar
        b1, b2 = st.columns([1.4, 1.0], gap="medium")
        with b1:
            cur_idx = sec_codes.index(active_sec_code)
            if cur_idx + 1 < len(sections):
                next_sc = sections[cur_idx + 1]["section_code"]
                if st.button(
                    f"Chuyển sang {section_title_ja(next_sc)} →",
                    key=f"next_sec_{exam_id}_{active_sec_code}",
                    width="stretch",
                ):
                    st.session_state["active_exam_section"] = next_sc
                    st.rerun()
        with b2:
            if not submitted:
                if st.button("✔ Nộp bài thi", key="exam_submit_bottom", type="primary", width="stretch"):
                    res = grade_exam(
                        sections,
                        answers,
                        is_full_mock=(payload["exam_type"] == "full_mock"),
                    )
                    st.session_state["exam_submitted"] = True
                    st.session_state["exam_result"] = res
                    record_session_mistakes(res["wrong_question_ids"])
                    record_session_attempt(
                        {
                            "exam_id": exam_id,
                            "title": payload["title"],
                            "mode": payload["exam_type"],
                            "is_full_mock": res["is_full_mock"],
                            "col1_score": res["col1_language"],
                            "col2_score": res["col2_reading"],
                            "col3_score": res["col3_listening"],
                            "total_180": res["total_180"],
                            "correct": res["total_correct"],
                            "total": res["total_questions"],
                            "passed": res["passed"],
                            "completed_at": utc_now_str(),
                        }
                    )
                    st.rerun()

    # Right Column: Mazii 5-Column Question Status Map grouped by section
    with right_col:
        legend_html = (
            '<span class="mz-badge mz-badge-green">Đúng</span> '
            '<span class="mz-badge mz-badge-red">Sai / Bỏ trống</span>'
            if submitted
            else '<span class="mz-badge mz-badge-blue">Đã làm</span> '
            '<span class="mz-badge">Chưa làm</span>'
        )
        render_html(f"""
            <div class="mz-map-card" style="padding:10px 14px;">
                <div style="font-size:12px;font-weight:700;color:#475569;margin-bottom:6px;">
                    Bản đồ câu hỏi ({total_answered}/{total_q})
                </div>
                <div>{legend_html}</div>
            </div>
            """)

        for s in sections:
            sc = s["section_code"]
            cells_html = []
            s_ans_cnt = 0
            s_cor_cnt = 0
            for q in s["questions"]:
                qid = int(q["id"])
                sel = answers.get(qid)
                if sel is not None:
                    s_ans_cnt += 1
                if submitted:
                    ok = (
                        sel is not None
                        and q.get("correct_option") is not None
                        and int(sel) == int(q["correct_option"])
                    )
                    if ok:
                        s_cor_cnt += 1
                    cls = "mz-map-cell mz-map-correct" if ok else "mz-map-cell mz-map-wrong"
                else:
                    cls = "mz-map-cell mz-map-answered" if sel is not None else "mz-map-cell"
                cells_html.append(f'<div class="{cls}">{q["question_number"]}</div>')

            sec_stat = (
                f"{s_cor_cnt}/{len(s['questions'])} đúng"
                if submitted
                else f"{s_ans_cnt}/{len(s['questions'])}"
            )
            active_border = "border:1.5px solid #1d6ae5;" if sc == active_sec_code else ""
            render_html(f"""
                <div class="mz-map-card" style="{active_border}">
                    <div class="mz-map-title">
                        <span>{html.escape(section_title_ja(sc))}</span>
                        <span style="font-size:11.5px;color:#1565c0;font-weight:700;">{sec_stat}</span>
                    </div>
                    <div class="mz-map-grid">{"".join(cells_html)}</div>
                </div>
                """)


def render_exams_page() -> None:
    active_exam_id = st.session_state.get("active_exam_id")
    if active_exam_id is not None:
        _render_live_exam(int(active_exam_id))
    else:
        _render_exam_picker()
