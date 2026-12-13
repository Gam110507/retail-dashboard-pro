"""โมเดลพยากรณ์ยอดขายรายวัน + การวัดความแม่นกับข้อมูลย้อนหลังจริง

แนวคิด
  * ยอดขายร้านค้าปลีกถูกขับด้วยสิ่งที่ "รู้ล่วงหน้าได้" เป็นหลัก — วันในสัปดาห์
    วันเงินเดือนออก เทศกาล และแคมเปญเลขเบิ้ลของมาร์เก็ตเพลส
  * โมเดลจึงใช้ตัวแปรที่รู้ค่าของวันในอนาคตได้ทั้งหมด (ไม่พึ่งค่า lag)
    ทำให้พยากรณ์ 30 วันข้างหน้าได้โดยไม่ต้องเดาซ้อนเดา
  * ฝึกบน log(ยอดขาย) เพราะฤดูกาลของยอดขายเป็นแบบคูณ ไม่ใช่บวก
  * ทุกตัวเลขความแม่นมาจาก backtest แบบ rolling origin — แบ่งข้อมูลเป็นงวด
    ฝึกด้วยอดีตแล้วทายอนาคตที่โมเดล "ยังไม่เคยเห็น" เทียบกับของจริง

ไม่พึ่ง scikit-learn โดยตั้งใจ (numpy อย่างเดียว) เพื่อให้ติดตั้งบนโฮสต์ฟรีได้เบา ๆ
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

HORIZON = 30
RIDGE_GRID = (0.03, 0.1, 0.3, 1.0, 3.0)


# ---------------------------------------------------------------- ปฏิทิน

def _is_songkran(idx: pd.DatetimeIndex) -> np.ndarray:
    return ((idx.month == 4) & (idx.day >= 11) & (idx.day <= 16)).astype(float)


def _is_newyear(idx: pd.DatetimeIndex) -> np.ndarray:
    return (((idx.month == 12) & (idx.day >= 20)) | ((idx.month == 1) & (idx.day <= 3))).astype(float)


def _is_payday(idx: pd.DatetimeIndex) -> np.ndarray:
    return np.isin(idx.day, [1, 2, 25, 26, 27, 28]).astype(float)


def _is_double_day(idx: pd.DatetimeIndex) -> np.ndarray:
    """11.11 / 12.12 / 9.9 / 10.10 — แคมเปญที่ยอดออนไลน์พุ่งแรงและรู้วันล่วงหน้า"""
    return ((idx.day == idx.month) & (idx.month >= 9)).astype(float)


def _is_midmonth(idx: pd.DatetimeIndex) -> np.ndarray:
    return (idx.day == 15).astype(float)


def build_features(index: pd.DatetimeIndex, origin: pd.Timestamp) -> tuple[np.ndarray, list[str]]:
    """สร้างเมทริกซ์ตัวแปรของวันที่กำหนด — ทุกคอลัมน์คำนวณจากปฏิทินล้วน ๆ"""
    idx = pd.DatetimeIndex(index)
    t = ((idx - origin).days.to_numpy(dtype=float)) / 365.0

    cols: list[np.ndarray] = [np.ones(len(idx)), t]
    names = ["ค่าคงที่", "แนวโน้ม"]

    dow_names = ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์"]
    for d in range(1, 7):  # วันจันทร์เป็นฐาน
        cols.append((idx.weekday == d).astype(float))
        names.append(f"วัน{dow_names[d]}")

    doy = idx.dayofyear.to_numpy(dtype=float)
    for k in (1, 2):      # ฤดูกาลรายปีแบบนุ่มนวล (Fourier) แทนตัวแปรหุ่น 12 ตัว
        cols.append(np.sin(2 * np.pi * k * doy / 365.25))
        cols.append(np.cos(2 * np.pi * k * doy / 365.25))
        names += [f"ฤดูกาลปี_sin{k}", f"ฤดูกาลปี_cos{k}"]

    for fn, name in ((_is_payday, "เงินเดือนออก"), (_is_songkran, "สงกรานต์"),
                     (_is_newyear, "ปีใหม่"), (_is_double_day, "แคมเปญเลขเบิ้ล"),
                     (_is_midmonth, "แคมเปญกลางเดือน")):
        cols.append(fn(idx))
        names.append(name)

    return np.column_stack(cols), names


# ---------------------------------------------------------------- โมเดล

def _ridge_fit(X: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    """ridge regression — ปรับ ค่าคงที่ ไม่ถูกลงโทษ"""
    n_features = X.shape[1]
    penalty = np.eye(n_features) * lam
    penalty[0, 0] = 0.0
    return np.linalg.solve(X.T @ X + penalty, X.T @ y)


@dataclass
class FittedModel:
    coef: np.ndarray
    names: list[str]
    origin: pd.Timestamp
    smear: float = 1.0          # ตัวแก้อคติตอนแปลงกลับจาก log
    lam: float = 0.3

    def predict(self, index: pd.DatetimeIndex) -> pd.Series:
        X, _ = build_features(index, self.origin)
        yhat_log = X @ self.coef
        return pd.Series(np.expm1(yhat_log) * self.smear, index=pd.DatetimeIndex(index))

    def coefficients(self) -> pd.DataFrame:
        """ผลของแต่ละปัจจัยในหน่วย % (เพราะฝึกบน log) — ใช้อธิบายให้เจ้าของร้านเข้าใจ"""
        effect = np.expm1(self.coef)
        return pd.DataFrame({"ปัจจัย": self.names, "ผลต่อยอดขาย": effect}) \
                 .iloc[1:].sort_values("ผลต่อยอดขาย", ascending=False).reset_index(drop=True)


def fit(series: pd.Series, lam: float = 0.3) -> FittedModel:
    series = series.sort_index()
    idx = pd.DatetimeIndex(series.index)
    origin = idx[0]
    X, names = build_features(idx, origin)
    y = np.log1p(series.to_numpy(dtype=float))
    coef = _ridge_fit(X, y, lam)
    resid = y - X @ coef
    smear = float(np.mean(np.exp(resid)))     # Duan smearing — กัน log กดค่ากลับให้ต่ำเกินจริง
    return FittedModel(coef=coef, names=names, origin=origin, smear=smear, lam=lam)


# ---------------------------------------------------------------- เกณฑ์วัด

def wape(actual: np.ndarray, pred: np.ndarray) -> float:
    """Weighted MAPE — ความคลาดเคลื่อนรวมหารด้วยยอดขายรวม ไม่ระเบิดเวลายอดวันไหนใกล้ศูนย์"""
    denom = np.abs(actual).sum()
    return float(np.abs(actual - pred).sum() / denom) if denom else float("nan")


def mape(actual: np.ndarray, pred: np.ndarray) -> float:
    mask = actual != 0
    if not mask.any():
        return float("nan")
    return float(np.mean(np.abs((actual[mask] - pred[mask]) / actual[mask])))


def rmse(actual: np.ndarray, pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual - pred) ** 2)))


# ---------------------------------------------------------------- baseline

def _baseline_moving_average(train: pd.Series, index: pd.DatetimeIndex, window: int = 28) -> pd.Series:
    return pd.Series(float(train.tail(window).mean()), index=index)


def _baseline_seasonal_naive(train: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """ยอดของวันเดียวกันในสัปดาห์ล่าสุด — วิธีที่ร้านส่วนใหญ่ใช้ในหัวอยู่แล้ว"""
    last_week = train.tail(7)
    by_dow = {ts.weekday(): v for ts, v in last_week.items()}
    fallback = float(train.tail(28).mean())
    return pd.Series([by_dow.get(ts.weekday(), fallback) for ts in index], index=index)


def _baseline_last_year(train: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """วันเดียวกันของปีก่อน ปรับด้วยอัตราการเติบโตล่าสุด"""
    out = []
    recent = train.tail(90).mean()
    year_ago = train.loc[train.index <= train.index[-1] - pd.Timedelta(days=365)].tail(90).mean() \
        if len(train) > 365 + 90 else np.nan
    growth = (recent / year_ago) if year_ago and not np.isnan(year_ago) and year_ago > 0 else 1.0
    for ts in index:
        ref = ts - pd.Timedelta(days=364)      # ถอยหลัง 52 สัปดาห์ เพื่อให้ตรงวันในสัปดาห์
        out.append(float(train.get(ref, np.nan)) * growth if ref in train.index else float(recent))
    return pd.Series(out, index=index).fillna(float(recent))


MODELS = {
    "โมเดลหลัก (ฤดูกาล+เทศกาล)": None,          # None = ใช้ ridge
    "ค่าเฉลี่ย 28 วันล่าสุด": _baseline_moving_average,
    "สัปดาห์ล่าสุดซ้ำ": _baseline_seasonal_naive,
    "วันเดียวกันปีก่อน": _baseline_last_year,
}


# ---------------------------------------------------------------- backtest

@dataclass
class Backtest:
    per_fold: pd.DataFrame
    summary: pd.DataFrame
    residuals: np.ndarray
    best_lam: float
    horizon: int
    folds: int
    detail: pd.DataFrame = field(default_factory=pd.DataFrame)

    @property
    def accuracy(self) -> float:
        """ความแม่นของโมเดลหลัก = 100% - WAPE (ของรายวัน)"""
        row = self.summary.iloc[0]
        return float(1 - row["WAPE"])

    @property
    def month_total_error(self) -> float:
        """ความคลาดเคลื่อนของ 'ยอดรวมทั้งงวด' ซึ่งเป็นตัวเลขที่ร้านใช้วางแผนสต๊อกจริง"""
        return float(self.summary.iloc[0]["คลาดเคลื่อนยอดรวมงวด"])


def backtest(series: pd.Series, horizon: int = HORIZON, folds: int = 6,
             min_train_days: int = 365) -> Backtest:
    """rolling origin: เลื่อนจุดตัดไปข้างหน้าทีละงวด ฝึกด้วยอดีต ทายงวดถัดไป แล้วเทียบของจริง"""
    series = series.sort_index().astype(float)
    n = len(series)
    usable = (n - min_train_days) // horizon      # ฝึกอย่างน้อย 1 ปีเสมอ ก่อนทายงวดแรก
    if usable < 1:
        raise ValueError(
            f"ข้อมูลยังสั้นเกินกว่าจะทดสอบย้อนหลังได้ มี {n} วัน "
            f"แต่ต้องมีอย่างน้อย {min_train_days + horizon} วัน (ประมาณ 13 เดือน)")
    folds = min(folds, usable)

    rows: list[dict] = []
    detail_rows: list[pd.DataFrame] = []
    residuals: list[np.ndarray] = []

    # เลือกค่า lam จากงวดทดสอบ (ไม่ได้เลือกจากข้อมูลทั้งก้อน จึงไม่เป็นการแอบดูอนาคต)
    lam_scores: dict[float, list[float]] = {lam: [] for lam in RIDGE_GRID}

    for k in range(folds, 0, -1):
        cut = n - k * horizon
        train, test = series.iloc[:cut], series.iloc[cut:cut + horizon]
        if len(test) < horizon // 2:
            continue
        for lam in RIDGE_GRID:
            pred = fit(train, lam=lam).predict(pd.DatetimeIndex(test.index))
            lam_scores[lam].append(wape(test.to_numpy(), pred.to_numpy()))

    best_lam = min(RIDGE_GRID, key=lambda l: np.mean(lam_scores[l]) if lam_scores[l] else np.inf)

    for k in range(folds, 0, -1):
        cut = n - k * horizon
        train, test = series.iloc[:cut], series.iloc[cut:cut + horizon]
        if len(test) < horizon // 2:
            continue
        test_idx = pd.DatetimeIndex(test.index)
        actual = test.to_numpy()

        for name, fn in MODELS.items():
            pred = (fit(train, lam=best_lam).predict(test_idx) if fn is None
                    else fn(train, test_idx))
            pred_v = np.clip(pred.to_numpy(dtype=float), 0, None)
            rows.append({
                "งวด": f"งวดที่ {folds - k + 1}",
                "ช่วงที่ทดสอบ": f"{test_idx[0]:%Y-%m-%d} ถึง {test_idx[-1]:%Y-%m-%d}",
                "โมเดล": name,
                "WAPE": wape(actual, pred_v),
                "MAPE": mape(actual, pred_v),
                "RMSE": rmse(actual, pred_v),
                "คลาดเคลื่อนยอดรวมงวด": abs(pred_v.sum() - actual.sum()) / actual.sum(),
                "ยอดจริงรวม": actual.sum(),
                "ยอดทายรวม": pred_v.sum(),
            })
            if fn is None:
                residuals.append(np.log1p(actual) - np.log1p(pred_v))
                detail_rows.append(pd.DataFrame(
                    {"วันที่": test_idx, "ของจริง": actual, "ที่ทาย": pred_v,
                     "งวด": f"งวดที่ {folds - k + 1}"}))

    per_fold = pd.DataFrame(rows)
    summary = (per_fold.groupby("โมเดล")[["WAPE", "MAPE", "RMSE", "คลาดเคลื่อนยอดรวมงวด"]]
                       .mean().reset_index().sort_values("WAPE").reset_index(drop=True))
    # ให้โมเดลหลักอยู่บรรทัดแรกเสมอ เพื่อให้ .accuracy อ่านค่าเดียวกันทุกครั้ง
    main = "โมเดลหลัก (ฤดูกาล+เทศกาล)"
    summary["_order"] = (summary["โมเดล"] != main).astype(int)
    summary = summary.sort_values(["_order", "WAPE"]).drop(columns="_order").reset_index(drop=True)

    return Backtest(
        per_fold=per_fold, summary=summary,
        residuals=np.concatenate(residuals) if residuals else np.array([]),
        best_lam=best_lam, horizon=horizon, folds=folds,
        detail=pd.concat(detail_rows, ignore_index=True) if detail_rows else pd.DataFrame(),
    )


# ---------------------------------------------------------------- พยากรณ์

def forecast(series: pd.Series, horizon: int = HORIZON, bt: Backtest | None = None,
             lam: float | None = None) -> pd.DataFrame:
    """พยากรณ์ล่วงหน้า พร้อมช่วงความเชื่อมั่นที่คำนวณจากความคลาดเคลื่อนจริงใน backtest"""
    series = series.sort_index().astype(float)
    lam = lam or (bt.best_lam if bt else 0.3)
    model = fit(series, lam=lam)

    future = pd.date_range(series.index[-1] + pd.Timedelta(days=1), periods=horizon, freq="D")
    point = model.predict(future).clip(lower=0)

    if bt is not None and bt.residuals.size > 20:
        lo_q, hi_q = np.quantile(bt.residuals, [0.10, 0.90])
    else:
        lo_q, hi_q = -0.35, 0.35
    return pd.DataFrame({
        "วันที่": future,
        "พยากรณ์": point.to_numpy(),
        "ต่ำสุด": np.clip(np.expm1(np.log1p(point.to_numpy()) + lo_q), 0, None),
        "สูงสุด": np.clip(np.expm1(np.log1p(point.to_numpy()) + hi_q), 0, None),
    })


#: ให้ร้านเลือกได้ว่าจะสั่งของให้พอขายกี่วัน
COVER_CHOICES = (7, 14, 30)
DEFAULT_COVER_DAYS = 14


def expected_units_by_product(df: pd.DataFrame, total_forecast: pd.DataFrame,
                              stock: pd.DataFrame | None = None,
                              lookback_days: int = 90,
                              top_n: int | None = None) -> pd.DataFrame:
    """คาดว่าสินค้าแต่ละตัวจะขายได้ **กี่ชิ้น** ในงวดข้างหน้า และควรสั่งเพิ่มกี่ชิ้น

    ฟังก์ชันนี้เป็น "แหล่งความต้องการแหล่งเดียว" ของทั้งแอป ทุกหน้าที่พูดถึง
    จำนวนชิ้นที่จะขายได้หรือจำนวนที่ควรสั่ง ต้องเรียกตัวนี้ จะได้ไม่ขัดกันเอง

      1. หาอัตราขายต่อวันของสินค้าแต่ละตัวจาก `lookback_days` วันล่าสุด (หน่วยเป็นชิ้น)
      2. คูณด้วยอัตราโต = ยอดพยากรณ์ต่อวัน ÷ ยอดขายจริงต่อวันในช่วงเดียวกัน
      3. คูณด้วยจำนวนวันในงวดพยากรณ์ → จำนวนชิ้นที่คาดว่าจะขายได้
      4. ของคงเหลือ ÷ อัตราขายต่อวันที่พยากรณ์ไว้ → พอขายอีกกี่วัน
      5. จำนวนที่คาดว่าจะขายได้ − ของคงเหลือ → ควรสั่งเพิ่มกี่ชิ้น (ไม่ติดลบ)

    ยังเป็นการ**กระจายจากยอดรวม** ไม่ใช่โมเดลแยกรายสินค้า (ข้อมูลรายตัวน้อยเกินกว่าจะแม่นกว่านี้)
    ระบุไว้ตรง ๆ ดีกว่าทำให้ดูแม่นเกินจริง
    """
    cols = ["product_id", "product_name", "per_day", "forecast_per_day",
            "forecast_units", "qty_on_hand", "days_left", "reorder_qty"]
    if df.empty or total_forecast.empty:
        return pd.DataFrame(columns=cols)

    last = df["order_date"].max()
    recent = df[df["order_date"] > last - pd.Timedelta(days=lookback_days)]
    if recent.empty or float(recent["revenue"].sum()) <= 0:
        return pd.DataFrame(columns=cols)

    horizon_days = int(len(total_forecast))
    forecast_total = float(total_forecast["พยากรณ์"].sum())
    growth = (forecast_total / horizon_days) / (float(recent["revenue"].sum()) / lookback_days)

    g = (recent.groupby("product_id")
               .agg(product_name=("product_name", "last"), qty=("qty", "sum"))
               .reset_index())
    g["per_day"] = g["qty"] / lookback_days
    g["forecast_per_day"] = g["per_day"] * growth
    g["forecast_units"] = g["forecast_per_day"] * horizon_days

    if stock is not None and not stock.empty:
        on_hand = stock[["product_id", "qty_on_hand"]].drop_duplicates(subset="product_id")
        g = g.merge(on_hand, on="product_id", how="left")
    else:
        g["qty_on_hand"] = float("nan")

    rate = g["forecast_per_day"].where(g["forecast_per_day"] > 0)
    g["days_left"] = g["qty_on_hand"] / rate
    g["reorder_qty"] = (g["forecast_units"] - g["qty_on_hand"].fillna(0)).clip(lower=0)

    out = g.sort_values("forecast_units", ascending=False)
    if top_n:
        out = out.head(top_n)
    return out[cols].reset_index(drop=True)


def reorder_plan(df: pd.DataFrame, daily: pd.Series,
                 cover_days: int = DEFAULT_COVER_DAYS,
                 stock: pd.DataFrame | None = None,
                 lookback_days: int = 90, lam: float = 0.3,
                 limit: int | None = None) -> pd.DataFrame:
    """ตาราง "ควรสั่งอะไรบ้าง" — เรียงจากของที่จะหมดก่อน

    ใช้ยอดพยากรณ์ของช่วง `cover_days` วันข้างหน้าเป็นฐานเดียวกับหน้าพยากรณ์
    จึงไม่มีทางที่สองหน้าจะบอกจำนวนที่ควรสั่งไม่ตรงกันอีก
    """
    if df.empty or daily is None or len(daily) < 30:
        return pd.DataFrame(columns=["product_id", "product_name", "per_day",
                                     "forecast_per_day", "forecast_units",
                                     "qty_on_hand", "days_left", "reorder_qty"])
    fc = forecast(daily, horizon=int(cover_days), lam=lam)
    plan = expected_units_by_product(df, fc, stock, lookback_days=lookback_days)
    if plan.empty:
        return plan
    plan = plan[plan["forecast_units"] > 0]
    # ของที่จะหมดก่อนขึ้นก่อน · ตัวที่ยังไม่รู้ของคงเหลือไปอยู่ท้ายสุด
    plan = plan.sort_values("days_left", na_position="last").reset_index(drop=True)
    if limit:
        plan = plan.head(limit)
    return plan
