"""เทสต์กันอาการช้ากลับมา — จำนวนรอบที่คุยกับฐานข้อมูลต่อการอ่านหนึ่งครั้ง"""

from __future__ import annotations

import pandas as pd
import pytest
from sqlalchemy import event
from sqlalchemy.engine import Engine

from retaildash import metrics, storage


@pytest.fixture
def url(tmp_path) -> str:
    return f"sqlite:///{(tmp_path / 'perf.sqlite').as_posix()}"


def test_engine_ตัวเดิมถูกใช้ซ้ำไม่สร้างใหม่ทุกครั้ง(url):
    assert storage.get_engine(url) is storage.get_engine(url)


def test_อ่านข้อมูลหนึ่งครั้งยิงคำสั่งเดียวไม่ใช่สร้างตารางใหม่ทุกครั้ง(url):
    engine = storage.get_engine(url)
    storage.init_db(engine)

    seen: list[str] = []

    def count(conn, cursor, statement, params, context, many):
        seen.append(statement)

    event.listen(Engine, "before_cursor_execute", count)
    try:
        storage.load_sales(engine)
        storage.get_meta("อะไรสักอย่าง", "", engine)
    finally:
        event.remove(Engine, "before_cursor_execute", count)

    assert len(seen) == 2, f"ควรยิงคำสั่งละครั้ง แต่ยิง {len(seen)} คำสั่ง"
    assert not any("CREATE TABLE" in s.upper() for s in seen)


def test_ลายนิ้วมือตารางเปลี่ยนเมื่อข้อมูลเปลี่ยน():
    base = pd.DataFrame({"order_date": pd.to_datetime(["2026-03-01", "2026-03-02"]),
                         "revenue": [100.0, 200.0]})
    same = base.copy()
    more = pd.concat([base, pd.DataFrame({"order_date": [pd.Timestamp("2026-03-03")],
                                          "revenue": [50.0]})], ignore_index=True)
    assert metrics.frame_token(base) == metrics.frame_token(same)
    assert metrics.frame_token(base) != metrics.frame_token(more)
    assert metrics.frame_token(pd.DataFrame()) == "ว่าง"
