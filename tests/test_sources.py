"""ทดสอบการอ่านไฟล์และกฎทำความสะอาด"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from retaildash.sources import detect_source, load_file, load_many  # noqa: E402


@pytest.fixture()
def pos_file(tmp_path: Path) -> Path:
    rows = [
        # บิลปกติ
        "RC001,01/03/2026 14:05,SKU-1,กาแฟคั่วบด,เครื่องดื่ม,2,100,0,C001,completed",
        # บิลเดียวกันส่งออกซ้ำ -> ต้องเหลือแถวเดียว
        "RC001,01/03/2026 14:05,SKU-1,กาแฟคั่วบด,เครื่องดื่ม,2,100,0,C001,completed",
        # รายการยกเลิก -> ต้องไม่ถูกนับเป็นยอดขาย
        "RC002,01/03/2026 15:00,SKU-2,ชาไทย,เครื่องดื่ม,1,80,0,C002,cancelled",
        # จำนวนไม่ใช่ตัวเลข -> ต้องถูกตัด
        "RC003,02/03/2026 10:00,SKU-1,กาแฟคั่วบด,เครื่องดื่ม,สองชิ้น,100,0,C003,completed",
        # วันที่อ่านไม่ออก -> ต้องถูกตัด
        "RC004,ไม่ทราบ,SKU-1,กาแฟคั่วบด,เครื่องดื่ม,1,100,0,C004,completed",
        # ชื่อสะกดต่าง + มีส่วนลด -> ต้องรวมชื่อและคิดยอดสุทธิ
        "RC005,03/03/2026 09:30,SKU-1,กาแฟคั่วบด  (ใหม่),เครื่องดื่ม,1,100,10,C005,completed",
        # แถวว่าง
        ",,,,,,,,,",
    ]
    header = "receipt_no,datetime,sku,item_name,group,qty,price,discount,member_id,state"
    path = tmp_path / "pos_export.csv"
    path.write_text(header + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return path


def test_detect_source_from_columns(pos_file: Path) -> None:
    df = pd.read_csv(pos_file, dtype=str)
    assert detect_source(df) == "pos"


def test_cleaning_rules(pos_file: Path) -> None:
    res = load_file(pos_file)
    out = res.frame
    # เหลือเฉพาะบิลที่ใช้ได้จริง: RC001 และ RC005
    assert sorted(out["order_id"]) == ["RC001", "RC005"]
    assert res.rows_in == 7
    assert res.rows_out == 2
    rules = {r["rule"]: r["rows"] for r in res.log}
    assert rules["ตัดแถวซ้ำ"] == 1
    assert rules["ตัดรายการยกเลิก/คืนเงิน"] == 1
    assert rules["ตัดแถวที่วันที่อ่านไม่ออก"] == 1
    assert rules["ตัดแถวที่จำนวนหรือราคาไม่ถูกต้อง"] == 1


def test_revenue_is_net_of_discount(pos_file: Path) -> None:
    out = load_file(pos_file).frame.set_index("order_id")
    assert out.loc["RC001", "revenue"] == pytest.approx(200.0)   # 2 x 100
    assert out.loc["RC005", "revenue"] == pytest.approx(90.0)    # 1 x 100 - 10


def test_product_names_are_unified(pos_file: Path) -> None:
    names = set(load_file(pos_file).frame["product_name"])
    assert names == {"กาแฟคั่วบด"}


def test_buddhist_era_dates(tmp_path: Path) -> None:
    path = tmp_path / "lazada_orders.csv"
    path.write_text(
        "orderNumber,createTime,sellerSku,itemName,category,quantity,unitPrice,"
        "sellerDiscountTotal,customerName,status\n"
        "LZ1,07/03/2569 18:45,SKU-9,ของทดสอบ,ของใช้,1,50,0,ลูกค้า,delivered\n",
        encoding="utf-8")
    row = load_file(path).frame.iloc[0]
    assert row["order_date"] == pd.Timestamp("2026-03-07 18:45")


def test_source_quota_is_enforced(tmp_path: Path, pos_file: Path) -> None:
    shopee = tmp_path / "shopee_orders.csv"
    shopee.write_text(
        "หมายเลขคำสั่งซื้อ,วันที่ทำการสั่งซื้อ,เลขอ้างอิง SKU,ชื่อสินค้า,หมวดหมู่,จำนวน,"
        "ราคาขาย,ส่วนลดจากผู้ขาย,ชื่อผู้ใช้ (ผู้ซื้อ),สถานะการสั่งซื้อ\n"
        "SP1,2026-03-07 10:00:00,SKU-9,ของทดสอบ,ของใช้,1,฿50.00,0,buyer,สำเร็จแล้ว\n",
        encoding="utf-8-sig")
    with pytest.raises(ValueError, match="แพ็กเกจนี้รวมได้สูงสุด"):
        load_many([pos_file, shopee], max_sources=1)

    data, log = load_many([pos_file, shopee], max_sources=3)
    assert set(data["channel"]) == {"pos", "shopee"}
    assert not log.empty
