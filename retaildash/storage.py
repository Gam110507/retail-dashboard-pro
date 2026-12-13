"""ชั้นเก็บข้อมูล — PostgreSQL ถ้าตั้ง DATABASE_URL ไว้ ไม่งั้นใช้ SQLite ในเครื่อง

ออกแบบให้โค้ดฝั่งแดชบอร์ดไม่ต้องรู้ว่าเบื้องหลังเป็นฐานข้อมูลตัวไหน
ตารางหลัก
  sales_fact   ข้อมูลยอดขายรายบรรทัด (สคีมากลาง)
  etl_runs     ประวัติการอัปเดตข้อมูลแต่ละรอบ ใช้ตอบว่า "ข้อมูลอัปเดตล่าสุดเมื่อไร"
  clean_log    บันทึกกฎทำความสะอาดที่ทำงานในรอบนั้น
"""

from __future__ import annotations

import datetime as dt
from functools import lru_cache
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from .config import SETTINGS, CANONICAL_COLUMNS

SALES_TABLE = "sales_fact"
RUNS_TABLE = "etl_runs"
LOG_TABLE = "clean_log"
STOCK_TABLE = "stock_level"
META_TABLE = "app_meta"

_DDL_SQLITE = f"""
CREATE TABLE IF NOT EXISTS {SALES_TABLE} (
    order_id      TEXT,
    order_date    TIMESTAMP,
    channel       TEXT,
    product_id    TEXT,
    product_name  TEXT,
    category      TEXT,
    qty           REAL,
    unit_price    REAL,
    discount      REAL,
    revenue       REAL,
    customer_id   TEXT,
    status        TEXT,
    row_key       TEXT PRIMARY KEY
);
CREATE INDEX IF NOT EXISTS idx_sales_date ON {SALES_TABLE}(order_date);
CREATE INDEX IF NOT EXISTS idx_sales_product ON {SALES_TABLE}(product_id);
CREATE TABLE IF NOT EXISTS {RUNS_TABLE} (
    run_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TIMESTAMP,
    finished_at TIMESTAMP,
    rows_in     INTEGER,
    rows_new    INTEGER,
    sources     TEXT,
    status      TEXT,
    message     TEXT
);
CREATE TABLE IF NOT EXISTS {LOG_TABLE} (
    run_id  INTEGER,
    source  TEXT,
    rule    TEXT,
    rows    INTEGER,
    detail  TEXT
);
CREATE TABLE IF NOT EXISTS {STOCK_TABLE} (
    product_id    TEXT PRIMARY KEY,
    product_name  TEXT,
    qty_on_hand   REAL,
    updated_at    TIMESTAMP
);
CREATE TABLE IF NOT EXISTS {META_TABLE} (
    key    TEXT PRIMARY KEY,
    value  TEXT
);
"""

_DDL_POSTGRES = f"""
CREATE TABLE IF NOT EXISTS {SALES_TABLE} (
    order_id      TEXT,
    order_date    TIMESTAMP,
    channel       TEXT,
    product_id    TEXT,
    product_name  TEXT,
    category      TEXT,
    qty           NUMERIC,
    unit_price    NUMERIC,
    discount      NUMERIC,
    revenue       NUMERIC,
    customer_id   TEXT,
    status        TEXT,
    row_key       TEXT PRIMARY KEY
);
CREATE INDEX IF NOT EXISTS idx_sales_date ON {SALES_TABLE}(order_date);
CREATE INDEX IF NOT EXISTS idx_sales_product ON {SALES_TABLE}(product_id);
CREATE TABLE IF NOT EXISTS {RUNS_TABLE} (
    run_id      SERIAL PRIMARY KEY,
    started_at  TIMESTAMP,
    finished_at TIMESTAMP,
    rows_in     INTEGER,
    rows_new    INTEGER,
    sources     TEXT,
    status      TEXT,
    message     TEXT
);
CREATE TABLE IF NOT EXISTS {LOG_TABLE} (
    run_id  INTEGER,
    source  TEXT,
    rule    TEXT,
    rows    INTEGER,
    detail  TEXT
);
CREATE TABLE IF NOT EXISTS {STOCK_TABLE} (
    product_id    TEXT PRIMARY KEY,
    product_name  TEXT,
    qty_on_hand   NUMERIC,
    updated_at    TIMESTAMP
);
CREATE TABLE IF NOT EXISTS {META_TABLE} (
    key    TEXT PRIMARY KEY,
    value  TEXT
);
"""


def normalize_url(url: str) -> str:
    """เติมชื่อไดรเวอร์ให้ลิงก์ PostgreSQL ที่ไม่ได้ระบุมา

    ลิงก์ที่ Neon/Supabase/Railway ให้มาเป็น `postgresql://...` ล้วน ซึ่ง SQLAlchemy
    จะไปเรียก psycopg 3 ที่ไม่ได้ติดตั้งไว้ แล้วแอปพังทั้งหน้า จึงแปลงให้เป็น psycopg2 ที่มีอยู่
    """
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg2://" + url[len(prefix):]
    return url


@lru_cache(maxsize=8)
def _engine_for(url: str) -> Engine:
    """สร้าง engine ครั้งเดียวต่อหนึ่งลิงก์ฐานข้อมูล แล้วใช้ซ้ำ

    ของเดิมสร้างใหม่ทุกครั้งที่เรียก = เปิดการเชื่อมต่อใหม่ทุกคำสั่ง ซึ่งกับฐานข้อมูล
    ที่อยู่ไกล (Neon สิงคโปร์) เสียเวลาจับมือ TLS ใหม่ทุกครั้ง แอปเลยหน่วงทุกคลิก
    """
    if url.startswith("sqlite"):
        Path(SETTINGS.sqlite_path).parent.mkdir(parents=True, exist_ok=True)
        return create_engine(url, future=True)
    return create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2,
                         pool_recycle=280, future=True)


def get_engine(url: str | None = None) -> Engine:
    return _engine_for(normalize_url(url or SETTINGS.engine_url))


#: engine ที่สร้างตารางเรียบร้อยแล้ว — จะได้ไม่ยิง CREATE TABLE IF NOT EXISTS ซ้ำทุกคำสั่ง
_READY: set[int] = set()


def init_db(engine: Engine | None = None, force: bool = False) -> None:
    """สร้างตารางที่ยังไม่มี — ทำครั้งเดียวต่อ engine

    เดิมฟังก์ชันอ่านข้อมูลทุกตัวเรียกอันนี้ก่อน = ยิง DDL 7 คำสั่งก่อนทุกคำถาม
    กับฐานข้อมูลที่อยู่ไกลคือ 7 รอบไป-กลับที่เสียเปล่าทุกครั้ง
    """
    engine = engine or get_engine()
    if not force and id(engine) in _READY:
        return
    ddl = _DDL_POSTGRES if engine.url.drivername.startswith("postgres") else _DDL_SQLITE
    with engine.begin() as con:
        for stmt in filter(None, (s.strip() for s in ddl.split(";"))):
            con.execute(text(stmt))
    _READY.add(id(engine))


def row_key(df: pd.DataFrame) -> pd.Series:
    """กุญแจประจำบรรทัด ใช้กันข้อมูลซ้ำเวลาอัปเดตรอบถัดไป (idempotent)"""
    return (
        df["channel"].astype(str) + "|" + df["order_id"].astype(str) + "|"
        + df["product_id"].astype(str) + "|"
        + pd.to_datetime(df["order_date"]).dt.strftime("%Y%m%d%H%M") + "|"
        + df["qty"].astype(str) + "|" + df["unit_price"].astype(str)
    )


def upsert_sales(df: pd.DataFrame, engine: Engine | None = None) -> int:
    """เขียนเฉพาะบรรทัดที่ยังไม่เคยมี — รันซ้ำกี่ครั้งยอดก็ไม่บวม"""
    engine = engine or get_engine()
    if df.empty:
        return 0
    frame = df.copy()
    frame["row_key"] = row_key(frame)
    frame = frame.drop_duplicates(subset="row_key")

    with engine.begin() as con:
        existing = pd.read_sql(text(f"SELECT row_key FROM {SALES_TABLE}"), con)
    new = frame[~frame["row_key"].isin(set(existing["row_key"]))]
    if new.empty:
        return 0
    new[CANONICAL_COLUMNS + ["row_key"]].to_sql(
        SALES_TABLE, engine, if_exists="append", index=False, chunksize=5000
    )
    return len(new)


def start_run(sources: list[str], rows_in: int, engine: Engine | None = None) -> int:
    engine = engine or get_engine()
    with engine.begin() as con:
        con.execute(
            text(f"INSERT INTO {RUNS_TABLE} (started_at, rows_in, sources, status) "
                 "VALUES (:s, :r, :src, 'running')"),
            {"s": dt.datetime.now(), "r": rows_in, "src": ",".join(sources)},
        )
        return int(con.execute(text(f"SELECT MAX(run_id) FROM {RUNS_TABLE}")).scalar() or 0)


def finish_run(run_id: int, rows_new: int, status: str = "success", message: str = "",
               engine: Engine | None = None, rows_in: int | None = None) -> None:
    engine = engine or get_engine()
    sets = "finished_at=:f, rows_new=:n, status=:st, message=:m"
    params = {"f": dt.datetime.now(), "n": rows_new, "st": status,
              "m": message[:500], "id": run_id}
    if rows_in is not None:
        sets += ", rows_in=:ri"
        params["ri"] = int(rows_in)
    with engine.begin() as con:
        con.execute(text(f"UPDATE {RUNS_TABLE} SET {sets} WHERE run_id=:id"), params)


def save_clean_log(run_id: int, log: pd.DataFrame, engine: Engine | None = None) -> None:
    engine = engine or get_engine()
    if log is None or log.empty:
        return
    frame = log.copy()
    frame.insert(0, "run_id", run_id)
    frame.to_sql(LOG_TABLE, engine, if_exists="append", index=False)


def load_sales(engine: Engine | None = None) -> pd.DataFrame:
    engine = engine or get_engine()
    init_db(engine)
    with engine.begin() as con:
        df = pd.read_sql(text(f"SELECT {', '.join(CANONICAL_COLUMNS)} FROM {SALES_TABLE}"), con)
    if not df.empty:
        df["order_date"] = pd.to_datetime(df["order_date"])
        for col in ("qty", "unit_price", "discount", "revenue"):
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def last_run(engine: Engine | None = None) -> dict | None:
    engine = engine or get_engine()
    init_db(engine)
    with engine.begin() as con:
        row = con.execute(
            text(f"SELECT run_id, started_at, finished_at, rows_in, rows_new, sources, status, message "
                 f"FROM {RUNS_TABLE} ORDER BY run_id DESC LIMIT 1")
        ).mappings().first()
    if not row:
        return None
    out = dict(row)
    for key in ("started_at", "finished_at"):
        if isinstance(out.get(key), str):
            out[key] = pd.to_datetime(out[key])
    return out


def run_history(limit: int = 20, engine: Engine | None = None) -> pd.DataFrame:
    engine = engine or get_engine()
    init_db(engine)
    with engine.begin() as con:
        return pd.read_sql(
            text(f"SELECT run_id, started_at, finished_at, rows_in, rows_new, sources, status "
                 f"FROM {RUNS_TABLE} ORDER BY run_id DESC LIMIT {int(limit)}"), con)


def clean_log(run_id: int | None = None, engine: Engine | None = None) -> pd.DataFrame:
    """บันทึกการทำความสะอาดของรอบที่ระบุ (ไม่ระบุ = รอบล่าสุดที่มีบันทึก)"""
    engine = engine or get_engine()
    init_db(engine)
    with engine.begin() as con:
        if run_id is None:
            run_id = con.execute(text(f"SELECT MAX(run_id) FROM {LOG_TABLE}")).scalar()
        if run_id is None:
            return pd.DataFrame(columns=["source", "rule", "rows", "detail"])
        return pd.read_sql(
            text(f"SELECT source, rule, rows, detail FROM {LOG_TABLE} WHERE run_id = :rid"),
            con, params={"rid": int(run_id)})


# ---------------------------------------------------------------- ของคงเหลือ

def upsert_stock(df: pd.DataFrame, engine: Engine | None = None) -> int:
    """บันทึกของคงเหลือ — สินค้าตัวเดิมทับของเก่า ตัวใหม่เพิ่มเข้าไป

    เขียนทีละรายการด้วย SQL ธรรมดา จึงใช้ได้ทั้ง SQLite และ PostgreSQL และ
    **ไม่แตะตารางยอดขาย** ฐานข้อมูลที่มีข้อมูลอยู่แล้วจึงอัปเกรดได้โดยไม่ต้องล้าง
    """
    engine = engine or get_engine()
    init_db(engine)
    if df is None or df.empty:
        return 0
    frame = df.drop_duplicates(subset="product_id", keep="last")
    rows = frame.to_dict("records")
    with engine.begin() as con:
        for row in rows:
            at = row.get("updated_at") or dt.datetime.now()
            if isinstance(at, pd.Timestamp):      # SQLite ผูกค่า Timestamp ของ pandas ไม่ได้
                at = at.to_pydatetime()
            params = {"pid": str(row["product_id"]),
                      "name": str(row.get("product_name") or ""),
                      "qty": float(row["qty_on_hand"]),
                      "at": at}
            updated = con.execute(
                text(f"UPDATE {STOCK_TABLE} SET product_name=:name, qty_on_hand=:qty, "
                     "updated_at=:at WHERE product_id=:pid"), params).rowcount
            if not updated:
                con.execute(
                    text(f"INSERT INTO {STOCK_TABLE} "
                         "(product_id, product_name, qty_on_hand, updated_at) "
                         "VALUES (:pid, :name, :qty, :at)"), params)
    return len(rows)


def load_stock(engine: Engine | None = None) -> pd.DataFrame:
    """ของคงเหลือทั้งหมด — คืนตารางว่างถ้าร้านยังไม่เคยส่งไฟล์สต๊อกมา"""
    engine = engine or get_engine()
    init_db(engine)
    with engine.begin() as con:
        df = pd.read_sql(
            text(f"SELECT product_id, product_name, qty_on_hand, updated_at FROM {STOCK_TABLE}"),
            con)
    if not df.empty:
        df["qty_on_hand"] = pd.to_numeric(df["qty_on_hand"], errors="coerce")
        df["updated_at"] = pd.to_datetime(df["updated_at"], errors="coerce")
    return df


# ---------------------------------------------------------------- ค่าจำของแอป

def set_meta(key: str, value: str, engine: Engine | None = None) -> None:
    """จำค่าสั้น ๆ ไว้ในฐานข้อมูล เช่น "ฐานนี้เป็นข้อมูลตัวอย่าง"

    ต้องอยู่ในฐานข้อมูล ไม่ใช่ไฟล์ เพราะบน Streamlit Cloud ดิสก์หายทุกครั้งที่แอปรีสตาร์ต
    """
    engine = engine or get_engine()
    init_db(engine)
    with engine.begin() as con:
        updated = con.execute(text(f"UPDATE {META_TABLE} SET value=:v WHERE key=:k"),
                              {"k": key, "v": str(value)}).rowcount
        if not updated:
            con.execute(text(f"INSERT INTO {META_TABLE} (key, value) VALUES (:k, :v)"),
                        {"k": key, "v": str(value)})


def get_meta(key: str, default: str | None = None, engine: Engine | None = None) -> str | None:
    engine = engine or get_engine()
    init_db(engine)
    with engine.begin() as con:
        row = con.execute(text(f"SELECT value FROM {META_TABLE} WHERE key=:k"),
                          {"k": key}).first()
    return row[0] if row else default


def clear_sales(engine: Engine | None = None) -> int:
    """ลบยอดขายทั้งหมด — ใช้เฉพาะตอนสร้างข้อมูลตัวอย่างใหม่เท่านั้น

    ผู้เรียกต้องตรวจก่อนว่าฐานข้อมูลนี้เป็นข้อมูลตัวอย่างจริง (ดู `demo.reseed`)
    """
    engine = engine or get_engine()
    init_db(engine)
    with engine.begin() as con:
        rows = con.execute(text(f"SELECT COUNT(*) FROM {SALES_TABLE}")).scalar() or 0
        con.execute(text(f"DELETE FROM {SALES_TABLE}"))
        con.execute(text(f"DELETE FROM {STOCK_TABLE}"))
    return int(rows)
