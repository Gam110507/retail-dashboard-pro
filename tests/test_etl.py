"""ทดสอบขั้นตอนอัปเดตข้อมูลตั้งแต่ไฟล์จนถึงฐานข้อมูล"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from retaildash import etl, storage  # noqa: E402


def write_pos(folder: Path, name: str, rows: list[str]) -> Path:
    header = "receipt_no,datetime,sku,item_name,group,qty,price,discount,member_id,state"
    path = folder / name
    path.write_text(header + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return path


def test_etl_is_idempotent(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    write_pos(raw, "pos_export.csv", [
        f"RC{i:03d},{i%28+1:02d}/03/2026 10:00,SKU-1,กาแฟ,เครื่องดื่ม,1,100,0,C001,completed"
        for i in range(1, 40)
    ])
    engine = storage.get_engine(f"sqlite:///{(tmp_path / 'test.sqlite').as_posix()}")
    storage.init_db(engine)

    first = etl.run(raw, engine=engine)
    assert first.rows_new == 39

    second = etl.run(raw, engine=engine)          # รันซ้ำด้วยไฟล์เดิม
    assert second.rows_new == 0                   # ต้องไม่เพิ่มแถวซ้ำ
    assert len(storage.load_sales(engine)) == 39


def test_etl_picks_up_new_rows_only(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    write_pos(raw, "pos_export.csv",
              ["RC001,01/03/2026 10:00,SKU-1,กาแฟ,เครื่องดื่ม,1,100,0,C001,completed"])
    engine = storage.get_engine(f"sqlite:///{(tmp_path / 'test2.sqlite').as_posix()}")
    etl.run(raw, engine=engine)

    write_pos(raw, "pos_export.csv", [
        "RC001,01/03/2026 10:00,SKU-1,กาแฟ,เครื่องดื่ม,1,100,0,C001,completed",
        "RC002,02/03/2026 11:00,SKU-1,กาแฟ,เครื่องดื่ม,2,100,0,C002,completed",
    ])
    report = etl.run(raw, engine=engine)
    assert report.rows_new == 1
    assert len(storage.load_sales(engine)) == 2


def test_empty_folder_is_reported_not_crashed(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    engine = storage.get_engine(f"sqlite:///{(tmp_path / 'test3.sqlite').as_posix()}")
    report = etl.run(raw, engine=engine)
    assert report.status == "empty"
    assert "ไม่พบไฟล์" in report.message


def test_quality_checks_flag_future_dates() -> None:
    df = pd.DataFrame({
        "order_date": [pd.Timestamp.today() + pd.Timedelta(days=30)],
        "product_id": ["SKU-1"],
        "revenue": [100.0],
    })
    checks = {c["ด่านตรวจ"]: c["ผ่าน"] for c in etl.quality_checks(df)}
    assert checks["ไม่มีวันที่ในอนาคต"] is False
