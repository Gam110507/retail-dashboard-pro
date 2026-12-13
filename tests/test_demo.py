"""ทดสอบการสร้างข้อมูลตัวอย่างเองตอนเปิดครั้งแรก (ใช้ตอน deploy บน Streamlit Cloud)"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from retaildash import demo, etl, storage  # noqa: E402
from scripts.generate_demo_data import generate  # noqa: E402


def test_is_demo_reads_marker_file(tmp_path: Path, monkeypatch) -> None:
    marker = tmp_path / ".demo-data"
    monkeypatch.setattr(demo, "MARKER", marker)
    # ตัดอีกสองทางออกก่อน (ค่าตั้ง DEMO_DATA และค่าที่จำไว้ในฐานข้อมูล) เพื่อทดสอบเฉพาะไฟล์หมายเหตุ
    monkeypatch.setattr(demo.SETTINGS, "demo_data", False)
    monkeypatch.setattr(demo.storage, "get_meta", lambda *a, **k: None)
    assert demo.is_demo() is False
    marker.write_text("x", encoding="utf-8")
    assert demo.is_demo() is True


def test_real_files_block_demo_bootstrap(tmp_path: Path, monkeypatch) -> None:
    """มีไฟล์ของร้านวางอยู่ ต้องไม่ไปยุ่งกับมัน แม้ฐานข้อมูลจะยังว่าง"""
    monkeypatch.setattr(etl, "discover_files", lambda *a, **k: [tmp_path / "pos_export.csv"])
    assert demo.needs_bootstrap() is False


def test_bootstrap_needed_when_no_files_and_no_rows(monkeypatch) -> None:
    monkeypatch.setattr(etl, "discover_files", lambda *a, **k: [])
    monkeypatch.setattr(storage, "load_sales", lambda *a, **k: pd.DataFrame())
    assert demo.needs_bootstrap() is True


def test_bootstrap_needed_when_db_missing(monkeypatch) -> None:
    def boom(*a, **k):
        raise RuntimeError("no such table: sales")

    monkeypatch.setattr(etl, "discover_files", lambda *a, **k: [])
    monkeypatch.setattr(storage, "load_sales", boom)
    assert demo.needs_bootstrap() is True


@pytest.mark.parametrize("seed", [7])
def test_demo_data_is_reproducible_for_same_seed(tmp_path: Path, monkeypatch, seed: int) -> None:
    """ลิงก์ตัวอย่างผลงานต้องโชว์ตัวเลขชุดเดิมเสมอ ไม่ใช่สุ่มใหม่ทุกครั้งที่แอป restart"""
    import scripts.generate_demo_data as gen

    end = dt.date(2026, 12, 13)
    totals = []
    for round_no in (1, 2):
        folder = tmp_path / f"raw{round_no}"
        folder.mkdir()
        monkeypatch.setattr(gen, "RAW_DIR", folder)
        generate(years=0.25, seed=seed, end=end, quiet=True)

        files = sorted(p.name for p in folder.glob("*.csv"))
        assert files == ["lazada_orders.csv", "pos_export.csv", "shopee_orders.csv",
                             "stock_onhand.csv"]

        engine = storage.get_engine(f"sqlite:///{(tmp_path / f'db{round_no}.sqlite').as_posix()}")
        storage.init_db(engine)
        report = etl.run(folder=folder, engine=engine)
        assert report.rows_new > 0
        totals.append(round(float(storage.load_sales(engine)["revenue"].sum()), 2))

    assert totals[0] == totals[1]
