"""เทสต์: โลโก้และชื่อร้านต้องอยู่รอดตอนแอปรีสตาร์ต (เก็บในฐานข้อมูล ไม่ใช่ดิสก์)"""

from __future__ import annotations

import pytest

from retaildash import branding, storage
from retaildash.config import SETTINGS

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


@pytest.fixture
def engine(tmp_path):
    eng = storage.get_engine(f"sqlite:///{(tmp_path / 'brand.sqlite').as_posix()}")
    storage.init_db(eng)
    return eng


@pytest.fixture(autouse=True)
def no_secrets(monkeypatch, tmp_path):
    """ไม่ตั้งค่าใน Secrets และไม่มีไฟล์โลโก้เก่าบนดิสก์"""
    monkeypatch.setattr(SETTINGS, "shop_logo_url", "")
    monkeypatch.setattr(SETTINGS, "shop_name_from_secrets", False)
    monkeypatch.setattr(SETTINGS, "shop_name", "ร้านบ้านสวนค้าปลีก")
    monkeypatch.setattr(branding, "ASSETS_DIR", tmp_path / "assets")
    (tmp_path / "assets").mkdir()


def test_โลโก้ที่อัปโหลดอยู่ในฐานข้อมูลและอ่านกลับมาได้(engine):
    branding.save_logo(PNG, "logo.png", engine)
    src = branding.logo_src(engine)
    assert src.startswith("data:image/png;base64,")
    assert branding.has_own_logo(engine) is True

    # จำลองแอปรีสตาร์ต: ดิสก์ว่างเปล่า แต่ฐานข้อมูลเดิมยังอยู่
    assert branding.logo_src(engine) == src


def test_เอาโลโก้ออกแล้วหายจริง(engine):
    branding.save_logo(PNG, "logo.png", engine)
    branding.clear_logo(engine)
    assert branding.logo_src(engine) == ""
    assert branding.has_own_logo(engine) is False


def test_ไฟล์ใหญ่เกินหรือนามสกุลไม่รองรับต้องบอกเป็นภาษาคน():
    with pytest.raises(ValueError):
        branding.to_data_uri(PNG, "logo.gif")
    with pytest.raises(ValueError):
        branding.to_data_uri(b"0" * (branding.MAX_LOGO_BYTES + 1), "logo.png")


def test_ลิงก์ใน_secrets_ชนะโลโก้ที่อัปโหลด(engine, monkeypatch):
    branding.save_logo(PNG, "logo.png", engine)
    monkeypatch.setattr(SETTINGS, "shop_logo_url", "https://example.com/logo.png")
    assert branding.logo_src(engine) == "https://example.com/logo.png"


def test_ชื่อร้านที่ตั้งเองอยู่ถาวรแต่แพ้ค่าใน_secrets(engine, monkeypatch):
    assert branding.shop_name(engine) == "ร้านบ้านสวนค้าปลีก"   # ค่าเริ่มต้น
    branding.save_name("ร้านลุงหมี", engine)
    assert branding.shop_name(engine) == "ร้านลุงหมี"

    monkeypatch.setattr(SETTINGS, "shop_name_from_secrets", True)
    monkeypatch.setattr(SETTINGS, "shop_name", "ชื่อจาก Secrets")
    assert branding.shop_name(engine) == "ชื่อจาก Secrets"


def test_ต่อฐานข้อมูลไม่ได้ก็ยังเปิดแดชบอร์ดได้(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("ต่อฐานไม่ได้")

    monkeypatch.setattr(branding.storage, "get_meta", boom)
    assert branding.logo_src() == ""
    assert branding.shop_name() == "ร้านบ้านสวนค้าปลีก"
