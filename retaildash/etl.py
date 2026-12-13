"""ขั้นตอนอัปเดตข้อมูลอัตโนมัติ: อ่านไฟล์ -> ทำความสะอาด -> ตรวจ -> เขียนลงฐานข้อมูล

เรียกได้ 3 ทาง และได้ผลเหมือนกันทุกทาง
  1. ปุ่ม "อัปเดตข้อมูลตอนนี้" ในแดชบอร์ด
  2. คำสั่ง  python scripts/run_etl.py
  3. ตารางเวลาอัตโนมัติ (GitHub Actions / Task Scheduler / cron)

รันซ้ำได้ไม่จำกัด ยอดไม่บวม เพราะเขียนแบบ upsert ด้วย row_key
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from . import drive as drive_mod, fmt, stock as stock_mod
from .config import RAW_DIR, SETTINGS, MAX_SOURCES
from . import storage
from .sources import load_many

DATA_GLOBS = ("*.csv", "*.xlsx", "*.xls")


@dataclass
class EtlReport:
    run_id: int
    rows_in: int
    rows_new: int
    sources: list[str]
    clean_log: pd.DataFrame
    checks: list[dict]
    status: str
    message: str = ""
    stock_rows: int = 0
    drive: "drive_mod.SyncResult" = field(default_factory=lambda: drive_mod.SyncResult())

    @property
    def ok(self) -> bool:
        return self.status == "success"


def discover_files(folder: Path | str = RAW_DIR) -> list[Path]:
    folder = Path(folder)
    files: list[Path] = []
    for pattern in DATA_GLOBS:
        files.extend(sorted(folder.glob(pattern)))
    return [f for f in files if not f.name.startswith("~$")]


def import_stock_files(files: list[Path], engine=None) -> int:
    """นำเข้าไฟล์ของคงเหลือ คืนจำนวนรายการที่บันทึก — ไม่แตะตารางยอดขาย"""
    frames = []
    for path in files:
        try:
            frame = stock_mod.load_file(path)
        except Exception:  # noqa: BLE001 — ไฟล์สต๊อกเสียหนึ่งไฟล์ ต้องไม่ล้มทั้งรอบ
            continue
        if not frame.empty:
            frames.append(frame)
    if not frames:
        return 0
    merged = pd.concat(frames, ignore_index=True).drop_duplicates(
        subset="product_id", keep="last")
    return storage.upsert_stock(merged, engine)


def quality_checks(df: pd.DataFrame) -> list[dict]:
    """ด่านตรวจก่อนเผยแพร่ตัวเลข — ถ้าข้อไหนไม่ผ่าน จะขึ้นเตือนบนแดชบอร์ด ไม่ปล่อยผ่านเงียบ ๆ"""
    checks: list[dict] = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append({"ด่านตรวจ": name, "ผ่าน": bool(passed), "รายละเอียด": detail})

    add("มียอดขายอยู่ในระบบ", len(df) > 0, f"{len(df):,} รายการ")
    if df.empty:
        return checks

    add("ไม่มียอดขายติดลบ", bool((df["revenue"] >= 0).all()),
        f"รายการที่น้อยที่สุดคือ {fmt.baht(df['revenue'].min())}")
    add("ไม่มีวันที่ในอนาคต",
        bool((df["order_date"] <= pd.Timestamp.today().normalize() + pd.Timedelta(days=1)).all()),
        f"ขายล่าสุด {fmt.thai_date(df['order_date'].max())}")
    add("ทุกรายการมีวันที่ สินค้า และยอดเงินครบ",
        bool(df[["order_date", "product_id", "revenue"]].notna().all().all()),
        "ไม่มีช่องไหนว่าง")

    span_days = (df["order_date"].max() - df["order_date"].min()).days + 1
    covered = df["order_date"].dt.normalize().nunique()
    add("ไม่มีช่วงที่ข้อมูลขาดหายไป", covered >= span_days * 0.95,
        f"มียอดขาย {covered} จาก {span_days} วัน")

    recent = df["order_date"].max()
    add("ข้อมูลใหม่พอ ไม่เก่าเกิน 7 วัน",
        (pd.Timestamp.today().normalize() - recent).days <= 7,
        f"ล่าสุด {fmt.thai_date(recent)}")
    return checks


def run(folder: Path | str = RAW_DIR, engine=None, max_sources: int = MAX_SOURCES,
        pull_drive: bool = True) -> EtlReport:
    """อัปเดตข้อมูลหนึ่งรอบ

    ถ้าร้านต่อโฟลเดอร์ Google Drive ไว้ จะดึงไฟล์ใหม่จากโฟลเดอร์นั้นมาก่อนเสมอ
    ต่อ Drive ไม่ได้ก็ยังอ่านไฟล์ที่มีอยู่ต่อไปตามปกติ
    """
    engine = engine or storage.get_engine()
    storage.init_db(engine)

    sync = drive_mod.sync(folder, engine) if pull_drive else drive_mod.SyncResult()

    found = discover_files(folder)
    stock_files = [f for f in found if stock_mod.is_stock_file(f)]
    files = [f for f in found if f not in stock_files]
    stock_rows = import_stock_files(stock_files, engine) if stock_files else 0
    if not files:
        run_id = storage.start_run([], 0, engine)
        storage.finish_run(run_id, 0, "empty", f"ไม่พบไฟล์ข้อมูลใน {folder}", engine)
        return EtlReport(run_id, 0, 0, [], pd.DataFrame(), [], "empty",
                         f"ไม่พบไฟล์ข้อมูลในโฟลเดอร์ {folder}", stock_rows=stock_rows,
                         drive=sync)

    run_id = storage.start_run([f.name for f in files], 0, engine)
    try:
        data, clean_log = load_many(files, max_sources=max_sources)
        checks = quality_checks(data)
        failed = [c for c in checks if not c["ผ่าน"]]
        rows_new = storage.upsert_sales(data, engine)
        storage.save_clean_log(run_id, clean_log, engine)

        status = "success" if not failed else "warning"
        message = "" if not failed else "ด่านตรวจไม่ผ่าน: " + ", ".join(c["ด่านตรวจ"] for c in failed)
        storage.finish_run(run_id, rows_new, status, message, engine, rows_in=len(data))
        if rows_new:
            _warm_calculations(engine)
        return EtlReport(run_id, len(data), rows_new, sorted(data["channel"].unique().tolist()),
                         clean_log, checks, status, message, stock_rows=stock_rows, drive=sync)
    except Exception as exc:  # noqa: BLE001 — บันทึกความผิดพลาดไว้ในประวัติ แล้วส่งต่อให้ผู้เรียก
        storage.finish_run(run_id, 0, "error", str(exc), engine)
        raise


def _warm_calculations(engine=None) -> None:
    """คำนวณพยากรณ์กับตารางสั่งของไว้ล่วงหน้าทันทีที่ข้อมูลเปลี่ยน

    คนเปิดแดชบอร์ดคนแรกจะได้เห็นผลทันที ไม่ต้องรอทดสอบย้อนหลัง
    """
    try:
        from . import forecast_store      # noqa: PLC0415 — เรียกเฉพาะท้ายรอบ ETL

        sales = storage.load_sales(engine)
        try:
            stock = storage.load_stock(engine)
        except Exception:  # noqa: BLE001
            stock = None
        forecast_store.warm(sales, stock, engine)
    except Exception:  # noqa: BLE001 — งานเสริม ห้ามทำให้รอบ ETL ล้ม
        pass


def is_stale(engine=None, hours: int | None = None) -> bool:
    """ข้อมูลเก่าเกินกำหนดหรือยัง — ใช้ตัดสินว่าจะอัปเดตเองอัตโนมัติไหม"""
    hours = hours if hours is not None else SETTINGS.refresh_every_hours
    info = storage.last_run(engine)
    if not info or not info.get("finished_at") or info.get("status") == "error":
        return True
    finished = pd.to_datetime(info["finished_at"]).to_pydatetime()
    return (dt.datetime.now() - finished) > dt.timedelta(hours=hours)


def ensure_fresh(engine=None, hours: int | None = None) -> EtlReport | None:
    """เรียกตอนเปิดแดชบอร์ด: ถ้าข้อมูลเก่าแล้วให้อัปเดตเองเงียบ ๆ"""
    if not is_stale(engine, hours):
        return None
    return run(engine=engine)
