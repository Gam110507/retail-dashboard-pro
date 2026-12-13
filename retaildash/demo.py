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

import numpy as np
import pandas as pd

from . import etl, storage
from .config import RAW_DIR, SETTINGS

#: คีย์ในตาราง app_meta ที่บอกว่าฐานข้อมูลนี้ใส่ข้อมูลตัวอย่างไว้
META_KEY = "demo_data"

#: เวลาเปิด-ปิดของหน้าร้านในข้อมูลตัวอย่างชุดใหม่ — ใช้ตรวจว่าข้อมูลในฐานเป็นชุดเก่าหรือยัง
POS_OPEN_HOUR, POS_CLOSE_HOUR = 9, 21

#: ไฟล์เปล่าไว้จำว่าข้อมูลในเครื่องนี้มาจากตัวสร้างข้อมูลตัวอย่าง ไม่ใช่ของร้านจริง
MARKER = RAW_DIR / ".demo-data"


def is_demo(engine=None) -> bool:
    """ข้อมูลที่แอปกำลังแสดงอยู่เป็นข้อมูลตัวอย่างที่แอปสร้างเองหรือไม่

    ดูทั้งไฟล์หมายเหตุในเครื่อง และค่าที่จำไว้ในฐานข้อมูล (ดิสก์บน Cloud หายทุกครั้งที่รีสตาร์ต
    ป้าย "ข้อมูลตัวอย่าง" จึงต้องอ่านจากฐานข้อมูลด้วย)
    """
    if MARKER.exists():
        return True
    if SETTINGS.demo_data:
        return True
    try:
        return storage.get_meta(META_KEY, engine=engine) == "1"
    except Exception:  # noqa: BLE001 — ฐานข้อมูลยังไม่พร้อม ก็ยังไม่ถือว่าเป็นข้อมูลตัวอย่าง
        return False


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
    try:
        storage.set_meta(META_KEY, "1")
    except Exception:  # noqa: BLE001 — จำไม่ได้ก็ยังใช้งานได้ แค่ป้ายอาจไม่ขึ้น
        pass
    return report


def is_outdated(df: pd.DataFrame | None = None) -> bool:
    """ข้อมูลตัวอย่างในฐานเป็นชุดเก่าหรือยัง — ชุดเก่าหน้าร้านมีบิลตั้งแต่ตี 7 ถึงห้าทุ่ม"""
    try:
        df = storage.load_sales() if df is None else df
    except Exception:  # noqa: BLE001
        return False
    if df.empty or "channel" not in df:
        return False
    pos = df[df["channel"] == "pos"]
    if pos.empty:
        return False
    hours = pos["order_date"].dt.hour
    return bool(((hours < POS_OPEN_HOUR) | (hours >= POS_CLOSE_HOUR)).any())


def needs_reseed() -> bool:
    """ควรสร้างข้อมูลตัวอย่างใหม่ไหม — ทำได้เฉพาะฐานที่ประกาศว่าเป็นข้อมูลตัวอย่าง"""
    return bool(SETTINGS.demo_data) and is_outdated()


def reseed(years: float = 2.0, seed: int = 7, end: dt.date | None = None):
    """ล้างข้อมูลตัวอย่างเดิมแล้วสร้างใหม่

    **ปลอดภัยกับร้านจริง**: ทำงานเฉพาะเมื่อตั้ง `DEMO_DATA=1` ไว้เท่านั้น
    ไม่ตั้ง = โยน RuntimeError ออกมา ไม่ลบอะไรทั้งสิ้น
    """
    if not SETTINGS.demo_data:
        raise RuntimeError("ฐานข้อมูลนี้ไม่ได้ประกาศว่าเป็นข้อมูลตัวอย่าง "
                           "(ต้องตั้ง DEMO_DATA=1 ก่อน) จึงไม่ลบข้อมูลให้")
    storage.clear_sales()
    for old in RAW_DIR.glob("*.csv"):
        old.unlink(missing_ok=True)
    return bootstrap(years=years, seed=seed, end=end)


def sample_stock(sales: pd.DataFrame, seed: int = 7) -> pd.DataFrame:
    """แต่งของคงเหลือตัวอย่างจากยอดขายที่มีอยู่ — ใช้ตอนฐานข้อมูลตัวอย่างยังไม่มีสต๊อก"""
    cols = ["product_id", "product_name", "qty_on_hand", "updated_at"]
    if sales is None or sales.empty:
        return pd.DataFrame(columns=cols)
    rng = np.random.default_rng(seed)
    last = sales["order_date"].max()
    window = sales[sales["order_date"] >= last - pd.Timedelta(days=28)]
    per_day = window.groupby(["product_id", "product_name"])["qty"].sum() / 28.0
    rows = []
    for (pid, name), rate in per_day.items():
        cover = rng.choice([3, 6, 9, 16, 24, 32, 45], p=[.07, .08, .10, .25, .22, .18, .10])
        rows.append({"product_id": pid, "product_name": name,
                     "qty_on_hand": max(0.0, float(round(rate * cover))),
                     "updated_at": dt.datetime.now()})
    return pd.DataFrame(rows, columns=cols)


def ensure_sample_stock(sales: pd.DataFrame, engine=None) -> int:
    """ฐานข้อมูลตัวอย่างที่ยังไม่มีสต๊อก ให้แต่งขึ้นมาให้ — ห้ามแตะสต๊อกจริงของร้าน

    เงื่อนไขต้องครบทุกข้อ: เป็นข้อมูลตัวอย่าง · ตารางสต๊อกว่างสนิท · มียอดขายให้คิด
    """
    if not is_demo(engine) or sales is None or sales.empty:
        return 0
    try:
        if not storage.load_stock(engine).empty:
            return 0
        return storage.upsert_stock(sample_stock(sales), engine)
    except Exception:  # noqa: BLE001 — ฟีเจอร์เสริม ห้ามทำให้แดชบอร์ดเปิดไม่ได้
        return 0
