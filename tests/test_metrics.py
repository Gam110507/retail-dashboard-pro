"""ทดสอบการคำนวณตัวเลขที่ใช้ตัดสินใจ"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from retaildash import metrics  # noqa: E402


def make_df(n_days: int = 120, start: str = "2026-01-01") -> pd.DataFrame:
    rng = np.random.default_rng(1)
    rows = []
    for i, day in enumerate(pd.date_range(start, periods=n_days, freq="D")):
        for j in range(3):
            rows.append({
                "order_id": f"B{i:04d}-{j}",
                "order_date": day + pd.Timedelta(hours=10 + j * 4),
                "channel": ["pos", "shopee", "lazada"][j],
                "product_id": f"SKU-{j}",
                "product_name": f"สินค้า {j}",
                "category": "หมวด A" if j == 0 else "หมวด B",
                "qty": float(1 + j),
                "unit_price": 100.0,
                "discount": 0.0,
                "revenue": float(100 * (1 + j)),
                "customer_id": f"C{rng.integers(1, 50):03d}",
                "status": "completed",
            })
    return pd.DataFrame(rows)


def test_filter_period_includes_whole_last_day() -> None:
    df = make_df(10)
    last = df["order_date"].max().normalize()
    out = metrics.filter_period(df, last, last)
    assert len(out) == 3           # ครบทุกบิลของวันสุดท้าย รวมบิลตอนเย็น
    assert out["revenue"].sum() == 600.0


def test_daily_revenue_fills_missing_days_with_zero() -> None:
    df = make_df(5)
    df = df[df["order_date"].dt.day != 3]      # ลบวันที่ 3 ออกทั้งวัน
    daily = metrics.daily_revenue(df)
    assert len(daily) == 5
    assert daily.loc["2026-01-03"] == 0.0


def test_top_products_shares_sum_to_one() -> None:
    top = metrics.top_products(make_df(30), n=10)
    assert top["share"].sum() == pytest.approx(1.0)
    assert top["cum_share"].iloc[-1] == pytest.approx(1.0)
    assert list(top["revenue"]) == sorted(top["revenue"], reverse=True)


def test_by_weekday_uses_average_not_total() -> None:
    wd = metrics.by_weekday(make_df(28))
    assert len(wd) == 7
    assert wd["revenue_avg"].max() == pytest.approx(600.0)   # ยอดเท่ากันทุกวันในชุดทดสอบ


def test_mtd_compare_cuts_equal_days() -> None:
    df = make_df(70, start="2026-01-01")        # ถึง 11 มี.ค.
    out = metrics.mtd_compare(df)
    assert out["days_elapsed"] == 11
    assert out["is_partial"] is True
    # ยอดต่อวันคงที่ เดือนนี้ 11 วัน ต้องเท่ากับ 11 วันแรกของเดือนก่อน
    assert out["mom"] == pytest.approx(0.0)


def test_headline_kpis_deltas() -> None:
    df = make_df(60)
    cur = df[df["order_date"] >= "2026-02-01"]
    prev = df[df["order_date"] < "2026-02-01"]
    k = metrics.headline_kpis(cur, prev)
    assert k["orders"] == len(cur)
    assert set(k["delta"]) == {"revenue", "orders", "units", "basket"}


def test_hour_weekday_heat_keeps_hours() -> None:
    pivot = metrics.hour_weekday_heat(make_df(14))
    assert set(pivot.columns) == {10, 14, 18}
    assert pivot.shape[0] == 7
