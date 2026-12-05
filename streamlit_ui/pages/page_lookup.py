"""Tra cứu (Chi tiết từ) page — Instant search across 23,710 Vocab, 10,348 Kanji, and 415 N3 Grammar."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from streamlit_ui.styles import render_html

from streamlit_ui.audio_tts import render_vocab_pronunciation
from streamlit_ui.db import (
    init_user_state,
    load_related_vocab_for_kanji,
    load_sample_grammar_points,
    search_dictionary_cached,
    toggle_saved_vocab,
)
from streamlit_ui.kanji_svg import build_kanji_stroke_svg_html

QUICK_EXAMPLES = ["潔", "比較", "希望", "に対して", "nhật bản", "hy vọng"]


def _render_kanji_detail_card(kanji: dict[str, Any]) -> None:
    lit = kanji["literal"]
    svg_paths = kanji.get("svg_paths") or []
    total_strokes = len(svg_paths) or int(kanji.get("stroke_count") or 0)
    kun_str = "、 ".join(kanji.get("kunyomi") or []) or "—"
    on_str = "、 ".join(kanji.get("onyomi") or []) or "—"
    hv = (kanji.get("han_viet") or "").strip().upper()

    with st.container(border=True):
        # Top identity row
        hv_pill = (
            f'<span style="display:inline-block;margin-top:6px;padding:2px 10px;border-radius:6px;'
            f'background:#f8fafc;border:1px solid #cbd5e1;font-size:12.5px;font-weight:800;'
            f'color:#334155;letter-spacing:0.6px;">{html.escape(hv)}</span>'
            if hv
            else ""
        )
        render_html(f"""
            <div style="border-bottom:1px solid #f1f5f9;padding-bottom:12px;margin-bottom:14px;">
                <div style="font-size:13px;font-weight:700;color:#64748b;margin-bottom:6px;">
                    Chi tiết từ <span style="color:#1d6ae5;font-family:'Noto Sans JP',sans-serif;">{html.escape(lit)}</span>
                </div>
                <div class="mz-kanji-big">{html.escape(lit)}</div>
                {hv_pill}
            </div>
            """)

        left_col, right_col = st.columns([1.45, 1.0], gap="large")
        with left_col:
            radical = kanji.get("radical") or "—"
            jlpt = kanji.get("jlpt_level") or "N3"
            render_html(f"""
                <div style="margin-bottom:14px;">
                    <div style="font-size:14.5px;font-weight:800;color:#0f172a;margin-bottom:8px;">Phát âm</div>
                    <div style="margin-bottom:8px;">
                        <div style="font-size:12px;font-weight:700;color:#475569;">🔹 Kunyomi</div>
                        <div class="mz-kun" style="padding-left:16px;margin-top:2px;">{html.escape(kun_str)}</div>
                    </div>
                    <div>
                        <div style="font-size:12px;font-weight:700;color:#475569;">🔹 Onyomi</div>
                        <div class="mz-on" style="padding-left:16px;margin-top:2px;">{html.escape(on_str)}</div>
                    </div>
                </div>

                <div style="display:flex;flex-wrap:wrap;gap:18px;margin-bottom:14px;">
                    <div>
                        <span class="mz-badge">Số nét</span>
                        <div style="font-size:15px;font-weight:800;color:#0f172a;margin-top:4px;padding-left:4px;">{total_strokes}</div>
                    </div>
                    <div>
                        <span class="mz-badge">JLPT</span>
                        <div style="font-size:15px;font-weight:800;color:#0f172a;margin-top:4px;padding-left:4px;">{html.escape(jlpt)}</div>
                    </div>
                    <div>
                        <span class="mz-badge">Bộ thủ</span>
                        <div style="font-family:'Noto Sans JP',sans-serif;font-size:15px;font-weight:800;color:#0f172a;margin-top:4px;padding-left:4px;">{html.escape(radical)}</div>
                    </div>
                </div>

                <div style="border-top:1px solid #f1f5f9;padding-top:12px;">
                    <div style="font-size:14.5px;font-weight:800;color:#0f172a;margin-bottom:6px;">Nghĩa</div>
                    <ul style="margin:0;padding-left:20px;font-size:14.5px;color:#1e293b;line-height:1.65;">
                        <li><strong>{html.escape(kanji.get('meaning_vi') or kanji.get('meaning_en') or 'Chưa có nghĩa tiếng Việt')}</strong></li>
                        {f'<li style="font-size:13px;color:#64748b;">{html.escape(kanji["meaning_en"])}</li>' if kanji.get('meaning_en') and kanji.get('meaning_vi') else ''}
                    </ul>
                </div>
                """)

        with right_col:
            # Interactive stroke stepper (defaults to showing ALL colorful numbered strokes)
            visible_strokes = None
            if len(svg_paths) > 1:
                step_val = st.slider(
                    "Thứ tự nét viết (KanjiVG)",
                    min_value=1,
                    max_value=len(svg_paths),
                    value=len(svg_paths),
                    key=f"kanji_stroke_slider_{lit}",
                )
                visible_strokes = step_val
            svg_html = build_kanji_stroke_svg_html(
                literal=lit,
                svg_paths=svg_paths,
                visible_strokes=visible_strokes,
                size_px=216,
            )
            render_html(svg_html)

        # Related compound vocabulary
        related = load_related_vocab_for_kanji(lit, limit=10)
        if related:
            render_html(f"""
                <div style="border-top:1px solid #f1f5f9;margin-top:14px;padding-top:12px;">
                    <div style="font-size:13px;font-weight:800;color:#475569;text-transform:uppercase;letter-spacing:0.4px;margin-bottom:8px;">
                        Từ ghép liên quan ({len(related)})
                    </div>
                </div>
                """)
            for row_start in range(0, len(related), 2):
                rcols = st.columns(2, gap="small")
                for ci in range(2):
                    idx = row_start + ci
                    if idx >= len(related):
                        continue
                    v = related[idx]
                    hv_chip = (
                        f'<span class="mz-badge mz-badge-amber">{html.escape(v["han_viet"].upper())}</span>'
                        if v["han_viet"]
                        else ""
                    )
                    with rcols[ci]:
                        render_html(f"""
                            <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;
                                        padding:9px 12px;margin-bottom:6px;">
                                <div style="display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;">
                                    <span style="font-family:'Noto Sans JP',sans-serif;font-size:16px;font-weight:700;color:#1d6ae5;">
                                        {html.escape(v['word_ja'])}
                                    </span>
                                    <span style="font-family:'Noto Sans JP',sans-serif;font-size:12.5px;color:#64748b;">
                                        {html.escape(v['reading_kana'])}
                                    </span>
                                    {hv_chip}
                                </div>
                                <div style="font-size:13px;color:#334155;margin-top:3px;">
                                    {html.escape(v['meaning_vi'] or v['meaning_en'])}
                                </div>
                            </div>
                            """)


def _render_vocab_results(vocab_list: list[dict[str, Any]]) -> None:
    if not vocab_list:
        st.info("Không tìm thấy từ vựng phù hợp.")
        return

    state = init_user_state()
    for v in vocab_list:
        vid = int(v["id"])
        is_saved = bool(state.get("saved_vocab", {}).get(str(vid), v["is_user_saved"]))
        with st.container(border=True):
            c1, c2 = st.columns([3.4, 1.1], gap="small")
            with c1:
                hv = (
                    f'<span class="mz-badge mz-badge-amber">{html.escape(v["han_viet"].upper())}</span>'
                    if v["han_viet"]
                    else ""
                )
                jlpt = (
                    f'<span class="mz-badge mz-badge-blue">{html.escape(v["jlpt_level"])}</span>'
                    if v.get("jlpt_level")
                    else ""
                )
                ex_html = ""
                if v.get("example_ja") or v.get("example_vi"):
                    ex_html = (
                        f'<div style="margin-top:8px;background:#f8fafc;border:1px solid #e2e8f0;'
                        f'border-radius:9px;padding:8px 12px;font-size:13px;">'
                        f'<div style="font-family:\'Noto Sans JP\',sans-serif;font-weight:600;color:#0f172a;">'
                        f'{html.escape(v.get("example_ja", ""))}</div>'
                        f'<div style="color:#475569;margin-top:2px;">{html.escape(v.get("example_vi", ""))}</div>'
                        f"</div>"
                    )
                render_html(f"""
                    <div style="display:flex;align-items:baseline;flex-wrap:wrap;gap:8px;">
                        <span style="font-family:'Noto Sans JP',sans-serif;font-size:22px;font-weight:700;color:#1d6ae5;">
                            {html.escape(v['word_ja'])}
                        </span>
                        <span style="font-family:'Noto Sans JP',sans-serif;font-size:14px;color:#475569;">
                            {html.escape(v['reading_kana'])}
                        </span>
                        {hv} {jlpt}
                    </div>
                    <div style="font-size:15px;font-weight:600;color:#0f172a;margin-top:5px;">
                        {html.escape(v['meaning_vi'] or v['meaning_en'])}
                    </div>
                    {f'<div style="font-size:12.5px;color:#64748b;margin-top:2px;">{html.escape(v["meaning_en"])}</div>' if v.get('meaning_en') and v.get('meaning_vi') else ''}
                    {ex_html}
                    """)
            with c2:
                lbl = "★ Đã lưu sổ tay" if is_saved else "☆ Lưu sổ tay"
                if st.button(lbl, key=f"dict_save_{vid}", width="stretch"):
                    toggle_saved_vocab(vid, is_saved)
                    st.rerun()

            render_vocab_pronunciation(
                word_ja=v["word_ja"],
                reading_kana=v["reading_kana"],
                audio_path=v.get("audio_path"),
                key_prefix=f"dict_{vid}",
            )


def _render_grammar_results(grammar_list: list[dict[str, Any]]) -> None:
    if not grammar_list:
        st.info("Không tìm thấy mẫu ngữ pháp phù hợp.")
        return

    for g in grammar_list:
        with st.container(border=True):
            ex_items = []
            for ex in g.get("examples") or []:
                ex_items.append(
                    f"<div style='margin-top:6px;padding:7px 11px;background:#f8fafc;border-radius:8px;'>"
                    f"<div style='font-family:\"Noto Sans JP\",sans-serif;font-size:13.5px;font-weight:600;color:#0f172a;'>"
                    f"{html.escape(ex.get('ja', ''))}</div>"
                    f"<div style='font-size:13px;color:#475569;margin-top:2px;'>{html.escape(ex.get('vi', ''))}</div>"
                    f"</div>"
                )
            render_html(f"""
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                    <span style="font-family:'Noto Sans JP',sans-serif;font-size:19px;font-weight:700;color:#1d6ae5;">
                        {html.escape(g['pattern_ja'])}
                    </span>
                    <span class="mz-badge mz-badge-blue">{html.escape(g.get('jlpt_level') or 'N3')}</span>
                </div>
                <div style="font-size:15px;font-weight:700;color:#0f172a;margin-top:4px;">
                    {html.escape(g['meaning_vi'])}
                </div>
                {f"<div style='margin-top:8px;background:#eff6ff;border:1px solid #bfdbfe;border-radius:9px;padding:8px 12px;font-size:13px;color:#1e3a8a;'><strong>Cấu trúc:</strong> {html.escape(g['formation_rule'])}</div>" if g.get('formation_rule') else ''}
                {f"<div style='margin-top:8px;font-size:13.5px;color:#334155;line-height:1.65;'>{html.escape(g['explanation_vi'])}</div>" if g.get('explanation_vi') else ''}
                {''.join(ex_items)}
                """)


def render_lookup_page() -> None:
    render_html("""
        <div class="mz-header">
            <div>
                <div class="mz-header-title">🔍 Tra cứu · Chi tiết từ</div>
                <div class="mz-header-sub">
                    Tìm kiếm siêu tốc FTS5 trên <strong>23,710 từ vựng</strong> · <strong>10,348 Hán tự (KanjiVG)</strong> · <strong>415 mẫu ngữ pháp N3</strong>
                </div>
            </div>
        </div>
        """)

    if "lookup_search_box" not in st.session_state:
        st.session_state["lookup_search_box"] = "潔"
    if "lookup_tab" not in st.session_state:
        st.session_state["lookup_tab"] = "kanji"

    # Quick example chips
    qcols = st.columns(len(QUICK_EXAMPLES) + 1, gap="small")
    with qcols[0]:
        render_html(
            "<div style='padding-top:6px;font-size:12.5px;font-weight:700;color:#64748b;'>Gợi ý nhanh:</div>"
        )
    for i, sample in enumerate(QUICK_EXAMPLES, start=1):
        with qcols[i]:
            if st.button(sample, key=f"lookup_chip_{sample}", width="stretch"):
                st.session_state["lookup_search_box"] = sample
                if sample == "に対して":
                    st.session_state["lookup_tab"] = "grammar"
                elif sample in ("潔", "nhật bản"):
                    st.session_state["lookup_tab"] = "kanji"
                else:
                    st.session_state["lookup_tab"] = "vocab"
                st.rerun()

    query = st.text_input(
        "Nhập từ khóa tra cứu",
        placeholder="Nhập Kanji (潔), từ vựng (比較, kibou), Hán Việt (nhật bản), nghĩa Việt, hoặc ngữ pháp (に対して)...",
        label_visibility="collapsed",
        key="lookup_search_box",
    ).strip()

    results = search_dictionary_cached(query, limit=25) if query else {"vocab": [], "kanji": [], "grammar": []}
    v_list = results["vocab"]
    k_list = results["kanji"]
    g_list = results["grammar"]

    # Clean segmented tabs
    tab_defs = [
        ("vocab", f"Từ vựng ({len(v_list)})"),
        ("kanji", f"Hán tự ({len(k_list)})"),
        ("grammar", f"Ngữ pháp ({len(g_list) if query else 415})"),
    ]
    tcols = st.columns(3, gap="small")
    for idx, (tid, label) in enumerate(tab_defs):
        with tcols[idx]:
            if st.button(
                label,
                key=f"lookup_seg_{tid}",
                type="primary" if st.session_state["lookup_tab"] == tid else "secondary",
                width="stretch",
            ):
                st.session_state["lookup_tab"] = tid
                st.rerun()

    render_html("<div style='height:8px;'></div>")

    active_tab = st.session_state["lookup_tab"]
    if active_tab == "vocab":
        if not query:
            st.info("Nhập từ vựng tiếng Nhật, Romaji, Hán Việt hoặc nghĩa tiếng Việt vào ô tìm kiếm phía trên.")
        else:
            _render_vocab_results(v_list)
    elif active_tab == "kanji":
        if not k_list:
            st.info("Không tìm thấy chữ Hán phù hợp. Hãy thử gõ một chữ Kanji (vd: 潔, 比較) hoặc âm Hán Việt (vd: nhật bản).")
        else:
            selected_k = k_list[0]
            if len(k_list) > 1:
                pick_cols = st.columns(min(8, len(k_list)), gap="small")
                cur_lit = st.session_state.get("selected_kanji_lit", k_list[0]["literal"])
                valid_lits = [k["literal"] for k in k_list]
                if cur_lit not in valid_lits:
                    cur_lit = valid_lits[0]
                for i, kitem in enumerate(k_list[:8]):
                    with pick_cols[i]:
                        if st.button(
                            f"{kitem['literal']} ({kitem['han_viet'] or ''})",
                            key=f"pick_kanji_{kitem['literal']}_{i}",
                            type="primary" if kitem["literal"] == cur_lit else "secondary",
                            width="stretch",
                        ):
                            st.session_state["selected_kanji_lit"] = kitem["literal"]
                            st.rerun()
                selected_k = next((k for k in k_list if k["literal"] == cur_lit), k_list[0])
            _render_kanji_detail_card(selected_k)
    else:
        if not query:
            st.caption("Hiển thị 25 mẫu ngữ pháp JLPT N3 tiêu biểu (nhập từ khóa để lọc trong 415 mẫu):")
            _render_grammar_results(load_sample_grammar_points(25))
        else:
            _render_grammar_results(g_list)
