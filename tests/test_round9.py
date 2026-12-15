"""เทสต์รอบ 9 — ถ้อยคำและสิ่งที่เอามาแสดงให้เจ้าของร้านอ่านรู้เรื่อง

ไม่มีการแก้สูตรหรือโมเดล เทสต์นี้คุมเฉพาะ "สิ่งที่ถูกเลือกมาแสดง"
"""

from __future__ import annotations

import pandas as pd

from retaildash import charts
from retaildash.views import forecast_view


def test_readable_factors_tat_trend_and_seasonality_out() -> None:
    coefs = pd.DataFrame({
        "ปัจจัย": ["แนวโน้ม", "ฤดูกาลปี_sin1", "ฤดูกาลปี_cos1", "วันเสาร์", "แคมเปญเลขเบิ้ล"],
        "ผลต่อยอดขาย": [0.5, 0.1, -0.1, 0.3, 0.9],
    })
    out = forecast_view._readable_factors(coefs)
    names = list(out["ปัจจัย"])
    assert "แนวโน้ม" not in names
    assert not any(str(n).startswith("ฤดูกาลปี_") for n in names)
    assert "วันโปรเลขเบิ้ล" in names
    assert "วันเสาร์" in names
    # ค่าตัวเลขของปัจจัยที่เหลือต้องไม่ถูกแตะ
    assert float(out.loc[out["ปัจจัย"] == "วันเสาร์", "ผลต่อยอดขาย"].iloc[0]) == 0.3


def test_readable_factors_keeps_order() -> None:
    coefs = pd.DataFrame({
        "ปัจจัย": ["แคมเปญเลขเบิ้ล", "แนวโน้ม", "วันอาทิตย์"],
        "ผลต่อยอดขาย": [0.9, 0.5, 0.2],
    })
    out = forecast_view._readable_factors(coefs)
    assert list(out["ปัจจัย"]) == ["วันโปรเลขเบิ้ล", "วันอาทิตย์"]


def _factors(**values: float) -> pd.DataFrame:
    return pd.DataFrame({"ปัจจัย": list(values), "ผลต่อยอดขาย": list(values.values())})


def test_factor_bars_start_at_zero_and_drop_tiny_effects() -> None:
    fig = charts.factor_bars(_factors(วันโปร=1.18, วันเสาร์=0.137, วันพฤหัสบดี=0.011))
    assert list(fig.data[0].y) == ["วันเสาร์", "วันโปร"]
    assert fig.layout.xaxis.range[0] == 0


def test_factor_bars_keep_real_negative_effects() -> None:
    fig = charts.factor_bars(_factors(วันโปร=1.18, วันพฤหัสบดี=-0.039))
    assert "วันพฤหัสบดี" in fig.data[0].y
    assert -5 < fig.layout.xaxis.range[0] < -3.9      # เว้นเท่าที่แท่งลบใช้จริง
    assert [a.text for a in fig.layout.annotations] == ["-3.9%"]


def test_factor_bar_labels_never_rotate() -> None:
    fig = charts.factor_bars(_factors(วันโปร=1.18, สงกรานต์=0.094, วันศุกร์=0.081))
    assert fig.data[0].textangle == 0
    assert list(fig.data[0].textposition) == ["outside", "outside", "inside"]
