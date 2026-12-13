"""ชิ้นส่วนหน้าตาที่ใช้ซ้ำทั้งแดชบอร์ด — ทำตาม DESIGN.md

การ์ดตัวเลขเป็น CSS grid ก้อนเดียว จึงเรียงใหม่เองเมื่อจอแคบลง (4 → 2 → 1 ใบ)
"""

from __future__ import annotations

import html
from dataclasses import dataclass

import streamlit as st

from . import fmt
from .config import ASSETS_DIR, SETTINGS
from .theme import CSS, DIRECTION, INK, STATUS

#: ไฟล์โลโก้ที่ร้านอัปโหลดเองจากหน้าข้อมูล (นามสกุลไหนก็ได้ในนี้)
LOGO_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp", ".svg")


def shop_logo_path():
    """ไฟล์โลโก้ที่ร้านอัปโหลดไว้ (ถ้ามี)"""
    for suffix in LOGO_SUFFIXES:
        path = ASSETS_DIR / f"shop-logo{suffix}"
        if path.exists():
            return path
    return None


def shop_logo_src() -> str:
    """ที่อยู่รูปโลโก้สำหรับใส่ใน <img> — ลิงก์จาก secrets หรือไฟล์ที่อัปโหลดไว้

    ไม่มีโลโก้ก็ไม่เป็นไร เมนูข้างจะแสดงแค่ชื่อร้านซึ่งดูดีอยู่แล้ว
    """
    if SETTINGS.shop_logo_url:
        return html.escape(SETTINGS.shop_logo_url, quote=True)
    path = shop_logo_path()
    if not path:
        return ""
    import base64  # noqa: PLC0415 — ใช้เฉพาะตอนมีไฟล์โลโก้จริง

    mime = "image/svg+xml" if path.suffix == ".svg" else f"image/{path.suffix.lstrip('.')}"
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def page_title(title: str, subtitle: str = "") -> None:
    st.markdown(f'<div class="rd-title">{html.escape(title)}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="rd-sub">{html.escape(subtitle)}</div>', unsafe_allow_html=True)


def headline(text_html: str) -> None:
    """ข้อสรุปของหน้า หนึ่งประโยค ใต้ชื่อหน้า — แทนกล่องสรุปท้ายหน้าแบบเดิม

    รับ HTML ที่ประกอบเองแล้ว ใช้ <b> เน้นตัวเลขที่เป็นคำตอบได้
    """
    st.markdown(f'<div class="rd-headline">{text_html}</div>', unsafe_allow_html=True)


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
    """

    label: str
    value: str
    delta: float | None = None
    note: str = ""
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
    return f'<div class="rd-kpi">{body}</div>'


def kpi_row(cards: list[Kpi], narrow: bool = False) -> None:
    """แถวการ์ดตัวเลข — ก้อน HTML เดียว จึงสูงเท่ากันและเรียงใหม่เองบนมือถือ

    narrow=True สำหรับแถวที่มีแค่ 2 ใบ จะได้ไม่ยืดเต็มความกว้างจนดูโหว่
    """
    klass = "rd-kpis rd-kpis-narrow" if narrow else "rd-kpis"
    st.markdown(f'<div class="{klass}">' + "".join(_kpi_html(c) for c in cards) + "</div>",
                unsafe_allow_html=True)


def card():
    """กล่องจัดกลุ่มเนื้อหา — ไม่มีกรอบ

    เคยเป็นการ์ดมีกรอบ แต่กรอบซ้อนกรอบทำให้หน้าดูรก รอบนี้เหลือการ์ดเฉพาะแถวตัวเลขบนสุด
    """
    return st.container(border=False)


def style_numbers(frame, direction_cols: list[str] | None = None,
                  right_cols: list[str] | None = None):
    """จัดรูปแบบตาราง: ตัวเลขชิดขวา และคอลัมน์ขึ้น/ลงมีสีเขียว/แดง

    ใช้ทุกตารางที่มีตัวเลข เพื่อให้หลักตรงกันและอ่านทิศทางได้โดยไม่ต้องเพ่ง
    """
    direction_cols = [c for c in (direction_cols or []) if c in frame.columns]
    right_cols = [c for c in (right_cols or []) if c in frame.columns]

    def tone(value) -> str:
        text = str(value)
        if text.startswith("+"):
            return f"color: {DIRECTION['up']}; font-weight: 600; text-align: right"
        if text.startswith("-"):
            return f"color: {DIRECTION['down']}; font-weight: 600; text-align: right"
        return "text-align: right"

    styled = frame.style
    if direction_cols:
        styled = styled.map(tone, subset=direction_cols)
    if right_cols:
        styled = styled.set_properties(subset=right_cols, **{"text-align": "right"})
    return styled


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
