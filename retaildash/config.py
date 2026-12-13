"""ค่าตั้งต้นของระบบ อ่านจาก environment variable ได้ทั้งหมด

ลำดับความสำคัญ: st.secrets (บน Streamlit Cloud) > environment variable > ค่า default
ไฟล์นี้ไม่ import streamlit ที่ระดับบนสุด เพื่อให้ script ฝั่ง ETL เรียกใช้ได้โดยไม่ต้องมี UI
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
ASSETS_DIR = ROOT / "assets"

# สคีมากลางที่ทุกแหล่งข้อมูลต้องแปลงมาให้เหมือนกัน
CANONICAL_COLUMNS = [
    "order_id",
    "order_date",
    "channel",
    "product_id",
    "product_name",
    "category",
    "qty",
    "unit_price",
    "discount",
    "revenue",
    "customer_id",
    "status",
]

CHANNEL_LABELS = {
    "pos": "หน้าร้าน (POS)",
    "shopee": "Shopee",
    "lazada": "Lazada",
    "excel": "Excel (คีย์มือ)",
}

# แพ็กเกจสูงสุดรวมข้อมูลได้ 3 แหล่ง — ปรับได้ที่นี่
MAX_SOURCES = int(os.getenv("RETAILDASH_MAX_SOURCES", "3"))


def _secret(name: str) -> str | None:
    """อ่าน st.secrets แบบปลอดภัย (ไม่พังเมื่อรันนอก Streamlit)"""
    try:
        import streamlit as st  # import ภายในฟังก์ชันโดยตั้งใจ

        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return None


def getenv(name: str, default: str | None = None) -> str | None:
    return _secret(name) or os.getenv(name) or default


@dataclass
class Settings:
    """ตั้งค่าทั้งระบบ"""

    shop_name: str = field(default_factory=lambda: getenv("SHOP_NAME", "ร้านบ้านสวนค้าปลีก"))
    # ตั้งชื่อร้านมาจาก Secrets ไหม — ถ้าตั้ง ค่านี้ต้องชนะค่าที่ร้านตั้งเองในแอปเสมอ
    shop_name_from_secrets: bool = field(
        default_factory=lambda: bool((getenv("SHOP_NAME", "") or "").strip()))
    # โลโก้ร้าน: ใส่ลิงก์รูปใน secrets หรืออัปโหลดไฟล์ที่หน้าข้อมูล (assets/shop-logo.*)
    shop_logo_url: str = field(default_factory=lambda: getenv("SHOP_LOGO_URL", "") or "")
    # รหัสผ่านเข้าแอป — ว่าง = ไม่ล็อก (ลิงก์ตัวอย่างผลงานเปิดดูได้เลย)
    app_password: str = field(default_factory=lambda: getenv("APP_PASSWORD", "") or "")
    # "1" = ฐานข้อมูลนี้เป็นข้อมูลตัวอย่าง แอปจึงสร้างใหม่ทับได้ · ไม่ตั้ง = ห้ามลบอะไรทั้งสิ้น
    demo_data: bool = field(default_factory=lambda: (getenv("DEMO_DATA", "") or "").strip()
                            in {"1", "true", "True", "yes"})
    # โฟลเดอร์ Google Drive ของร้าน + คีย์ service account (ตั้งใน Secrets เท่านั้น)
    gdrive_folder_id: str = field(default_factory=lambda: getenv("GDRIVE_FOLDER_ID", "") or "")
    google_service_account_json: str = field(
        default_factory=lambda: getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "") or "")
    # ว่าง = ใช้ SQLite ในเครื่อง (ทำให้ deploy ฟรีบน Streamlit Cloud ได้ทันที)
    database_url: str = field(default_factory=lambda: getenv("DATABASE_URL", "") or "")
    sqlite_path: Path = field(default_factory=lambda: PROCESSED_DIR / "retail.sqlite")
    # อัปเดตข้อมูลเองอัตโนมัติเมื่อข้อมูลเก่ากว่า N ชั่วโมง
    refresh_every_hours: int = field(default_factory=lambda: int(getenv("REFRESH_EVERY_HOURS", "6")))
    forecast_horizon_days: int = field(default_factory=lambda: int(getenv("FORECAST_HORIZON_DAYS", "30")))
    currency: str = "บาท"

    @property
    def engine_url(self) -> str:
        if self.database_url:
            return self.database_url
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{self.sqlite_path.as_posix()}"

    @property
    def using_postgres(self) -> bool:
        return self.database_url.startswith("postgres")


SETTINGS = Settings()
