"""ชิ้นส่วนหน้าตาที่ใช้ซ้ำทั้งแดชบอร์ด — ทำตาม DESIGN.md

การ์ดตัวเลขเป็น CSS grid ก้อนเดียว จึงเรียงใหม่เองเมื่อจอแคบลง (4 → 2 → 1 ใบ)
"""

from __future__ import annotations

import html
from dataclasses import dataclass

import pandas as pd
import streamlit as st

from . import branding, fmt
from .config import SETTINGS
from .theme import CSS, DIRECTION, INK, STATUS

@st.cache_data(ttl=300, show_spinner=False)
def _branding() -> tuple[str, str]:
    """อ่านโลโก้กับชื่อร้านจากฐานข้อมูลครั้งเดียวแล้วเก็บไว้ — ทุกหน้าใช้ค่าเดียวกัน"""
    return branding.logo_src(), branding.shop_name()


def shop_logo_src() -> str:
    """ที่อยู่รูปโลโก้สำหรับใส่ใน <img> · ไม่มีโลโก้ก็ไม่เป็นไร เมนูข้างจะแสดงแค่ชื่อร้าน"""
    return _branding()[0]


def shop_name() -> str:
    return _branding()[1]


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
        # ขึ้นเขียว ลงแดง ทุกการ์ด — เห็นปุ๊บรู้ปั๊บว่าดีขึ้นหรือแย่ลง
        color = DIRECTION["up"] if good else DIRECTION["down"]
        klass_d = "is-up" if good else "is-down"
        arrow = "↑" if up else "↓"
        body += (f'<div class="rd-kpi-delta"><b class="{klass_d}" style="color:{color}">{arrow} '
                 f'{fmt.pct(abs(card.delta))}</b>'
                 + (f'<span>{html.escape(card.note)}</span>' if card.note else "") + "</div>")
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


def table(frame, right_cols: list[str] | None = None,
          direction_cols: list[str] | None = None, max_height: int | None = None,
          hide_on_phone: list[str] | None = None,
          narrow_cols: list[str] | None = None,
          wrap_cols: list[str] | None = None) -> None:
    """ตารางอ่านง่ายแบบ HTML — ตัวเลขชิดขวาจริง ๆ และเลื่อนในกรอบตัวเองบนมือถือ

    ตารางสำเร็จรูปของ Streamlit วาดด้วย canvas จึงสั่งชิดขวาไม่ได้ และมีแถบเครื่องมือ
    ภาษาอังกฤษที่แก้คำไม่ได้ ตารางที่ตัวเลขสำคัญจึงวาดเอง
    """
    right = set(c for c in (right_cols or []) if c in frame.columns)
    # บนมือถือจอแคบ คอลัมน์รองซ่อนไว้ก่อน เหลือเฉพาะตัวที่ต้องตัดสินใจ
    hidden = set(c for c in (hide_on_phone or []) if c in frame.columns)
    direction = set(c for c in (direction_cols or []) if c in frame.columns)
    # คอลัมน์ที่มีแค่เลขหนึ่งถึงสองหลัก (เช่น อันดับ) บีบให้แคบ คอลัมน์สำคัญจะได้เข้าจอมือถือ
    narrow = set(c for c in (narrow_cols or []) if c in frame.columns)
    # คอลัมน์ที่ยอมให้ขึ้นบรรทัดใหม่เมื่อที่ไม่พอ (เช่น วันที่) ตารางจะได้ครบทุกช่องบนมือถือ
    wrap = set(c for c in (wrap_cols or []) if c in frame.columns)
    cols = list(frame.columns)

    def klass_of(c) -> str:
        parts = ["num"] if (c in right or c in direction) else []
        if c in hidden:
            parts.append("hide-sm")
        if c in narrow:
            parts.append("tight")
        if c in wrap:
            parts.append("wrap")
        return " ".join(parts)

    head = "".join(f'<th class="{klass_of(c)}">{html.escape(str(c))}</th>' for c in cols)
    rows = []
    for _, row in frame.iterrows():
        cells = []
        for c in cols:
            text = "" if pd.isna(row[c]) else str(row[c])
            klass = klass_of(c)
            if c in direction and text.startswith("+"):
                klass += " up"
            elif c in direction and text.startswith("-"):
                klass += " down"
            cells.append(f'<td class="{klass.strip()}">{html.escape(text)}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")

    style = f' style="max-height:{max_height}px"' if max_height else ""
    st.markdown(f'<div class="rd-table-wrap"{style}><table class="rd-table">'
                f"<thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>",
                unsafe_allow_html=True)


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
