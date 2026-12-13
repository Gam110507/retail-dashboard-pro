"""ล็อกแอปด้วยรหัสผ่านเดียวของร้าน

ตั้งรหัสที่ `APP_PASSWORD` (st.secrets บน Streamlit Cloud หรือ environment variable)
**ไม่ตั้ง = เปิดได้เลย** ลิงก์ตัวอย่างผลงานจึงยังเปิดดูได้โดยไม่ต้องตั้งอะไร

ตรรกะการเทียบรหัสแยกออกจากการวาดหน้าจอ เพื่อให้ทดสอบได้โดยไม่ต้องมี Streamlit
"""

from __future__ import annotations

import hmac

from .config import SETTINGS

STATE_KEY = "_authed"


def is_enabled(password: str | None = None) -> bool:
    """ร้านนี้ตั้งรหัสผ่านไว้หรือยัง"""
    pw = SETTINGS.app_password if password is None else password
    return bool(pw and pw.strip())


def verify(given: str, expected: str | None = None) -> bool:
    """เทียบรหัสแบบไม่รั่วเวลา (ไม่ใช้ == ตรง ๆ)"""
    expected = SETTINGS.app_password if expected is None else expected
    if not is_enabled(expected):
        return True
    if not given:
        return False
    # เทียบเป็นไบต์ เพราะ compare_digest ไม่รับสตริงที่มีอักษรนอก ASCII (รหัสภาษาไทย)
    return hmac.compare_digest(given.strip().encode("utf-8"), expected.strip().encode("utf-8"))


def is_owner() -> bool:
    """คนที่เปิดอยู่ตอนนี้ใส่รหัสผ่านเข้ามาจริงไหม

    ใช้ซ่อนเครื่องมือที่ไม่ควรให้คนทั่วไปที่ได้ลิงก์ไปกดเล่น
    ไม่ได้ตั้งรหัสผ่านไว้ = ถือว่าเป็นลิงก์สาธารณะ จึงไม่ใช่เจ้าของร้าน
    """
    import streamlit as st  # noqa: PLC0415

    if not is_enabled():
        return False
    return bool(st.session_state.get(STATE_KEY))


def login_gate() -> bool:
    """ขวางหน้าแอปไว้จนกว่าจะใส่รหัสถูก — คืน True เมื่อผ่านแล้ว

    เรียกจาก app.py หลังใส่ CSS แล้ว จะได้หน้าตาเดียวกับแอป
    """
    import streamlit as st  # import ภายในฟังก์ชัน เพื่อให้เทสต์ฝั่งตรรกะไม่ต้องพึ่ง UI

    from . import ui

    if not is_enabled():
        return True
    if st.session_state.get(STATE_KEY):
        return True

    st.markdown(
        f'<div class="rd-login">'
        f'<div class="rd-login-brand">{ui.shop_name()}</div>'
        f'<div class="rd-login-sub">แดชบอร์ดยอดขาย · สำหรับเจ้าของร้านเท่านั้น</div>'
        f'</div>', unsafe_allow_html=True)

    with st.form("login", border=False):
        given = st.text_input("รหัสผ่านของร้าน", type="password",
                              placeholder="ใส่รหัสผ่านเพื่อเข้าดูยอดขาย")
        submitted = st.form_submit_button("เข้าสู่แดชบอร์ด", type="primary",
                                          use_container_width=True)

    if submitted:
        if verify(given):
            st.session_state[STATE_KEY] = True
            st.rerun()
        else:
            st.error("รหัสผ่านไม่ถูกต้อง ลองใหม่อีกครั้ง")
    return False
