"""KanjiVG colorful numbered stroke order SVG renderer matching Mazii aesthetics."""

from __future__ import annotations

import html
import re
from typing import Optional

STROKE_COLORS = [
    "#2563eb",  # royal blue
    "#ef4444",  # coral red
    "#1e293b",  # dark ink
    "#16a34a",  # emerald
    "#7c3aed",  # violet
    "#d97706",  # amber
]

_START_PT_RE = re.compile(r"[Mm]\s*(-?\d+(?:\.\d+)?)[,\s]+(-?\d+(?:\.\d+)?)")


def _extract_start_point(d: str) -> Optional[tuple[float, float]]:
    m = _START_PT_RE.search(d)
    if not m:
        return None
    try:
        return float(m.group(1)), float(m.group(2))
    except ValueError:
        return None


def build_kanji_stroke_svg_html(
    literal: str,
    svg_paths: list[str],
    visible_strokes: Optional[int] = None,
    size_px: int = 210,
) -> str:
    """Render Mazii-style KanjiVG stroke diagram with dashed crosshairs and numbered colorful strokes."""
    total = len(svg_paths)
    if total == 0:
        safe_lit = html.escape(literal)
        return (
            f'<div class="mz-kanji-box" style="width:{size_px}px;height:{size_px}px;">'
            f'<span style="font-family:\'Noto Sans JP\',sans-serif;font-size:96px;font-weight:700;color:#1e293b;">'
            f"{safe_lit}</span></div>"
        )

    shown = total if visible_strokes is None else max(1, min(total, int(visible_strokes)))

    ghost_parts = [
        f'<path d="{html.escape(d, quote=True)}" fill="none" stroke="#dbe4f0" '
        f'stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round" />'
        for d in svg_paths
    ]

    stroke_parts: list[str] = []
    label_parts: list[str] = []
    for idx, d in enumerate(svg_paths[:shown]):
        color = STROKE_COLORS[idx % len(STROKE_COLORS)]
        width = "5.0" if idx == shown - 1 and shown < total else "4.3"
        stroke_parts.append(
            f'<path d="{html.escape(d, quote=True)}" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" />'
        )
        pt = _extract_start_point(d)
        if pt is not None:
            # Show all numbers for <=12 strokes, or smart subset + current stroke for dense kanji
            show_num = total <= 12 or shown <= 12 or idx < 5 or idx == shown - 1
            if show_num:
                x = max(5.0, min(98.0, pt[0] - 4.0))
                y = max(9.0, min(104.0, pt[1] - 2.0))
                label_parts.append(
                    f'<text x="{x:.1f}" y="{y:.1f}" font-size="7.4" font-weight="700" '
                    f'font-family="Inter,sans-serif" fill="{color}">{idx + 1}</text>'
                )

    svg = (
        f'<div class="mz-kanji-box" style="width:{size_px}px;height:{size_px}px;">'
        f'<svg viewBox="0 0 109 109" width="{size_px - 18}" height="{size_px - 18}" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Thứ tự nét viết {html.escape(literal)}">'
        f'<line x1="54.5" y1="0" x2="54.5" y2="109" stroke="#cbd5e1" stroke-dasharray="4 4" stroke-width="0.9" />'
        f'<line x1="0" y1="54.5" x2="109" y2="54.5" stroke="#cbd5e1" stroke-dasharray="4 4" stroke-width="0.9" />'
        f'{"".join(ghost_parts)}'
        f'{"".join(stroke_parts)}'
        f'{"".join(label_parts)}'
        f"</svg>"
        f'<span class="mz-kanji-counter">{shown}/{total} nét</span>'
        f"</div>"
    )
    return svg
