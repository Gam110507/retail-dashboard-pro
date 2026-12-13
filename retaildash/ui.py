"""ชิ้นส่วนหน้าตาที่ใช้ซ้ำทั้งแดชบอร์ด (การ์ดตัวเลข หัวข้อ ป้ายสถานะ กล่องข้อความ)"""

from __future__ import annotations

import html

import streamlit as st

from . import fmt
from .theme import CSS, INK, SERIES, STATUS


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def page_title(title: str, subtitle: str = "") -> None:
    st.markdown(f'<div class="rd-title">{html.escape(title)}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="rd-sub">{html.escape(subtitle)}</div>', unsafe_allow_html=True)


def section(title: str, note: str = "") -> None:
    st.markdown(f'<div class="rd-section">{html.escape(title)}</div>', unsafe_allow_html=True)
    if note:
        st.markdown(f'<div class="rd-section-note">{html.escape(note)}</div>', unsafe_allow_html=True)


def kpi(label: str, value: str, delta: float | None = None, delta_label: str = "เทียบช่วงก่อน",
        foot: str = "", good_when_up: bool = True) -> None:
    """การ์ดตัวเลขหลัก — ลูกศรกับสีบอกทิศทาง และมีข้อความกำกับเสมอ ไม่ใช้สีอย่างเดียว"""
    if delta is None:
        delta_html = f'<div class="rd-kpi-foot">{html.escape(foot or "—")}</div>'
    else:
        up = delta >= 0
        good = up if good_when_up else not up
        color = STATUS["good"] if good else STATUS["critical"]
        arrow = "▲" if up else "▼"
        delta_html = (
            f'<div class="rd-kpi-delta" style="color:{color}">{arrow} {fmt.pct(abs(delta))}'
            f'<span style="color:{INK["secondary"]};font-weight:500"> {html.escape(delta_label)}</span></div>'
        )
        if foot:
            delta_html += f'<div class="rd-kpi-foot">{html.escape(foot)}</div>'

    st.markdown(
        f'<div class="rd-kpi"><div class="rd-kpi-label">{html.escape(label)}</div>'
        f'<div class="rd-kpi-value">{html.escape(value)}</div>{delta_html}</div>',
        unsafe_allow_html=True,
    )


def pill(text: str, kind: str = "good") -> str:
    color = STATUS.get(kind, SERIES[0])
    icons = {"good": "✓", "warning": "!", "critical": "✕", "serious": "!"}
    return (f'<span class="rd-pill" style="color:{color};border-color:{color};'
            f'background:{color}14">{icons.get(kind, "•")} {html.escape(text)}</span>')


def note(text_html: str) -> None:
    """กล่องข้อความอธิบาย — รับ HTML ที่ประกอบเองแล้ว (ใช้ <b> เน้นตัวเลขได้)"""
    st.markdown(f'<div class="rd-note">{text_html}</div>', unsafe_allow_html=True)


def spacer(height: int = 12) -> None:
    st.markdown(f'<div style="height:{height}px"></div>', unsafe_allow_html=True)
