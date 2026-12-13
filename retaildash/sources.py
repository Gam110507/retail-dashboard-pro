"""ตัวอ่านข้อมูลจากหลายแหล่ง แล้วแปลงเป็นสคีมากลางเดียวกัน

รองรับ 4 รูปแบบ (แพ็กเกจสูงสุดรวมได้ 3 แหล่งพร้อมกัน):
  - pos     : ไฟล์ส่งออกจากเครื่องขายหน้าร้าน (CSV)
  - shopee  : Order export จาก Shopee Seller Centre (CSV/XLSX หัวตารางภาษาไทย)
  - lazada  : Order export จาก Lazada Seller Center (CSV/XLSX)
  - excel   : ไฟล์ Excel ที่ร้านคีย์เอง

กฎการทำความสะอาดทุกข้อถูกบันทึกเป็น change log เพื่อให้ตรวจย้อนได้ว่าตัดแถวไหนออกเพราะอะไร
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CANONICAL_COLUMNS

# ---------------------------------------------------------------- mapping

#: ชื่อคอลัมน์ที่พบจริงในไฟล์ส่งออกของแต่ละแพลตฟอร์ม -> ชื่อกลาง
COLUMN_MAP: dict[str, dict[str, str]] = {
    "pos": {
        "receipt_no": "order_id",
        "datetime": "order_date",
        "sku": "product_id",
        "item_name": "product_name",
        "group": "category",
        "qty": "qty",
        "price": "unit_price",
        "discount": "discount",
        "member_id": "customer_id",
        "state": "status",
    },
    "shopee": {
        "หมายเลขคำสั่งซื้อ": "order_id",
        "วันที่ทำการสั่งซื้อ": "order_date",
        "เลขอ้างอิง SKU": "product_id",
        "ชื่อสินค้า": "product_name",
        "หมวดหมู่": "category",
        "จำนวน": "qty",
        "ราคาขาย": "unit_price",
        "ส่วนลดจากผู้ขาย": "discount",
        "ชื่อผู้ใช้ (ผู้ซื้อ)": "customer_id",
        "สถานะการสั่งซื้อ": "status",
    },
    "lazada": {
        "orderNumber": "order_id",
        "createTime": "order_date",
        "sellerSku": "product_id",
        "itemName": "product_name",
        "category": "category",
        "quantity": "qty",
        "unitPrice": "unit_price",
        "sellerDiscountTotal": "discount",
        "customerName": "customer_id",
        "status": "status",
    },
    "excel": {
        "เลขที่บิล": "order_id",
        "วันที่": "order_date",
        "รหัสสินค้า": "product_id",
        "สินค้า": "product_name",
        "หมวด": "category",
        "จำนวน": "qty",
        "ราคา/หน่วย": "unit_price",
        "ส่วนลด": "discount",
        "ลูกค้า": "customer_id",
        "สถานะ": "status",
    },
}

#: สถานะที่ถือว่า "ไม่ใช่ยอดขายจริง" — ยกเลิก คืนเงิน ตีกลับ
CANCELLED_TOKENS = {
    "cancelled", "canceled", "cancel", "void", "voided", "refunded", "returned",
    "failed", "ยกเลิก", "ยกเลิกแล้ว", "คืนเงิน", "คืนสินค้า", "ตีกลับ", "ไม่สำเร็จ",
}

_WS_RE = re.compile(r"\s+")


@dataclass
class LoadResult:
    """ผลการอ่าน 1 ไฟล์: ข้อมูลที่สะอาดแล้ว + บันทึกว่าทำอะไรไปบ้าง"""

    frame: pd.DataFrame
    source: str
    path: str
    rows_in: int = 0
    rows_out: int = 0
    log: list[dict] = field(default_factory=list)

    def note(self, rule: str, rows: int, detail: str = "") -> None:
        if rows:
            self.log.append({"source": self.source, "rule": rule, "rows": int(rows), "detail": detail})

    @property
    def dropped(self) -> int:
        return self.rows_in - self.rows_out


# ---------------------------------------------------------------- helpers

def _read_any(path: str | Path) -> pd.DataFrame:
    """อ่านได้ทั้ง .csv และ .xlsx โดยไม่ต้องให้ผู้ใช้แปลงไฟล์เอง"""
    p = Path(path)
    if p.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(p, dtype=str)
    for enc in ("utf-8-sig", "cp874", "utf-8"):  # cp874 = ภาษาไทยจากโปรแกรม POS เก่า
        try:
            return pd.read_csv(p, dtype=str, encoding=enc)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(p, dtype=str, encoding="utf-8", errors="replace")


def detect_source(df: pd.DataFrame) -> str:
    """เดาว่าไฟล์นี้มาจากแหล่งไหน จากชื่อคอลัมน์ที่ตรงกันมากที่สุด"""
    cols = set(df.columns)
    scores = {src: len(cols & set(mapping)) for src, mapping in COLUMN_MAP.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] >= 3 else "excel"


def _to_number(series: pd.Series) -> pd.Series:
    """'฿1,250.00' / '1 250' / '(50)' -> float"""
    s = series.astype(str).str.strip()
    s = s.str.replace(r"[฿,\s]", "", regex=True)
    s = s.str.replace(r"^\((.*)\)$", r"-\1", regex=True)  # วงเล็บ = ติดลบ
    s = s.replace({"": None, "nan": None, "None": None, "-": None})
    return pd.to_numeric(s, errors="coerce")


def _to_date(series: pd.Series) -> pd.Series:
    """รองรับหลายรูปแบบวันที่ในไฟล์เดียวกัน รวมถึง พ.ศ. (เช่น 07/03/2569)"""
    raw = series.astype(str).str.strip()

    buddhist = raw.str.extract(r"^(\d{1,2})[/-](\d{1,2})[/-](25\d{2})(?:\s+(\d{1,2}):(\d{2}))?")
    out = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    mask_be = buddhist[0].notna()
    if mask_be.any():
        be = buddhist[mask_be].apply(pd.to_numeric, errors="coerce")
        out.loc[mask_be] = pd.to_datetime(dict(
            year=be[2] - 543, month=be[1], day=be[0],
            hour=be[3].fillna(0), minute=be[4].fillna(0),
        ), errors="coerce")

    rest = ~mask_be
    if rest.any():
        parsed = pd.to_datetime(raw[rest], errors="coerce", format="mixed", dayfirst=True)
        out.loc[rest] = parsed
    return out


def _clean_text(series: pd.Series) -> pd.Series:
    """ตัดช่องว่างซ้ำ ตัดช่องว่างหัวท้าย และทำชื่อสินค้าให้เขียนเหมือนกันทั้งไฟล์"""
    s = series.astype(str).str.strip()
    s = s.str.replace(_WS_RE, " ", regex=True)
    return s.replace({"nan": "", "None": "", "NaT": ""})


# ---------------------------------------------------------------- loader

def load_file(path: str | Path, source: str | None = None) -> LoadResult:
    """อ่านไฟล์ 1 ไฟล์ -> ข้อมูลสคีมากลางที่สะอาดแล้ว พร้อม change log"""
    df = _read_any(path)
    src = source or detect_source(df)
    res = LoadResult(frame=pd.DataFrame(columns=CANONICAL_COLUMNS), source=src,
                     path=str(path), rows_in=len(df))

    df = df.rename(columns=COLUMN_MAP.get(src, {}))
    for col in CANONICAL_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    df = df[CANONICAL_COLUMNS].copy()

    # 1) แถวว่างทั้งแถว (พบบ่อยในไฟล์ Excel ที่คีย์มือ)
    blank = df.isna().all(axis=1) | (df.astype(str).apply(lambda c: c.str.strip()).eq("").all(axis=1))
    res.note("ตัดแถวว่างทั้งแถว", int(blank.sum()))
    df = df[~blank]

    # 2) แปลงชนิดข้อมูล
    df["order_date"] = _to_date(df["order_date"])
    for col in ("qty", "unit_price", "discount"):
        df[col] = _to_number(df[col])
    df["discount"] = df["discount"].fillna(0.0)
    for col in ("order_id", "product_id", "product_name", "category", "customer_id", "status"):
        df[col] = _clean_text(df[col])

    # 3) วันที่อ่านไม่ออก -> ตัดทิ้ง (ไม่เดาให้)
    bad_date = df["order_date"].isna()
    res.note("ตัดแถวที่วันที่อ่านไม่ออก", int(bad_date.sum()))
    df = df[~bad_date]

    # 4) จำนวน/ราคา ไม่ใช่ตัวเลขหรือติดลบ
    bad_num = df["qty"].isna() | df["unit_price"].isna() | (df["qty"] <= 0) | (df["unit_price"] < 0)
    res.note("ตัดแถวที่จำนวนหรือราคาไม่ถูกต้อง", int(bad_num.sum()))
    df = df[~bad_num]

    # 5) รายการที่ถูกยกเลิก/คืนเงิน ไม่นับเป็นยอดขาย
    status_norm = df["status"].str.lower().str.strip()
    cancelled = status_norm.isin(CANCELLED_TOKENS)
    res.note("ตัดรายการยกเลิก/คืนเงิน", int(cancelled.sum()))
    df = df[~cancelled]

    # 6) ชื่อสินค้าเขียนไม่เหมือนกัน -> ยึดชื่อที่ใช้บ่อยที่สุดของรหัสสินค้านั้น
    df["product_name"] = df["product_name"].str.replace(r"\s*\((?:ใหม่|new|NEW)\)\s*$", "", regex=True)
    fixed = 0
    if (df["product_id"] != "").any():
        canonical = (
            df[df["product_name"] != ""]
            .groupby("product_id")["product_name"]
            .agg(lambda s: s.value_counts().idxmax())
        )
        mapped = df["product_id"].map(canonical)
        fixed = int((mapped.notna() & (mapped != df["product_name"])).sum())
        df["product_name"] = mapped.fillna(df["product_name"])
    res.note("รวมชื่อสินค้าที่สะกดต่างกันให้เป็นชื่อเดียว", fixed)

    # 7) แถวซ้ำสนิท (ส่งออกไฟล์ซ้อนกันสองรอบ)
    before = len(df)
    df = df.drop_duplicates(subset=["order_id", "product_id", "order_date", "qty", "unit_price"])
    res.note("ตัดแถวซ้ำ", before - len(df))

    # 8) คำนวณยอดขายสุทธิ
    df["revenue"] = (df["qty"] * df["unit_price"] - df["discount"]).round(2)
    df.loc[df["revenue"] < 0, "revenue"] = 0.0
    df["channel"] = src
    df["category"] = df["category"].replace({"": "ไม่ระบุหมวด"})
    df["customer_id"] = df["customer_id"].replace({"": "ไม่ระบุ"})

    res.frame = df[CANONICAL_COLUMNS].reset_index(drop=True)
    res.rows_out = len(res.frame)
    return res


def load_many(paths: list[str | Path], max_sources: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """อ่านหลายไฟล์แล้วต่อกันเป็นก้อนเดียว คืน (ข้อมูล, change log)

    ถ้าจำนวนแหล่งข้อมูลเกินโควตาของแพ็กเกจ จะหยุดและแจ้งให้ทราบ แทนที่จะเงียบ ๆ ตัดทิ้ง
    """
    results = [load_file(p) for p in paths]
    sources = sorted({r.source for r in results})
    if max_sources is not None and len(sources) > max_sources:
        raise ValueError(
            f"ไฟล์ที่ให้มามาจาก {len(sources)} แหล่ง ({', '.join(sources)}) "
            f"แต่แพ็กเกจนี้รวมได้สูงสุด {max_sources} แหล่ง"
        )
    frames = [r.frame for r in results if not r.frame.empty]
    data = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=CANONICAL_COLUMNS)

    log_rows: list[dict] = []
    for r in results:
        log_rows.extend(r.log)
        log_rows.append({"source": r.source, "rule": "รวมเข้าระบบ", "rows": r.rows_out,
                         "detail": Path(r.path).name})
    return data, pd.DataFrame(log_rows, columns=["source", "rule", "rows", "detail"])
