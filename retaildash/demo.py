"""เตรียมข้อมูลสาธิตให้เองตอนเปิดครั้งแรก — ใช้ตอน deploy บน Streamlit Community Cloud

บน Cloud โฟลเดอร์ `data/raw` ไม่ได้ขึ้นไปกับรีโพ เพราะ `.gitignore` กันข้อมูลลูกค้าไว้
แอปจึงจะเปิดมาว่างเปล่า โมดูลนี้ตรวจว่ายังไม่มีข้อมูลเลยจริงไหม ถ้าใช่ก็สร้างไฟล์ตัวอย่าง
แล้วรัน ETL ตัวเดียวกับที่สั่งเองจาก command line ไม่มีสูตรหรือกฎทำความสะอาดชุดใหม่

ถ้ามีไฟล์จริงวางอยู่ใน `data/raw` อยู่แล้ว โมดูลนี้จะไม่ทำอะไรทั้งสิ้น
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

from . import etl, storage
from .config import RAW_DIR

#: ไฟล์เปล่าไว้จำว่าข้อมูลในเครื่องนี้มาจากตัวสร้างข้อมูลตัวอย่าง ไม่ใช่ของร้านจริง
MARKER = RAW_DIR / ".demo-data"


def is_demo() -> bool:
    """ข้อมูลที่แอปกำลังแสดงอยู่เป็นข้อมูลตัวอย่างที่แอปสร้างเองหรือไม่"""
    return MARKER.exists()


def needs_bootstrap() -> bool:
    """ยังไม่มีทั้งไฟล์ดิบและข้อมูลในฐานข้อมูลเลยหรือเปล่า"""
    if etl.discover_files():
        return False
    try:
        return storage.load_sales().empty
    except Exception:  # noqa: BLE001 — ฐานข้อมูลยังไม่ถูกสร้าง ก็ถือว่ายังไม่มีข้อมูล
        return True


def bootstrap(years: float = 2.0, seed: int = 7, end: dt.date | None = None):
    """สร้างข้อมูลตัวอย่างแล้วนำเข้าให้เรียบร้อย คืนรายงานของ ETL"""
    root = str(Path(__file__).resolve().parent.parent)
    if root not in sys.path:
        sys.path.insert(0, root)
    from scripts.generate_demo_data import generate  # noqa: PLC0415 — เรียกเมื่อต้องใช้จริงเท่านั้น

    generate(years=years, seed=seed, end=end, quiet=True)
    report = etl.run()
    MARKER.write_text(
        f"ข้อมูลตัวอย่างสร้างเมื่อ {dt.datetime.now():%Y-%m-%d %H:%M}\n", encoding="utf-8")
    return report
