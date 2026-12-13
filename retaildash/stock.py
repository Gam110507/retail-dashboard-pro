"""ของคงเหลือในร้าน — อ่านไฟล์สต๊อกให้เป็นตารางเดียวกันทุกแบบ

ไฟล์สต๊อกคือไฟล์ที่ชื่อมีคำว่า stock / สต๊อก / คงเหลือ ETL จะแยกออกจากไฟล์ยอดขายเอง
หัวตารางรับได้ทั้งไทยและอังกฤษ เพราะแต่ละร้านส่งออกมาไม่เหมือนกัน
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

STOCK_COLUMNS = ["product_id", "product_name", "qty_on_hand", "updated_at"]

#: คำในชื่อไฟล์ที่บอกว่าเป็นไฟล์สต๊อก ไม่ใช่ไฟล์ยอดขาย
NAME_TOKENS = ("stock", "inventory", "onhand", "สต๊อก", "สตอก", "คงเหลือ", "คงคลัง")

#: ชื่อคอลัมน์ที่เจอจริงในไฟล์ของร้าน -> ชื่อกลาง
COLUMN_MAP = {
    "product_id": "product_id", "sku": "product_id", "รหัสสินค้า": "product_id",
    "รหัส": "product_id", "เลขอ้างอิง sku": "product_id",
    "product_name": "product_name", "item_name": "product_name", "name": "product_name",
    "สินค้า": "product_name", "ชื่อสินค้า": "product_name",
    "qty_on_hand": "qty_on_hand", "on_hand": "qty_on_hand", "stock": "qty_on_hand",
    "qty": "qty_on_hand", "quantity": "qty_on_hand", "คงเหลือ": "qty_on_hand",
    "จำนวนคงเหลือ": "qty_on_hand", "ของคงเหลือ": "qty_on_hand", "สต๊อก": "qty_on_hand",
}


def is_stock_file(path: str | Path) -> bool:
    name = Path(path).stem.lower()
    return any(token in name for token in NAME_TOKENS)


def _read_any(path: str | Path) -> pd.DataFrame:
    p = Path(path)
    if p.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(p, dtype=str)
    for enc in ("utf-8-sig", "cp874", "utf-8"):
        try:
            return pd.read_csv(p, dtype=str, encoding=enc)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(p, dtype=str, encoding="utf-8")


def parse(frame: pd.DataFrame, updated_at: dt.datetime | None = None) -> pd.DataFrame:
    """แปลงตารางดิบให้เป็นสคีมาสต๊อกกลาง ทิ้งแถวที่ไม่มีรหัสสินค้าหรือจำนวน"""
    df = frame.copy()
    df.columns = [COLUMN_MAP.get(str(c).strip().lower(), str(c).strip()) for c in df.columns]
    for col in ("product_id", "product_name", "qty_on_hand"):
        if col not in df.columns:
            df[col] = None

    out = pd.DataFrame({
        "product_id": df["product_id"].astype(str).str.strip(),
        "product_name": df["product_name"].astype(str).str.strip().replace(
            {"nan": "", "None": ""}),
        "qty_on_hand": pd.to_numeric(
            df["qty_on_hand"].astype(str).str.replace(r"[,\s]", "", regex=True),
            errors="coerce"),
    })
    out = out[(out["product_id"] != "") & (out["product_id"].str.lower() != "nan")]
    out = out[out["qty_on_hand"].notna()]
    out["qty_on_hand"] = out["qty_on_hand"].clip(lower=0)
    out["updated_at"] = updated_at or dt.datetime.now()
    return out.drop_duplicates(subset="product_id", keep="last")[STOCK_COLUMNS]


def load_file(path: str | Path) -> pd.DataFrame:
    """อ่านไฟล์สต๊อกหนึ่งไฟล์"""
    return parse(_read_any(path))
