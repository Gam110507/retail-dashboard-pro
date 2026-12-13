"""เทสต์: ข้อมูลไม่เปลี่ยน = ไม่คำนวณพยากรณ์ใหม่ และผลที่เก็บไว้รอดการรีสตาร์ต"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from retaildash import forecast as fc_mod, forecast_store, metrics, storage


@pytest.fixture
def engine(tmp_path):
    eng = storage.get_engine(f"sqlite:///{(tmp_path / 'calc.sqlite').as_posix()}")
    storage.init_db(eng)
    return eng


@pytest.fixture
def sales() -> pd.DataFrame:
    """ขายทุกวัน 60 วัน สองสินค้า"""
    rows = []
    last = pd.Timestamp("2026-03-30")
    rng = np.random.default_rng(3)
    for i in range(60):
        day = last - pd.Timedelta(days=59 - i)
        for sku, name, price in (("SKU-1", "กาแฟ", 100.0), ("SKU-2", "ชา", 50.0)):
            qty = float(rng.integers(1, 6))
            rows.append({"order_id": f"{sku}-{i}", "order_date": day + pd.Timedelta(hours=11),
                         "channel": "pos", "product_id": sku, "product_name": name,
                         "category": "เครื่องดื่ม", "qty": qty, "unit_price": price,
                         "discount": 0.0, "revenue": qty * price, "customer_id": "C1",
                         "status": "completed"})
    return pd.DataFrame(rows)


def test_รุ่นข้อมูลเปลี่ยนเมื่อข้อมูลเปลี่ยนเท่านั้น(sales):
    assert forecast_store.data_version(sales) == forecast_store.data_version(sales.copy())
    more = pd.concat([sales, sales.tail(1)], ignore_index=True)
    assert forecast_store.data_version(sales) != forecast_store.data_version(more)


def test_ตารางสั่งของอ่านของที่เก็บไว้แทนการคำนวณใหม่(sales, engine, monkeypatch):
    daily = metrics.daily_revenue(sales)
    version = forecast_store.data_version(sales)
    stock = pd.DataFrame({"product_id": ["SKU-1", "SKU-2"], "qty_on_hand": [5.0, 400.0]})

    first = forecast_store.reorder_plan(sales, daily, version, 14, stock, engine)
    assert not first.empty

    # ถ้าข้อมูลไม่เปลี่ยน ต้องไม่เรียกตัวคำนวณอีกเลย
    def ห้ามเรียก(*args, **kwargs):
        raise AssertionError("คำนวณใหม่ทั้งที่ข้อมูลไม่เปลี่ยน")

    monkeypatch.setattr(forecast_store.fc_mod, "reorder_plan", ห้ามเรียก)
    again = forecast_store.reorder_plan(sales, daily, version, 14, stock, engine)
    pd.testing.assert_frame_equal(first, again, check_dtype=False)


def test_ข้อมูลเปลี่ยนแล้วต้องคำนวณใหม่(sales, engine):
    daily = metrics.daily_revenue(sales)
    stock = pd.DataFrame({"product_id": ["SKU-1"], "qty_on_hand": [5.0]})
    forecast_store.reorder_plan(sales, daily, "รุ่นเก่า", 14, stock, engine)
    assert forecast_store.get("reorder|14|1|5", "รุ่นใหม่", engine) is None


def test_ของคงเหลือเปลี่ยนก็ต้องคิดใหม่(sales, engine):
    daily = metrics.daily_revenue(sales)
    version = forecast_store.data_version(sales)
    a = pd.DataFrame({"product_id": ["SKU-1"], "qty_on_hand": [5.0]})
    b = pd.DataFrame({"product_id": ["SKU-1"], "qty_on_hand": [500.0]})
    first = forecast_store.reorder_plan(sales, daily, version, 14, a, engine)
    second = forecast_store.reorder_plan(sales, daily, version, 14, b, engine)
    assert float(first.iloc[0]["qty_on_hand"]) != float(second.iloc[0]["qty_on_hand"])


def test_เก็บและอ่านผลพยากรณ์ได้ค่าเดิม(engine):
    """จำลอง backtest เล็ก ๆ แล้วเก็บ-อ่านกลับ ต้องได้ตัวเลขเดิม"""
    days = pd.date_range("2024-01-01", periods=500, freq="D")
    daily = pd.Series(1000 + 50 * np.sin(np.arange(500) / 7), index=days)
    version = "รุ่นทดสอบ"

    bt1, fc1 = forecast_store.forecast_bundle(daily, version, 30, 2, engine)
    bt2, fc2 = forecast_store.forecast_bundle(daily, version, 30, 2, engine)

    assert fc1["พยากรณ์"].sum() == pytest.approx(fc2["พยากรณ์"].sum())
    assert bt1.accuracy == pytest.approx(bt2.accuracy)
    assert list(fc2.columns) == list(fc1.columns)
    assert isinstance(bt2, fc_mod.Backtest)
    assert not bt2.detail.empty
