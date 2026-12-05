"""Học tập & FlashCard page — Mastery Cards, Decks, Iconic Mazii Royal-Blue FlashCard, and Vocab Bank."""

from __future__ import annotations

import html
import math
import random
from typing import Any

import streamlit as st

from streamlit_ui.styles import render_html

from streamlit_ui.audio_tts import render_vocab_pronunciation
from streamlit_ui.db import (
    VOCAB_DECKS,
    apply_flashcard_rating,
    fetch_vocab_cards,
    get_vocab_summary,
    toggle_saved_vocab,
)

MASTERY_FILTERS = [
    ("all", "Tất cả mức độ"),
    ("unlearned", "Chưa thuộc"),
    ("fuzzy", "Thuộc lơ mơ"),
    ("familiar", "Thuộc kha khá"),
    ("mastered", "Thuộc lâu lâu"),
]


def _start_flashcard_deck(
    deck_id: str,
    mastery: str = "all",
    batch_size: int = 20,
    shuffle: bool = False,
    sync_widgets: bool = True,
) -> None:
    st.session_state["fc_deck_id"] = deck_id
    st.session_state["fc_mastery"] = mastery
    st.session_state["fc_batch_size"] = batch_size
    if sync_widgets:
        st.session_state["fc_deck_selector"] = deck_id
        st.session_state["fc_mastery_selector"] = mastery
        st.session_state["fc_batch_selector"] = batch_size
    _, cards = fetch_vocab_cards(deck_id=deck_id, mastery=mastery, limit=batch_size, offset=0)
    if shuffle:
        random.shuffle(cards)
    st.session_state["fc_cards"] = cards
    st.session_state["fc_index"] = 0
    st.session_state["fc_flipped"] = False
    st.session_state["fc_history"] = []
    st.session_state["study_subtab"] = "flashcard"


def _render_notebooks_overview() -> None:
    summary = get_vocab_summary()
    buckets = summary["buckets"]
    deck_counts = summary["deck_counts"]

    # Tổng quan card + 4 Mazii Left-Color-Bar Mastery Cards
    oc1, oc2 = st.columns([3.0, 1.15], gap="medium")
    with oc1:
        render_html(f"""
            <div style="padding:4px 0;">
                <span style="font-size:17px;font-weight:800;color:#0f172a;">Tổng quan học tập</span>
                <span style="font-size:13px;color:#64748b;margin-left:10px;">
                    Học lặp lại ngắt quãng (SM-2) · Tổng {summary['total']:,} từ vựng N3
                </span>
            </div>
            """)
    with oc2:
        if st.button("▶ Ôn tập FlashCard ngay", key="study_quick_start_fc", type="primary", width="stretch"):
            _start_flashcard_deck(
                st.session_state.get("fc_deck_id", "bosung"),
                mastery="all",
                batch_size=20,
            )
            st.rerun()

    mcols = st.columns(4, gap="medium")
    mastery_specs = [
        ("Chưa thuộc", buckets["unlearned"], "#ef4444", "unlearned"),
        ("Thuộc lơ mơ", buckets["fuzzy"], "#f59e0b", "fuzzy"),
        ("Thuộc kha khá", buckets["familiar"], "#2563eb", "familiar"),
        ("Thuộc lâu lâu", buckets["mastered"], "#16a34a", "mastered"),
    ]
    for col, (label, val, bar_color, _mkey) in zip(mcols, mastery_specs):
        with col:
            render_html(f"""
                <div class="mz-mastery-card">
                    <div class="mz-mastery-bar" style="background:{bar_color};"></div>
                    <div>
                        <div class="mz-mastery-label">{label}</div>
                        <div class="mz-mastery-val">{val:,} <span style="font-size:13px;font-weight:600;color:#64748b;">từ</span></div>
                    </div>
                </div>
                """)

    render_html("<div style='height:14px;'></div>")
    render_html("""
        <div style="margin-bottom:10px;">
            <span style="font-size:17px;font-weight:800;color:#0f172a;">📒 Danh sách sổ tay &amp; Bộ thẻ từ vựng N3</span>
        </div>
        """)

    # 3-column Mazii notebook deck grid
    for r_start in range(0, len(VOCAB_DECKS), 3):
        cols = st.columns(3, gap="medium")
        for c_i in range(3):
            idx = r_start + c_i
            if idx >= len(VOCAB_DECKS):
                continue
            deck = VOCAB_DECKS[idx]
            cnt = deck_counts.get(deck["id"], 0)
            with cols[c_i]:
                render_html(f"""
                    <div class="mz-deck-card">
                        <div class="mz-deck-title">
                            <span style="display:inline-flex;align-items:center;justify-content:center;
                                         width:26px;height:26px;border-radius:7px;background:#fef3c7;font-size:14px;">📒</span>
                            <span>{html.escape(deck['name'])}</span>
                        </div>
                        <div class="mz-deck-sub">{html.escape(deck['subtitle'])}</div>
                        <div style="margin-top:10px;display:flex;justify-content:space-between;align-items:center;">
                            <span style="font-size:13px;font-weight:700;color:#1565c0;">{cnt:,} từ</span>
                            <span class="mz-badge">JLPT N3</span>
                        </div>
                    </div>
                    """)
                if st.button(
                    "Học FlashCard",
                    key=f"open_deck_{deck['id']}",
                    type="primary" if deck["id"] in ("bosung", "all") else "secondary",
                    disabled=(cnt == 0),
                    width="stretch",
                ):
                    _start_flashcard_deck(deck["id"], mastery="all", batch_size=20)
                    st.rerun()


def _render_flashcard_study() -> None:
    deck_names = {d["id"]: d["name"] for d in VOCAB_DECKS}
    mastery_names = {k: v for k, v in MASTERY_FILTERS}

    cur_deck = st.session_state.get("fc_deck_id", "bosung")
    cur_mastery = st.session_state.get("fc_mastery", "all")
    cur_batch = int(st.session_state.get("fc_batch_size", 20))

    st.session_state.setdefault("fc_deck_selector", cur_deck if cur_deck in deck_names else "bosung")
    st.session_state.setdefault("fc_mastery_selector", cur_mastery if cur_mastery in mastery_names else "all")
    st.session_state.setdefault("fc_batch_selector", cur_batch if cur_batch in (10, 20, 30, 50) else 20)

    # Deck & session controls
    c1, c2, c3, c4 = st.columns([2.0, 1.3, 1.0, 1.0], gap="small")
    with c1:
        new_deck = st.selectbox(
            "Bộ thẻ",
            options=[d["id"] for d in VOCAB_DECKS],
            format_func=lambda k: deck_names[k],
            key="fc_deck_selector",
        )
    with c2:
        new_mastery = st.selectbox(
            "Mức độ nhớ",
            options=[k for k, _ in MASTERY_FILTERS],
            format_func=lambda k: mastery_names[k],
            key="fc_mastery_selector",
        )
    with c3:
        new_batch = st.selectbox(
            "Số thẻ",
            options=[10, 20, 30, 50],
            key="fc_batch_selector",
        )
    with c4:
        render_html("<div style='height:27px;'></div>")
        shuffle_clicked = st.button("🔀 Trộn thẻ", key="fc_shuffle_btn", width="stretch")

    if (
        "fc_cards" not in st.session_state
        or new_deck != cur_deck
        or new_mastery != cur_mastery
        or new_batch != cur_batch
        or shuffle_clicked
    ):
        _start_flashcard_deck(
            new_deck,
            mastery=new_mastery,
            batch_size=new_batch,
            shuffle=shuffle_clicked,
            sync_widgets=False,
        )

    cards: list[dict[str, Any]] = st.session_state.get("fc_cards", [])
    if not cards:
        st.info(
            f"Bộ thẻ **{deck_names.get(new_deck, new_deck)}** ({mastery_names.get(new_mastery, new_mastery)}) hiện chưa có thẻ nào. "
            "Hãy chọn bộ thẻ khác hoặc lưu thêm từ trong Kho từ vựng / Tra cứu."
        )
        return

    idx = int(st.session_state.get("fc_index", 0))
    total = len(cards)

    # Session completion summary
    if idx >= total:
        render_html(f"""
            <div class="mz-fc-frame">
                <div class="mz-fc-inner">
                    <div style="font-size:48px;margin-bottom:8px;">🎉</div>
                    <div style="font-size:22px;font-weight:800;color:#1565c0;">
                        Hoàn thành {total}/{total} thẻ FlashCard!
                    </div>
                    <div style="font-size:14px;color:#475569;margin-top:8px;">
                        Bộ thẻ: <strong>{html.escape(deck_names.get(new_deck, ''))}</strong> · Tiến độ SM-2 đã được cập nhật.
                    </div>
                </div>
            </div>
            """)
        r1, r2, r3 = st.columns([1.2, 1.4, 1.2])
        with r2:
            if st.button("🔄 Học lại lượt mới (Trộn thẻ)", type="primary", width="stretch"):
                _start_flashcard_deck(new_deck, mastery=new_mastery, batch_size=new_batch, shuffle=True)
                st.rerun()
        return

    card = cards[idx]
    flipped = bool(st.session_state.get("fc_flipped", False))
    history: list[int] = st.session_state.setdefault("fc_history", [])

    # Top progress header
    render_html(f"""
        <div style="text-align:center;margin:4px 0 6px 0;">
            <span style="font-size:15px;font-weight:800;color:#1d6ae5;">FlashCard</span>
            <span style="font-size:15px;font-weight:700;color:#334155;"> - {idx + 1}/{total}</span>
            <span class="mz-badge mz-badge-blue" style="margin-left:8px;">{html.escape(deck_names.get(new_deck, ''))}</span>
        </div>
        """)
    st.progress((idx + 1) / total)

    # Iconic Centered Mazii Royal-Blue Patterned-Border FlashCard
    hv_html = (
        f'<div class="mz-fc-hv">「 {html.escape(card["han_viet"].upper())} 」</div>'
        if card["han_viet"]
        else ""
    )
    reading_html = (
        f'<div class="mz-fc-reading">「 {html.escape(card["reading_kana"])} 」</div>'
        if card["reading_kana"] and card["reading_kana"] != card["word_ja"]
        else ""
    )

    if not flipped:
        inner_html = f"""
            <div class="mz-fc-word">{html.escape(card['word_ja'])}</div>
            {hv_html}
            {reading_html}
            <div style="margin-top:16px;font-size:12.5px;color:#94a3b8;">
                Nhấn nút <strong>Lật thẻ</strong> bên dưới để xem nghĩa &amp; ví dụ
            </div>
            <span class="mz-fc-watermark">mあzii</span>
        """
    else:
        ex_html = ""
        if card["example_ja"] or card["example_vi"]:
            ex_html = f"""
                <div class="mz-fc-example">
                    <div style="font-size:11px;font-weight:700;color:#1565c0;margin-bottom:4px;">VÍ DỤ</div>
                    <div style="font-family:'Noto Sans JP',sans-serif;font-weight:600;color:#0f172a;">
                        {html.escape(card['example_ja'])}
                    </div>
                    <div style="color:#475569;margin-top:3px;">
                        {html.escape(card['example_vi'])}
                    </div>
                </div>
            """
        en_html = (
            f'<div style="font-size:12.5px;color:#64748b;margin-bottom:10px;">{html.escape(card["meaning_en"])}</div>'
            if card["meaning_en"]
            else ""
        )
        inner_html = f"""
            <div style="font-family:'Noto Sans JP',sans-serif;font-size:28px;font-weight:700;color:#1d6ae5;margin-bottom:4px;">
                {html.escape(card['word_ja'])}
            </div>
            {hv_html}
            {reading_html}
            <div style="width:60px;height:2px;background:#e2e8f0;margin:10px auto 12px auto;"></div>
            <div class="mz-fc-meaning">{html.escape(card['meaning_vi'] or card['meaning_en'] or '—')}</div>
            {en_html}
            {ex_html}
            <span class="mz-fc-watermark">mあzii</span>
        """

    render_html(f'<div class="mz-fc-frame"><div class="mz-fc-inner">{inner_html}</div></div>')

    # Centered Flip + Save + Audio Bar
    _, mid_col, _ = st.columns([0.85, 2.3, 0.85])
    with mid_col:
        fc_a, fc_b = st.columns([1.4, 1.0], gap="small")
        with fc_a:
            flip_label = "🔄 Lật lại mặt trước" if flipped else "🔄 Lật thẻ xem nghĩa"
            if st.button(flip_label, key=f"fc_flip_{card['id']}_{idx}", type="primary", width="stretch"):
                st.session_state["fc_flipped"] = not flipped
                st.rerun()
        with fc_b:
            saved_lbl = "★ Đã lưu sổ tay" if card["is_user_saved"] else "☆ Lưu sổ tay"
            if st.button(saved_lbl, key=f"fc_save_{card['id']}_{idx}", width="stretch"):
                new_saved = toggle_saved_vocab(card["id"], card["is_user_saved"])
                card["is_user_saved"] = new_saved
                st.rerun()

        # Audio pronunciation (local MP3 if present, else cached gTTS + Web Speech JA)
        render_vocab_pronunciation(
            word_ja=card["word_ja"],
            reading_kana=card["reading_kana"],
            audio_path=card.get("audio_path"),
            key_prefix=f"fc_{card['id']}",
        )

        # 4 Mazii Rating Buttons (Undo / Chưa thuộc / Lơ mơ / Đã thuộc)
        render_html("<div style='height:4px;'></div>")
        r1, r2, r3, r4 = st.columns(4, gap="small")
        with r1:
            if st.button("↩ Hoàn tác", key=f"fc_undo_{idx}", disabled=(len(history) == 0), width="stretch"):
                prev_idx = history.pop()
                st.session_state["fc_index"] = prev_idx
                st.session_state["fc_flipped"] = False
                st.rerun()
        with r2:
            if st.button("✖ Chưa thuộc", key=f"fc_hard_{card['id']}_{idx}", width="stretch"):
                apply_flashcard_rating(card["id"], quality=1, current_reps=card["srs_repetitions"])
                history.append(idx)
                st.session_state["fc_index"] = idx + 1
                st.session_state["fc_flipped"] = False
                st.rerun()
        with r3:
            if st.button("❓ Lơ mơ", key=f"fc_fuzzy_{card['id']}_{idx}", width="stretch"):
                apply_flashcard_rating(card["id"], quality=3, current_reps=card["srs_repetitions"])
                history.append(idx)
                st.session_state["fc_index"] = idx + 1
                st.session_state["fc_flipped"] = False
                st.rerun()
        with r4:
            if st.button("✔ Đã thuộc", key=f"fc_easy_{card['id']}_{idx}", type="primary", width="stretch"):
                apply_flashcard_rating(card["id"], quality=5, current_reps=card["srs_repetitions"])
                history.append(idx)
                st.session_state["fc_index"] = idx + 1
                st.session_state["fc_flipped"] = False
                st.rerun()


def _render_vocab_directory() -> None:
    deck_names = {d["id"]: d["name"] for d in VOCAB_DECKS}
    c1, c2 = st.columns([2.2, 1.3], gap="medium")
    with c1:
        q = st.text_input(
            "Tìm từ vựng N3",
            placeholder="Nhập Kanji, Hiragana, Hán Việt hoặc nghĩa tiếng Việt...",
            label_visibility="collapsed",
            key="vocab_dir_q",
        )
    with c2:
        deck_id = st.selectbox(
            "Chọn bộ từ",
            options=[d["id"] for d in VOCAB_DECKS],
            format_func=lambda k: deck_names[k],
            label_visibility="collapsed",
            key="vocab_dir_deck",
        )

    page_size = 20
    cur_page = max(1, int(st.session_state.get("vocab_dir_page", 1)))
    total, cards = fetch_vocab_cards(
        deck_id=deck_id,
        query=q,
        limit=page_size,
        offset=(cur_page - 1) * page_size,
    )
    total_pages = max(1, math.ceil(total / page_size))
    if cur_page > total_pages:
        cur_page = 1
        st.session_state["vocab_dir_page"] = 1

    st.caption(f"Hiển thị {len(cards)} / {total:,} từ vựng (Trang {cur_page}/{total_pages})")

    if not cards:
        st.info("Không có từ vựng nào khớp với bộ lọc.")
        return

    for card in cards:
        with st.container(border=True):
            v1, v2 = st.columns([3.5, 1.0], gap="small")
            with v1:
                hv = (
                    f'<span class="mz-badge mz-badge-amber">{html.escape(card["han_viet"].upper())}</span>'
                    if card["han_viet"]
                    else ""
                )
                reading = (
                    f'<span style="font-family:\'Noto Sans JP\',sans-serif;font-size:13.5px;color:#64748b;">'
                    f'{html.escape(card["reading_kana"])}</span>'
                    if card["reading_kana"]
                    else ""
                )
                ex_line = (
                    f'<div style="font-size:12.5px;color:#475569;margin-top:6px;background:#f8fafc;padding:6px 10px;border-radius:8px;">'
                    f'<span style="font-family:\'Noto Sans JP\',sans-serif;">{html.escape(card["example_ja"])}</span>'
                    f'<br/><span>{html.escape(card["example_vi"])}</span></div>'
                    if card["example_ja"]
                    else ""
                )
                render_html(f"""
                    <div style="display:flex;align-items:baseline;flex-wrap:wrap;gap:8px;">
                        <span style="font-family:'Noto Sans JP',sans-serif;font-size:20px;font-weight:700;color:#1d6ae5;">
                            {html.escape(card['word_ja'])}
                        </span>
                        {reading}
                        {hv}
                    </div>
                    <div style="font-size:14px;font-weight:600;color:#0f172a;margin-top:4px;">
                        {html.escape(card['meaning_vi'] or card['meaning_en'])}
                    </div>
                    {ex_line}
                    """)
            with v2:
                saved_lbl = "★ Đã lưu" if card["is_user_saved"] else "☆ Lưu"
                if st.button(saved_lbl, key=f"dir_save_{card['id']}", width="stretch"):
                    toggle_saved_vocab(card["id"], card["is_user_saved"])
                    st.rerun()

    if total_pages > 1:
        p1, p2, p3 = st.columns([1, 2, 1])
        with p1:
            if st.button("← Trang trước", key="vdir_prev", disabled=(cur_page <= 1), width="stretch"):
                st.session_state["vocab_dir_page"] = cur_page - 1
                st.rerun()
        with p2:
            render_html(f"<div style='text-align:center;padding-top:6px;font-weight:600;color:#475569;'>"
                f"Trang {cur_page} / {total_pages}</div>")
        with p3:
            if st.button("Trang sau →", key="vdir_next", disabled=(cur_page >= total_pages), width="stretch"):
                st.session_state["vocab_dir_page"] = cur_page + 1
                st.rerun()


def render_study_page() -> None:
    render_html("""
        <div class="mz-header">
            <div>
                <div class="mz-header-title">📚 Học tập &amp; FlashCard</div>
                <div class="mz-header-sub">
                    Sổ tay từ vựng JLPT N3 theo phương pháp lặp lại ngắt quãng (SM-2) với thẻ FlashCard chuẩn Mazii
                </div>
            </div>
        </div>
        """)

    if "study_subtab" not in st.session_state:
        st.session_state["study_subtab"] = "overview"

    tabs = [
        ("overview", "📒 Sổ tay & Tổng quan"),
        ("flashcard", "🃏 FlashCard"),
        ("vocab", "📖 Kho từ vựng N3"),
    ]
    tcols = st.columns(3, gap="small")
    for idx, (tid, label) in enumerate(tabs):
        with tcols[idx]:
            if st.button(
                label,
                key=f"study_tab_{tid}",
                type="primary" if st.session_state["study_subtab"] == tid else "secondary",
                width="stretch",
            ):
                st.session_state["study_subtab"] = tid
                st.rerun()

    render_html("<div style='height:8px;'></div>")

    active = st.session_state["study_subtab"]
    if active == "overview":
        _render_notebooks_overview()
    elif active == "flashcard":
        _render_flashcard_study()
    else:
        _render_vocab_directory()
