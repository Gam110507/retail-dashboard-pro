"""เก็บผลพยากรณ์ไว้ในฐานข้อมูล — ข้อมูลไม่เปลี่ยนก็ไม่ต้องคำนวณใหม่

ทำไมไม่ใช้ `st.cache_data` อย่างเดียว: cache ของ Streamlit อยู่ในหน่วยความจำของแอป
พอแอปบนคลาวด์หลับแล้วตื่น หรือมี push โค้ดใหม่ cache หายหมด คนเปิดคนแรกต้องรอ
ทดสอบย้อนหลัง (backtest) ใหม่ทุกครั้ง

จึงเก็บ "ผลที่คำนวณแล้ว" ลงตาราง `app_meta` พร้อม **รุ่นของข้อมูล** (จำนวนแถว + วันที่ล่าสุด
+ ยอดรวม) เปิดหน้ามาก็แค่อ่านของเก่ามาใช้ ถ้ารุ่นข้อมูลตรงกัน และคำนวณใหม่เฉพาะตอน
ข้อมูลเปลี่ยนจริง (อัปโหลดไฟล์ · ดึงจาก Google Drive · สร้างข้อมูลตัวอย่างใหม่)
"""

from __future__ import annotations

import base64
import json
import zlib

import numpy as np
import pandas as pd

from . import forecast as fc_mod, metrics, storage

PREFIX = "calc:"

#: ขนาดสูงสุดที่ยอมเก็บลงฐานข้อมูล (หลังบีบอัด) — กันแถวใหญ่เกินจำเป็น
MAX_BLOB = 2_000_000


def data_version(df: pd.DataFrame) -> str:
    """รุ่นของข้อมูล — เปลี่ยนเมื่อยอดขายเปลี่ยนเท่านั้น"""
    return metrics.frame_token(df)


# ---------------------------------------------------------------- อ่าน/เขียน

def _encode(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return base64.b64encode(zlib.compress(raw, 6)).decode("ascii")


def _decode(blob: str) -> dict | None:
    try:
        return json.loads(zlib.decompress(base64.b64decode(blob)).decode("utf-8"))
    except Exception:       # noqa: BLE001 — ของเก่าอ่านไม่ออกก็แค่คำนวณใหม่
        return None


def get(name: str, version: str, engine=None) -> dict | None:
    try:
        blob = storage.get_meta(PREFIX + name, "", engine) or ""
    except Exception:       # noqa: BLE001 — ต่อฐานไม่ได้ก็คำนวณสด
        return None
    if not blob:
        return None
    payload = _decode(blob)
    if not payload or payload.get("version") != version:
        return None
    return payload


def put(name: str, version: str, payload: dict, engine=None) -> None:
    payload = {**payload, "version": version}
    blob = _encode(payload)
    if len(blob) > MAX_BLOB:
        return
    try:
        storage.set_meta(PREFIX + name, blob, engine)
    except Exception:       # noqa: BLE001 — เก็บไม่ได้ก็ไม่เป็นไร แค่ช้าลงรอบหน้า
        pass


def _df_out(df: pd.DataFrame) -> str:
    return df.to_json(orient="split", date_format="iso")


def _df_in(text: str, date_cols: tuple[str, ...] = ()) -> pd.DataFrame:
    from io import StringIO       # noqa: PLC0415

    df = pd.read_json(StringIO(text), orient="split")
    for col in date_cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col])
    return df


# ---------------------------------------------------------------- พยากรณ์ + ความแม่น

def _pack_backtest(bt: fc_mod.Backtest, fc: pd.DataFrame) -> dict:
    return {
        "fc": _df_out(fc),
        "summary": _df_out(bt.summary),
        "per_fold": _df_out(bt.per_fold),
        "detail": _df_out(bt.detail),
        "residuals": [float(v) for v in bt.residuals],
        "best_lam": float(bt.best_lam),
        "horizon": int(bt.horizon),
        "folds": int(bt.folds),
    }


def _unpack_backtest(payload: dict) -> tuple[fc_mod.Backtest, pd.DataFrame]:
    bt = fc_mod.Backtest(
        per_fold=_df_in(payload["per_fold"]),
        summary=_df_in(payload["summary"]),
        residuals=np.array(payload["residuals"], dtype=float),
        best_lam=float(payload["best_lam"]),
        horizon=int(payload["horizon"]),
        folds=int(payload["folds"]),
        detail=_df_in(payload["detail"], date_cols=("วันที่",)),
    )
    return bt, _df_in(payload["fc"], date_cols=("วันที่",))


def forecast_bundle(daily: pd.Series, version: str, horizon: int, folds: int,
                    engine=None) -> tuple[fc_mod.Backtest, pd.DataFrame]:
    """ผลพยากรณ์ + ตัวเลขความแม่น — อ่านของที่เก็บไว้ก่อน คำนวณใหม่เฉพาะตอนข้อมูลเปลี่ยน"""
    name = f"forecast|{horizon}|{folds}"
    saved = get(name, version, engine)
    if saved:
        try:
            return _unpack_backtest(saved)
        except Exception:   # noqa: BLE001 — ของเก่าหน้าตาไม่ตรงก็คำนวณใหม่
            pass
    bt = fc_mod.backtest(daily, horizon=horizon, folds=folds)
    fc = fc_mod.forecast(daily, horizon, bt)
    put(name, version, _pack_backtest(bt, fc), engine)
    return bt, fc


# ---------------------------------------------------------------- ตารางสั่งของ

def reorder_plan(df: pd.DataFrame, daily: pd.Series, version: str, cover_days: int,
                 stock: pd.DataFrame | None = None, engine=None) -> pd.DataFrame:
    """ตาราง "ควรสั่งอะไรบ้าง" — เก็บผลไว้เหมือนกัน เพราะใช้ตัวพยากรณ์ตัวเดียวกัน"""
    stock_token = "ไม่มี" if stock is None or stock.empty else \
        f"{len(stock)}|{float(stock['qty_on_hand'].sum()):.0f}"
    name = f"reorder|v2|{cover_days}|{stock_token}"
    saved = get(name, version, engine)
    if saved:
        try:
            return _df_in(saved["plan"])
        except Exception:   # noqa: BLE001
            pass
    plan = fc_mod.reorder_plan(df, daily, cover_days=cover_days, stock=stock)
    put(name, version, {"plan": _df_out(plan)}, engine)
    return plan


# ---------------------------------------------------------------- คำนวณล่วงหน้า

def warm(df: pd.DataFrame, stock: pd.DataFrame | None = None, engine=None,
         horizon: int = 30, folds: int = 6) -> list[str]:
    """คำนวณไว้ล่วงหน้าทันทีที่ข้อมูลเปลี่ยน (เรียกท้ายรอบ ETL)

    คนเปิดแดชบอร์ดคนแรกจะได้ไม่ต้องรอ backtest
    """
    done: list[str] = []
    if df is None or df.empty:
        return done
    version = data_version(df)
    daily = metrics.daily_revenue(df)
    if len(daily) >= 400:
        try:
            forecast_bundle(daily, version, horizon, folds, engine)
            done.append(f"พยากรณ์ {horizon} วัน")
        except Exception:   # noqa: BLE001 — งานเบื้องหลัง ห้ามล้มรอบ ETL
            pass
    if len(daily) >= 30:
        for cover in fc_mod.COVER_CHOICES:
            try:
                reorder_plan(df, daily, version, cover, stock, engine)
                done.append(f"ตารางสั่งของ {cover} วัน")
            except Exception:   # noqa: BLE001
                pass
    return done
