"""ชิ้นส่วนหน้าตาที่ใช้ซ้ำทั้งแดชบอร์ด — ทำตาม DESIGN.md

การ์ดตัวเลขเป็น CSS grid ก้อนเดียว จึงเรียงใหม่เองเมื่อจอแคบลง (4 → 2 → 1 ใบ)
"""

from __future__ import annotations

import html
from dataclasses import dataclass

import streamlit as st

from . import fmt
from .theme import CSS, DIRECTION, INK, STATUS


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


def caption(text: str) -> None:
    """บรรทัดเล็กใต้กราฟ — บอกวิธีอ่านหรือข้อสรุปสั้น ๆ"""
    st.markdown(f'<div class="rd-caption">{html.escape(text)}</div>', unsafe_allow_html=True)


@dataclass
class Kpi:
    """การ์ดตัวเลขหนึ่งใบ

    label   ป้ายกำกับสั้น ๆ
    value   ตัวเลขใหญ่ (จัดรูปแบบมาแล้ว)
    delta   สัดส่วนการเปลี่ยนแปลง เช่น 0.082 = +8.2% (None = ไม่แสดง)
    note    ข้อความกำกับใต้ตัวเลขหรือใต้ลูกศร
    accent  ทำให้การ์ดใบนี้เป็นพื้นสีเน้นอ่อน ใช้ได้ใบเดียวต่อหนึ่งแถว
    """

    label: str
    value: str
    delta: float | None = None
    note: str = ""
    accent: bool = False
    good_when_up: bool = True
    tone: float | None = None   # ใส่ค่าบวก/ลบ เพื่อให้ตัวเลขใหญ่เป็นสีขึ้น/ลง
    text_value: bool = False    # ค่าเป็นข้อความ (เช่น ชื่อสินค้า) ใช้ขนาดเล็กลง


def _kpi_html(card: Kpi) -> str:
    style = ""
    if card.tone is not None:
        style = f' style="color:{DIRECTION["up"] if card.tone >= 0 else DIRECTION["down"]}"'
    klass = "rd-kpi-value is-text" if card.text_value else "rd-kpi-value"
    body = (f'<div class="rd-kpi-label">{html.escape(card.label)}</div>'
            f'<div class="{klass}"{style}>{html.escape(card.value)}</div>')
    if card.delta is not None:
        up = card.delta >= 0
        good = up if card.good_when_up else not up
        color = DIRECTION["up"] if good else DIRECTION["down"]
        arrow = "↑" if up else "↓"
        body += (f'<div class="rd-kpi-delta" style="color:{color}">{arrow} {fmt.pct(abs(card.delta))}'
                 + (f' <span>{html.escape(card.note)}</span>' if card.note else "") + "</div>")
    elif card.note:
        body += f'<div class="rd-kpi-meta">{html.escape(card.note)}</div>'
    return f'<div class="rd-kpi{" is-accent" if card.accent else ""}">{body}</div>'


def kpi_row(cards: list[Kpi]) -> None:
    """แถวการ์ดตัวเลข — ก้อน HTML เดียว จึงสูงเท่ากันและเรียงใหม่เองบนมือถือ"""
    st.markdown('<div class="rd-kpis">' + "".join(_kpi_html(c) for c in cards) + "</div>",
                unsafe_allow_html=True)


def card():
    """กล่องขาวครอบกราฟหนึ่งใบ — ใช้เป็น with ui.card(): เพื่อให้ทุกกราฟอยู่บนพื้นผิวเดียวกับการ์ดตัวเลข"""
    return st.container(border=True)


def pill(text: str, kind: str = "good") -> str:
    """ป้ายสถานะเล็ก ๆ พร้อมจุดสี — สีไม่ใช่ตัวบอกความหมายเพียงอย่างเดียว เพราะมีข้อความกำกับ"""
    color = STATUS.get(kind, INK["secondary"])
    return (f'<span class="rd-pill"><span class="rd-dot" style="background:{color}"></span>'
            f'{html.escape(text)}</span>')


def note(text_html: str) -> None:
    """กล่องสรุป — รับ HTML ที่ประกอบเองแล้ว (ใช้ <b> เน้นตัวเลขได้)"""
    st.markdown(f'<div class="rd-note">{text_html}</div>', unsafe_allow_html=True)


def spacer(height: int = 16) -> None:
    st.markdown(f'<div style="height:{height}px"></div>', unsafe_allow_html=True)
