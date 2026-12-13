"""เทสต์ฟีเจอร์รอบที่ 4: รหัสผ่าน · ยอดวันนี้เทียบเมื่อวาน · สินค้าใกล้หมด"""

from __future__ import annotations

import datetime as dt

import pandas as pd
import pytest

from retaildash import auth, metrics, stock, storage


# ---------------------------------------------------------------- ข้อมูลตั้งต้น

@pytest.fixture
def sales() -> pd.DataFrame:
    """ขาย 30 วัน วันละ 2 บิล — วันสุดท้ายขายดีกว่าวันก่อนหน้าชัดเจน"""
    last = pd.Timestamp("2026-03-30")
    rows = []
    for i in range(30):
        day = last - pd.Timedelta(days=29 - i)
        qty = 4 if i < 29 else 6
        rows.append({"order_id": f"A{i}", "order_date": day + pd.Timedelta(hours=10),
                     "channel": "pos", "product_id": "SKU-1", "product_name": "กาแฟ",
                     "category": "เครื่องดื่ม", "qty": qty, "unit_price": 100.0,
                     "discount": 0.0, "revenue": qty * 100.0, "customer_id": "C1",
                     "status": "completed"})
        rows.append({"order_id": f"B{i}", "order_date": day + pd.Timedelta(hours=18),
                     "channel": "shopee", "product_id": "SKU-2", "product_name": "ชา",
                     "category": "เครื่องดื่ม", "qty": 1, "unit_price": 50.0,
                     "discount": 0.0, "revenue": 50.0, "customer_id": "C2",
                     "status": "completed"})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- ฟ1 รหัสผ่าน

def test_ไม่ตั้งรหัสผ่านแปลว่าเปิดได้เลย():
    assert auth.is_enabled("") is False
    assert auth.is_enabled("   ") is False
    assert auth.verify("", expected="") is True       # ไม่ล็อก = ผ่านเสมอ


def test_ตั้งรหัสแล้วต้องใส่ให้ถูก():
    assert auth.is_enabled("ลับมาก") is True
    assert auth.verify("ลับมาก", expected="ลับมาก") is True
    assert auth.verify("ลับมากก", expected="ลับมาก") is False
    assert auth.verify("", expected="ลับมาก") is False
    assert auth.verify("  ลับมาก  ", expected="ลับมาก") is True


# ---------------------------------------------------------------- ฟ2 วันนี้เทียบเมื่อวาน

def test_ยอดวันนี้เทียบเมื่อวานคำนวณถูก(sales):
    out = metrics.today_vs_yesterday(sales)
    assert out["date"] == pd.Timestamp("2026-03-30")
    assert out["revenue"] == pytest.approx(6 * 100 + 50)
    assert out["prev_revenue"] == pytest.approx(4 * 100 + 50)
    assert out["orders"] == 2
    assert out["delta_revenue"] == pytest.approx((650 - 450) / 450)
    assert out["is_today"] is False       # ข้อมูลตัวอย่าง ไม่ใช่วันนี้จริง


def test_ยอดวันนี้ขึ้นกับตัวกรองช่องทาง(sales):
    only_pos = metrics.filter_entities(sales, channels=["pos"])
    assert metrics.today_vs_yesterday(only_pos)["revenue"] == pytest.approx(600)
    assert metrics.today_vs_yesterday(sales)["revenue"] == pytest.approx(650)


def test_ข้อมูลวันเดียวไม่มีเปอร์เซ็นต์(sales):
    one_day = sales[sales["order_date"] >= pd.Timestamp("2026-03-30")]
    out = metrics.today_vs_yesterday(one_day)
    assert out["delta_revenue"] is None
    assert metrics.today_vs_yesterday(sales.iloc[0:0]) == {}


# ---------------------------------------------------------------- ฟ3 สินค้าใกล้หมด

def test_อ่านไฟล์สต๊อกหัวตารางไทยและอังกฤษได้():
    thai = pd.DataFrame({"รหัสสินค้า": ["SKU-1"], "สินค้า": ["กาแฟ"], "คงเหลือ": ["1,200"]})
    eng = pd.DataFrame({"sku": ["SKU-1"], "name": ["coffee"], "qty_on_hand": ["1200"]})
    assert stock.parse(thai)["qty_on_hand"].iloc[0] == 1200
    assert stock.parse(eng)["product_id"].iloc[0] == "SKU-1"
    assert list(stock.parse(thai).columns) == stock.STOCK_COLUMNS


def test_ทิ้งแถวที่ไม่มีรหัสหรือจำนวน():
    raw = pd.DataFrame({"รหัสสินค้า": ["SKU-1", "", "SKU-3"],
                        "สินค้า": ["ก", "ข", "ค"],
                        "คงเหลือ": ["5", "9", ""]})
    assert list(stock.parse(raw)["product_id"]) == ["SKU-1"]


def test_รู้จักชื่อไฟล์สต๊อก():
    assert stock.is_stock_file("stock_onhand.csv")
    assert stock.is_stock_file("ของคงเหลือ_มีนา.xlsx")
    assert not stock.is_stock_file("shopee_orders.csv")


def test_สินค้าใกล้หมดคิดวันที่เหลือและจำนวนที่ควรสั่ง(sales):
    on_hand = pd.DataFrame({
        "product_id": ["SKU-1", "SKU-2"],
        "product_name": ["กาแฟ", "ชา"],
        "qty_on_hand": [10.0, 300.0],       # กาแฟขายวันละ ~4.07 ชิ้น ชาวันละ 1 ชิ้น
        "updated_at": [dt.datetime(2026, 3, 30)] * 2,
    })
    low = metrics.low_stock(sales, on_hand, days=28, cover_days=10)
    assert list(low["product_id"]) == ["SKU-1"]        # ชามีของพอขาย 300 วัน จึงไม่ขึ้น
    row = low.iloc[0]
    assert row["days_left"] == pytest.approx(10 / row["per_day"])
    assert row["reorder_qty"] == pytest.approx(row["per_day"] * 10 - 10)


def test_สินค้าที่ไม่ขายเลยไม่ขึ้นเตือน(sales):
    on_hand = pd.DataFrame({"product_id": ["SKU-9"], "product_name": ["ของค้าง"],
                            "qty_on_hand": [1.0], "updated_at": [dt.datetime(2026, 3, 30)]})
    assert metrics.low_stock(sales, on_hand).empty


def test_ไม่มีข้อมูลสต๊อกก็ไม่พัง(sales):
    assert metrics.low_stock(sales, pd.DataFrame()).empty
    assert metrics.low_stock(pd.DataFrame(), pd.DataFrame()).empty


def test_บันทึกของคงเหลือซ้ำแล้วไม่บวมและทับของเก่า(tmp_path):
    engine = storage.get_engine(f"sqlite:///{(tmp_path / 'test.sqlite').as_posix()}")
    storage.init_db(engine)
    frame = stock.parse(pd.DataFrame({"รหัสสินค้า": ["SKU-1", "SKU-2"],
                                      "สินค้า": ["กาแฟ", "ชา"], "คงเหลือ": ["10", "20"]}))
    storage.upsert_stock(frame, engine)
    storage.upsert_stock(frame, engine)
    saved = storage.load_stock(engine)
    assert len(saved) == 2

    frame.loc[frame["product_id"] == "SKU-1", "qty_on_hand"] = 99
    storage.upsert_stock(frame, engine)
    saved = storage.load_stock(engine).set_index("product_id")
    assert len(saved) == 2
    assert saved.loc["SKU-1", "qty_on_hand"] == 99


def test_ตารางสต๊อกเพิ่มเข้าไปโดยไม่แตะข้อมูลยอดขายเดิม(tmp_path):
    """จำลองฐานข้อมูลที่มีข้อมูลอยู่ก่อนแล้ว แล้วอัปเกรดสคีมา — ยอดขายต้องอยู่ครบ"""
    engine = storage.get_engine(f"sqlite:///{(tmp_path / 'old.sqlite').as_posix()}")
    storage.init_db(engine)
    sales = pd.DataFrame([{
        "order_id": "A1", "order_date": pd.Timestamp("2026-03-01"), "channel": "pos",
        "product_id": "SKU-1", "product_name": "กาแฟ", "category": "เครื่องดื่ม",
        "qty": 1.0, "unit_price": 100.0, "discount": 0.0, "revenue": 100.0,
        "customer_id": "C1", "status": "completed"}])
    storage.upsert_sales(sales, engine)

    storage.init_db(engine)       # รันซ้ำเหมือนตอนแอปเปิดครั้งถัดไป
    storage.upsert_stock(stock.parse(pd.DataFrame(
        {"รหัสสินค้า": ["SKU-1"], "สินค้า": ["กาแฟ"], "คงเหลือ": ["7"]})), engine)

    assert len(storage.load_sales(engine)) == 1
    assert len(storage.load_stock(engine)) == 1
