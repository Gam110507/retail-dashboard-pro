"""เทสต์การดึงไฟล์จากโฟลเดอร์ Google Drive — ใช้ client ปลอม ไม่ต่อ Google จริง"""

from __future__ import annotations

from pathlib import Path

import pytest

from retaildash import drive, storage
from retaildash.config import SETTINGS


class FakeDrive:
    """เลียนแบบโฟลเดอร์ Drive — เปลี่ยนรายการไฟล์ได้ระหว่างเทสต์"""

    def __init__(self, entries: list[dict]):
        self.entries = entries
        self.downloads: list[str] = []
        self.fail_on: set[str] = set()

    def list_files(self) -> list[dict]:
        return self.entries

    def download(self, file_id: str, mime_type: str, dest: Path) -> None:
        if file_id in self.fail_on:
            raise RuntimeError("โหลดไฟล์ไม่ได้")
        self.downloads.append(file_id)
        dest.write_text(f"ข้อมูลของ {file_id}", encoding="utf-8")


@pytest.fixture
def engine(tmp_path):
    eng = storage.get_engine(f"sqlite:///{(tmp_path / 'drive.sqlite').as_posix()}")
    storage.init_db(eng)
    return eng


def entry(fid: str, name: str, stamp: str = "2026-12-01T10:00:00Z", mime: str = "text/csv"):
    return {"id": fid, "name": name, "modifiedTime": stamp, "mimeType": mime}


def test_ดึงไฟล์ใหม่แล้วไม่ดึงซ้ำ(tmp_path, engine):
    client = FakeDrive([entry("f1", "shopee.csv"), entry("f2", "lazada.xlsx")])
    first = drive.sync(tmp_path, engine, client)
    assert sorted(first.downloaded) == ["lazada.xlsx", "shopee.csv"]
    assert (tmp_path / "shopee.csv").exists()

    second = drive.sync(tmp_path, engine, client)
    assert second.downloaded == []
    assert sorted(second.skipped) == ["lazada.xlsx", "shopee.csv"]
    assert client.downloads == ["f1", "f2"]       # ไม่ได้โหลดรอบสอง


def test_ไฟล์ที่ถูกแก้บนไดรฟ์ต้องดึงใหม่(tmp_path, engine):
    client = FakeDrive([entry("f1", "shopee.csv")])
    drive.sync(tmp_path, engine, client)
    client.entries = [entry("f1", "shopee.csv", stamp="2026-12-05T08:00:00Z")]
    again = drive.sync(tmp_path, engine, client)
    assert again.downloaded == ["shopee.csv"]


def test_ไฟล์ที่หายไปจากเครื่องต้องดึงกลับมา(tmp_path, engine):
    """ดิสก์ของ Streamlit Cloud ถูกล้าง — ไฟล์เดิมต้องถูกดึงกลับมาใหม่"""
    client = FakeDrive([entry("f1", "shopee.csv")])
    drive.sync(tmp_path, engine, client)
    (tmp_path / "shopee.csv").unlink()
    again = drive.sync(tmp_path, engine, client)
    assert again.downloaded == ["shopee.csv"]


def test_ข้ามไฟล์ที่ระบบอ่านไม่ได้และแปลง_google_sheets_เป็น_csv(tmp_path, engine):
    client = FakeDrive([
        entry("f1", "ใบเสร็จ.pdf", mime="application/pdf"),
        entry("f2", "รูปร้าน.png", mime="image/png"),
        entry("f3", "ยอดขายเดือนนี้", mime=drive.SHEET_MIME),
    ])
    out = drive.sync(tmp_path, engine, client)
    assert out.found == 1
    assert out.downloaded == ["ยอดขายเดือนนี้.csv"]
    assert (tmp_path / "ยอดขายเดือนนี้.csv").exists()


def test_ไฟล์เสียหนึ่งไฟล์ไม่ล้มทั้งรอบ(tmp_path, engine):
    client = FakeDrive([entry("f1", "ดี.csv"), entry("f2", "เสีย.csv")])
    client.fail_on = {"f2"}
    out = drive.sync(tmp_path, engine, client)
    assert out.downloaded == ["ดี.csv"]
    assert "เสีย.csv" in out.error


def test_ไดรฟ์ล่มต้องไม่พังและบอกสาเหตุ(tmp_path, engine):
    class Broken(FakeDrive):
        def list_files(self):
            raise RuntimeError("ต่อ Google ไม่ได้")

    out = drive.sync(tmp_path, engine, Broken([]))
    assert out.configured is True and out.ok is False
    assert "ต่อ Google ไม่ได้" in out.error


def test_ไม่ได้ตั้งค่าไดรฟ์ก็ไม่ทำอะไรเลย(tmp_path, engine, monkeypatch):
    monkeypatch.setattr(SETTINGS, "gdrive_folder_id", "")
    monkeypatch.setattr(SETTINGS, "google_service_account_json", "")
    out = drive.sync(tmp_path, engine)
    assert out.configured is False and out.found == 0 and not out.error
    assert drive.is_configured() is False
