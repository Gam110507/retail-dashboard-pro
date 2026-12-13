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


def test_ตารางสั่งของเรียงจากของที่จะหมดก่อน(sales):
    """ตารางเดียวของทั้งแอป — ของที่จะหมดก่อนต้องอยู่บรรทัดแรก"""
    from retaildash import forecast as fc_mod

    on_hand = pd.DataFrame({
        "product_id": ["SKU-1", "SKU-2"],
        "product_name": ["กาแฟ", "ชา"],
        "qty_on_hand": [10.0, 300.0],       # กาแฟขายวันละ ~4 ชิ้น ชาวันละ 1 ชิ้น
        "updated_at": [dt.datetime(2026, 3, 30)] * 2,
    })
    plan = fc_mod.reorder_plan(sales, metrics.daily_revenue(sales), cover_days=14,
                               stock=on_hand, lookback_days=30)
    assert list(plan["product_id"]) == ["SKU-1", "SKU-2"]     # กาแฟหมดก่อน
    row = plan.iloc[0]
    assert row["days_left"] == pytest.approx(10.0 / row["forecast_per_day"])
    assert row["reorder_qty"] == pytest.approx(
        max(0.0, row["forecast_units"] + row["safety_qty"] - 10.0))
    # ชามีของพอขายเกิน 14 วัน จึงไม่ต้องสั่งเพิ่ม
    assert plan.iloc[1]["reorder_qty"] == pytest.approx(0.0)


def test_จำนวนที่ควรสั่งตรงกันทุกที่ที่แสดง(sales):
    """หน้าพยากรณ์กับหน้าสินค้าขายดีต้องได้เลขเดียวกัน และเท่ากับ คาดว่าจะขายได้ − ของคงเหลือ"""
    from retaildash import forecast as fc_mod

    cover = 14
    on_hand = pd.DataFrame({"product_id": ["SKU-1", "SKU-2"],
                            "qty_on_hand": [10.0, 3.0]})
    daily = metrics.daily_revenue(sales)

    plan = fc_mod.reorder_plan(sales, daily, cover_days=cover, stock=on_hand,
                               lookback_days=30)
    direct = fc_mod.expected_units_by_product(
        sales, fc_mod.forecast(daily, horizon=cover), on_hand, lookback_days=30)

    a = plan.set_index("product_id")
    b = direct.set_index("product_id")
    for pid in ["SKU-1", "SKU-2"]:
        assert a.loc[pid, "forecast_units"] == pytest.approx(b.loc[pid, "forecast_units"])
        assert a.loc[pid, "reorder_qty"] == pytest.approx(b.loc[pid, "reorder_qty"])
        assert a.loc[pid, "reorder_qty"] == pytest.approx(
            max(0.0, a.loc[pid, "forecast_units"] + a.loc[pid, "safety_qty"]
                - a.loc[pid, "qty_on_hand"]))


def test_สินค้าที่ไม่มีในไฟล์สต๊อกยังไม่ตัดสินว่าต้องสั่ง(sales):
    from retaildash import forecast as fc_mod

    on_hand = pd.DataFrame({"product_id": ["SKU-1"], "qty_on_hand": [10.0]})
    plan = fc_mod.reorder_plan(sales, metrics.daily_revenue(sales), cover_days=14,
                               stock=on_hand, lookback_days=30)
    other = plan.set_index("product_id").loc["SKU-2"]
    assert pd.isna(other["qty_on_hand"])        # ไม่รู้ว่าเหลือเท่าไร
    assert pd.isna(other["days_left"])          # จึงบอกไม่ได้ว่าพอขายอีกกี่วัน


def test_ไม่มีข้อมูลสต๊อกหรือยอดขายก็ไม่พัง(sales):
    from retaildash import forecast as fc_mod

    assert not fc_mod.reorder_plan(sales, metrics.daily_revenue(sales)).empty
    assert fc_mod.reorder_plan(pd.DataFrame(), pd.Series(dtype=float)).empty
    assert fc_mod.reorder_plan(sales, pd.Series(dtype=float)).empty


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


# ---------------------------------------------------------------- รอบที่ 5

def test_วันที่ยังไม่จบเทียบเมื่อวานถึงเวลาเดียวกัน():
    """วันล่าสุดมีข้อมูลถึงบ่าย 3 ต้องไม่เอาไปเทียบกับทั้งวันของเมื่อวาน"""
    rows = []
    for day, hours in [("2026-03-29", [10, 14, 20]), ("2026-03-30", [10, 14])]:
        for i, hour in enumerate(hours):
            rows.append({"order_id": f"{day}-{i}",
                         "order_date": pd.Timestamp(day) + pd.Timedelta(hours=hour),
                         "channel": "pos", "product_id": "SKU-1", "product_name": "กาแฟ",
                         "category": "ของแห้ง", "qty": 1.0, "unit_price": 100.0,
                         "discount": 0.0, "revenue": 100.0, "customer_id": "C1",
                         "status": "completed"})
    df = pd.DataFrame(rows)
    out = metrics.today_vs_yesterday(df)

    assert out["partial_day"] is True
    assert out["revenue"] == pytest.approx(200)       # วันนี้ 2 บิล
    assert out["prev_revenue"] == pytest.approx(200)  # เมื่อวานถึงบ่าย 2 ก็ 2 บิลเท่ากัน
    assert out["delta_revenue"] == pytest.approx(0.0)  # ไม่ใช่ -33% แบบเทียบทั้งวัน


def test_พยากรณ์รายสินค้าเป็นจำนวนชิ้นและหักของที่มีอยู่(sales):
    from retaildash import forecast as fc_mod

    future = pd.DataFrame({"พยากรณ์": [float(sales["revenue"].sum()) / 30] * 30})
    on_hand = pd.DataFrame({"product_id": ["SKU-1"], "qty_on_hand": [5.0]})
    out = fc_mod.expected_units_by_product(sales, future, on_hand, lookback_days=30)

    row = out[out["product_id"] == "SKU-1"].iloc[0]
    assert row["forecast_units"] > 0
    assert row["forecast_units"] == pytest.approx(row["forecast_per_day"] * 30)
    assert row["reorder_qty"] == pytest.approx(
        max(0.0, row["forecast_units"] + row["safety_qty"] - 5.0))
    # สินค้าที่ไม่มีในไฟล์สต๊อก ให้ถือว่าไม่มีของ จึงต้องสั่งเท่าที่คาดว่าจะขายได้
    other = out[out["product_id"] == "SKU-2"].iloc[0]
    assert other["reorder_qty"] == pytest.approx(
        other["forecast_units"] + other["safety_qty"])


def test_ไม่มีข้อมูลพอก็ไม่พัง(sales):
    from retaildash import forecast as fc_mod

    assert fc_mod.expected_units_by_product(sales, pd.DataFrame()).empty
    assert fc_mod.expected_units_by_product(pd.DataFrame(), pd.DataFrame()).empty


def test_ห้ามล้างข้อมูลถ้าไม่ได้ประกาศว่าเป็นข้อมูลตัวอย่าง(monkeypatch):
    from retaildash import demo
    from retaildash.config import SETTINGS

    monkeypatch.setattr(SETTINGS, "demo_data", False)
    with pytest.raises(RuntimeError):
        demo.reseed()
    assert demo.needs_reseed() is False


def test_รู้ว่าข้อมูลตัวอย่างเป็นชุดเก่าจากเวลาขายของหน้าร้าน():
    from retaildash import demo

    def frame(hour: int) -> pd.DataFrame:
        return pd.DataFrame([{"channel": "pos",
                              "order_date": pd.Timestamp("2026-03-30") + pd.Timedelta(hours=hour),
                              "revenue": 100.0, "qty": 1.0, "product_id": "SKU-1",
                              "product_name": "กาแฟ", "order_id": "A1"}])

    assert demo.is_outdated(frame(23)) is True     # หน้าร้านขายห้าทุ่ม = ชุดเก่า
    assert demo.is_outdated(frame(14)) is False


def test_แต่งสต๊อกตัวอย่างเฉพาะเมื่อเป็นข้อมูลตัวอย่าง(sales, tmp_path, monkeypatch):
    from retaildash import demo

    engine = storage.get_engine(f"sqlite:///{(tmp_path / 'demo.sqlite').as_posix()}")
    storage.init_db(engine)
    monkeypatch.setattr(demo, "MARKER", tmp_path / "no-marker")
    monkeypatch.setattr(demo.SETTINGS, "demo_data", False)
    assert demo.ensure_sample_stock(sales, engine) == 0        # ร้านจริง — ไม่แตะ

    monkeypatch.setattr(demo.SETTINGS, "demo_data", True)
    assert demo.ensure_sample_stock(sales, engine) > 0         # ข้อมูลตัวอย่าง — แต่งให้
    assert demo.ensure_sample_stock(sales, engine) == 0        # มีแล้วไม่ทับซ้ำ
