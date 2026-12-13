"""ทดสอบโมเดลพยากรณ์และวิธีวัดความแม่น"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from retaildash import forecast  # noqa: E402


def synthetic_series(days: int = 800, noise: float = 0.05) -> pd.Series:
    """ยอดขายสมมติที่มีแนวโน้ม + วันในสัปดาห์ + วันเงินเดือนออก ตามแบบร้านจริง"""
    rng = np.random.default_rng(42)
    idx = pd.date_range("2024-01-01", periods=days, freq="D")
    base = 10_000 * (1 + 0.15 * np.arange(days) / 365)
    dow = np.array([1.0, 0.95, 0.98, 1.02, 1.15, 1.30, 1.20])[idx.weekday]
    payday = np.where(np.isin(idx.day, [1, 2, 25, 26, 27, 28]), 1.2, 1.0)
    values = base * dow * payday * rng.lognormal(0, noise, days)
    return pd.Series(values, index=idx)


def test_wape_and_mape_are_zero_for_perfect_prediction() -> None:
    actual = np.array([100.0, 200.0, 300.0])
    assert forecast.wape(actual, actual) == pytest.approx(0.0)
    assert forecast.mape(actual, actual) == pytest.approx(0.0)


def test_features_are_known_in_advance() -> None:
    """ตัวแปรของวันในอนาคตต้องสร้างได้โดยไม่ต้องรู้ยอดขาย — เงื่อนไขของการพยากรณ์หลายวัน"""
    idx = pd.date_range("2027-01-01", periods=30, freq="D")
    X, names = forecast.build_features(idx, pd.Timestamp("2024-01-01"))
    assert X.shape == (30, len(names))
    assert not np.isnan(X).any()


def test_model_beats_naive_baselines() -> None:
    s = synthetic_series()
    bt = forecast.backtest(s, horizon=30, folds=4)
    main = bt.summary.iloc[0]
    assert main["โมเดล"] == "โมเดลหลัก (ฤดูกาล+เทศกาล)"
    others = bt.summary[bt.summary["โมเดล"] != main["โมเดล"]]["WAPE"]
    assert main["WAPE"] < others.min()
    assert bt.accuracy > 0.85


def test_backtest_never_trains_on_the_tested_window() -> None:
    """งวดทดสอบต้องอยู่หลังข้อมูลที่ใช้ฝึกเสมอ ไม่งั้นความแม่นที่ได้จะเป็นตัวเลขหลอก"""
    s = synthetic_series(600)
    bt = forecast.backtest(s, horizon=30, folds=3)
    for fold, group in bt.detail.groupby("งวด"):
        first_tested = group["วันที่"].min()
        n_before = (s.index < first_tested).sum()
        assert n_before >= 365      # ฝึกด้วยอดีตอย่างน้อยหนึ่งปีก่อนทายงวดนั้น


def test_forecast_shape_and_bounds() -> None:
    s = synthetic_series()
    bt = forecast.backtest(s, horizon=30, folds=3)
    fc = forecast.forecast(s, horizon=30, bt=bt)
    assert len(fc) == 30
    assert fc["วันที่"].min() > s.index[-1]
    assert (fc["พยากรณ์"] >= 0).all()
    assert (fc["ต่ำสุด"] <= fc["พยากรณ์"]).all()
    assert (fc["สูงสุด"] >= fc["พยากรณ์"]).all()


def test_short_history_raises_clear_error() -> None:
    s = synthetic_series(200)
    with pytest.raises(ValueError, match="สั้นเกิน"):
        forecast.backtest(s, horizon=30, folds=4)


def test_coefficients_are_readable_percentages() -> None:
    s = synthetic_series()
    model = forecast.fit(s)
    coefs = model.coefficients()
    assert "วันเสาร์" in set(coefs["ปัจจัย"])
    saturday = coefs.loc[coefs["ปัจจัย"] == "วันเสาร์", "ผลต่อยอดขาย"].iloc[0]
    assert 0.15 < saturday < 0.45     # ของจริงในชุดทดสอบคือ +30%
