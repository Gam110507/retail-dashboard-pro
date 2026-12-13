"""เทสต์รอบ 10 — เผื่อกันขาดรายสินค้า และการถ่วงน้ำหนักช่วงล่าสุด (ปิดไว้ตั้งต้น)"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from retaildash import forecast as fc_mod, metrics


def _sales(pattern: dict[str, list[float]], start: str = "2026-01-01") -> pd.DataFrame:
    """สร้างยอดขาย 1 สินค้าต่อ 1 รายการใน dict โดย list คือจำนวนชิ้นต่อวัน"""
    rows = []
    days = pd.date_range(start, periods=len(next(iter(pattern.values()))), freq="D")
    for pid, qtys in pattern.items():
        for i, (day, qty) in enumerate(zip(days, qtys)):
            if qty <= 0:
                continue
            rows.append({"order_id": f"{pid}-{i}", "order_date": day + pd.Timedelta(hours=10),
                         "channel": "pos", "product_id": pid, "product_name": pid,
                         "category": "ของใช้", "qty": float(qty), "unit_price": 100.0,
                         "revenue": float(qty) * 100.0})
    return pd.DataFrame(rows)


@pytest.fixture
def mixed() -> pd.DataFrame:
    """SKU-นิ่ง ขายวันละ 5 ชิ้นเป๊ะ · SKU-เหวี่ยง ขายเฉลี่ยเท่ากันแต่สลับ 0 กับ 10"""
    steady = [5.0] * 120
    swingy = [10.0 if i % 2 == 0 else 0.0 for i in range(120)]
    return _sales({"SKU-นิ่ง": steady, "SKU-เหวี่ยง": swingy})


def _future(df: pd.DataFrame, horizon: int = 14) -> pd.DataFrame:
    last = df["order_date"].max().normalize()
    days = pd.date_range(last + pd.Timedelta(days=1), periods=horizon, freq="D")
    per_day = float(metrics.daily_revenue(df).tail(30).mean())
    return pd.DataFrame({"วันที่": days, "พยากรณ์": [per_day] * horizon,
                         "ต่ำสุด": [per_day * 0.8] * horizon,
                         "สูงสุด": [per_day * 1.2] * horizon})


def test_ของที่ยอดเหวี่ยงได้เผื่อกันขาดมากกว่าของที่ขายนิ่ง(mixed):
    out = fc_mod.expected_units_by_product(mixed, _future(mixed), lookback_days=90)
    s = out.set_index("product_id")
    assert s.loc["SKU-นิ่ง", "safety_qty"] == 0          # ขายเท่ากันทุกวัน ไม่ต้องเผื่อ
    assert s.loc["SKU-เหวี่ยง", "safety_qty"] > 0
    # เผื่อได้ไม่เกินครึ่งของยอดที่คาดว่าจะขายได้
    assert (out["safety_qty"] <= out["forecast_units"] * fc_mod.SAFETY_CAP + 1).all()


def test_ปิดเผื่อกันขาดแล้วได้ตัวเลขเดิมเป๊ะ(mixed):
    fut = _future(mixed)
    new = fc_mod.expected_units_by_product(mixed, fut, lookback_days=90)
    old = fc_mod.expected_units_by_product(mixed, fut, lookback_days=90, safety=False)
    # จำนวนที่คาดว่าจะขายได้ต้องไม่เปลี่ยน เปลี่ยนแค่จำนวนที่ควรสั่ง
    assert np.allclose(new["forecast_units"], old["forecast_units"])
    assert (old["safety_qty"] == 0).all()
    assert (new["reorder_qty"] >= old["reorder_qty"]).all()


def test_ควรสั่งเพิ่ม_เท่ากับ_คาดว่าจะขายได้_บวกเผื่อ_ลบของที่มี(mixed):
    stock = pd.DataFrame({"product_id": ["SKU-นิ่ง", "SKU-เหวี่ยง"], "qty_on_hand": [20.0, 5.0]})
    plan = fc_mod.reorder_plan(mixed, metrics.daily_revenue(mixed), cover_days=14, stock=stock)
    for _, row in plan.iterrows():
        assert row["reorder_qty"] == pytest.approx(
            max(0.0, row["forecast_units"] + row["safety_qty"] - row["qty_on_hand"]))


def test_การถ่วงน้ำหนักช่วงล่าสุดปิดไว้ตั้งต้นแต่เปิดได้(mixed):
    """เปิดแล้วต้องขยับไปทางยอดช่วงหลัง แต่ยอดรวมเป็นเงินของทั้งร้านต้องไม่เปลี่ยน"""
    rising = [2.0] * 60 + [8.0] * 60          # ครึ่งหลังมาแรง
    falling = [8.0] * 60 + [2.0] * 60         # ครึ่งหลังยอดตก
    df = _sales({"SKU-มาแรง": rising, "SKU-ตก": falling})
    fut = _future(df)
    base = fc_mod.expected_units_by_product(df, fut, lookback_days=90).set_index("product_id")
    tilted = fc_mod.expected_units_by_product(
        df, fut, lookback_days=90, recency=True).set_index("product_id")
    assert tilted.loc["SKU-มาแรง", "forecast_units"] > base.loc["SKU-มาแรง", "forecast_units"]
    assert tilted.loc["SKU-ตก", "forecast_units"] < base.loc["SKU-ตก", "forecast_units"]
    # ของสองตัวนี้ราคาเท่ากัน ยอดรวมจำนวนชิ้นจึงต้องเท่าเดิม (เกลี่ยกันเอง ไม่ใช่เพิ่มยอดร้าน)
    assert tilted["forecast_units"].sum() == pytest.approx(base["forecast_units"].sum())
    # และขยับได้ไม่เกินเพดานที่ตั้งไว้
    ratio = tilted.loc["SKU-มาแรง", "forecast_units"] / base.loc["SKU-มาแรง", "forecast_units"]
    assert ratio <= fc_mod.SHARE_MOVE_MAX + 0.01
