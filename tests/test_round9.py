"""เทสต์รอบ 9 — ถ้อยคำและสิ่งที่เอามาแสดงให้เจ้าของร้านอ่านรู้เรื่อง

ไม่มีการแก้สูตรหรือโมเดล เทสต์นี้คุมเฉพาะ "สิ่งที่ถูกเลือกมาแสดง"
"""

from __future__ import annotations

import pandas as pd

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
    assert "วันโปรเลขเบิ้ล (11.11, 12.12)" in names
    assert "วันเสาร์" in names
    # ค่าตัวเลขของปัจจัยที่เหลือต้องไม่ถูกแตะ
    assert float(out.loc[out["ปัจจัย"] == "วันเสาร์", "ผลต่อยอดขาย"].iloc[0]) == 0.3


def test_readable_factors_keeps_order() -> None:
    coefs = pd.DataFrame({
        "ปัจจัย": ["แคมเปญเลขเบิ้ล", "แนวโน้ม", "วันอาทิตย์"],
        "ผลต่อยอดขาย": [0.9, 0.5, 0.2],
    })
    out = forecast_view._readable_factors(coefs)
    assert list(out["ปัจจัย"]) == ["วันโปรเลขเบิ้ล (11.11, 12.12)", "วันอาทิตย์"]
