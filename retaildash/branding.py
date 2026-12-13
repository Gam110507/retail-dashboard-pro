"""โลโก้และชื่อร้าน — เก็บในฐานข้อมูล ไม่ใช่ดิสก์

ทำไมต้องเก็บในฐานข้อมูล: บน Streamlit Cloud ดิสก์ของแอปถูกล้างทุกครั้งที่แอปหลับแล้วตื่น
หรือมีการ push โค้ดใหม่ ไฟล์ที่ร้านอัปโหลดไว้จึงหายเงียบ ๆ โดยที่ร้านไม่รู้ตัว
ส่วนฐานข้อมูล (Neon) อยู่คนละที่ จึงอยู่ถาวร

ลำดับความสำคัญ: ค่าใน Secrets (SHOP_LOGO_URL / SHOP_NAME) มาก่อนเสมอ
ถ้าไม่ได้ตั้งไว้จึงใช้ค่าที่ร้านตั้งเองจากหน้าข้อมูล แล้วค่อยตกมาที่ค่าเริ่มต้น
"""

from __future__ import annotations

import base64
import html
from pathlib import Path

from . import storage
from .config import ASSETS_DIR, SETTINGS

META_LOGO = "shop_logo"
META_NAME = "shop_name"

#: นามสกุลไฟล์โลโก้ที่รับ และชนิดรูปที่จะเขียนลงแท็ก <img>
LOGO_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
             ".webp": "image/webp", ".svg": "image/svg+xml"}

#: กันไฟล์ใหญ่เกินจนฐานข้อมูลอืด — โลโก้ร้านไม่ควรเกินเท่านี้อยู่แล้ว
MAX_LOGO_BYTES = 400_000

DEFAULT_SHOP_NAME = "ร้านบ้านสวนค้าปลีก"


def to_data_uri(data: bytes, filename: str) -> str:
    """แปลงไฟล์รูปเป็นข้อความชิ้นเดียว เก็บลงฐานข้อมูลได้เลย"""
    suffix = Path(filename).suffix.lower()
    if suffix not in LOGO_MIME:
        raise ValueError(f"ไฟล์โลโก้ต้องเป็น {' · '.join(sorted(LOGO_MIME))}")
    if len(data) > MAX_LOGO_BYTES:
        raise ValueError(f"ไฟล์ใหญ่เกินไป (เกิน {MAX_LOGO_BYTES // 1000} KB) "
                         "ลองย่อรูปก่อนอัปโหลด")
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:{LOGO_MIME[suffix]};base64,{encoded}"


def save_logo(data: bytes, filename: str, engine=None) -> str:
    uri = to_data_uri(data, filename)
    storage.set_meta(META_LOGO, uri, engine)
    return uri


def clear_logo(engine=None) -> None:
    storage.set_meta(META_LOGO, "", engine)
    for old in ASSETS_DIR.glob("shop-logo.*"):      # ของเก่าที่เคยเก็บลงดิสก์
        old.unlink(missing_ok=True)


def _meta(key: str, engine=None) -> str:
    """อ่านค่าจากฐานข้อมูลแบบไม่ให้แดชบอร์ดพังถ้าต่อฐานไม่ได้"""
    try:
        return (storage.get_meta(key, "", engine) or "").strip()
    except Exception:       # noqa: BLE001 — โลโก้ไม่ขึ้นดีกว่าแดชบอร์ดเปิดไม่ได้
        return ""


def _legacy_file() -> Path | None:
    """ไฟล์โลโก้แบบเก่าที่เคยเขียนลงดิสก์ — ยังอ่านให้ เผื่อเครื่องที่ใช้งานอยู่"""
    for suffix in LOGO_MIME:
        path = ASSETS_DIR / f"shop-logo{suffix}"
        if path.exists():
            return path
    return None


def logo_src(engine=None) -> str:
    """ที่อยู่รูปโลโก้สำหรับใส่ใน <img> — ลิงก์จาก Secrets → ที่ร้านอัปโหลดไว้ → ไม่มีเลย"""
    if SETTINGS.shop_logo_url:
        return html.escape(SETTINGS.shop_logo_url, quote=True)
    saved = _meta(META_LOGO, engine)
    if saved.startswith("data:"):
        return saved
    path = _legacy_file()
    if path:
        return to_data_uri(path.read_bytes(), path.name)
    return ""


def has_own_logo(engine=None) -> bool:
    """ร้านตั้งโลโก้เองไว้ไหม (ลิงก์ใน Secrets ไม่นับ เพราะเอาออกจากหน้าแอปไม่ได้)"""
    return bool(_meta(META_LOGO, engine)) or _legacy_file() is not None


def save_name(name: str, engine=None) -> None:
    storage.set_meta(META_NAME, (name or "").strip(), engine)


def shop_name(engine=None) -> str:
    if SETTINGS.shop_name_from_secrets:
        return SETTINGS.shop_name
    return _meta(META_NAME, engine) or SETTINGS.shop_name
