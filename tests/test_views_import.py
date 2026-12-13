"""ด่านกันพลาดง่าย ๆ: ทุกหน้าต้อง import ได้

เทสต์ชุดอื่นเรียกแต่ชั้นคำนวณ จึงเคยปล่อยให้ syntax error ในไฟล์หน้าจอหลุดไปจนแอปเปิดไม่ขึ้น
เทสต์นี้ไม่ได้ตรวจว่าหน้าตาถูก แต่ตรวจว่าแอปยังเปิดได้
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

MODULES = [
    "retaildash.theme",
    "retaildash.ui",
    "retaildash.charts",
    "retaildash.demo",
    "retaildash.views.overview",
    "retaildash.views.products",
    "retaildash.views.timing",
    "retaildash.views.monthly",
    "retaildash.views.forecast_view",
    "retaildash.views.data_sources",
]


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name: str) -> None:
    assert importlib.import_module(name) is not None


def test_every_view_has_a_render_function() -> None:
    for name in (m for m in MODULES if m.startswith("retaildash.views.")):
        module = importlib.import_module(name)
        assert callable(getattr(module, "render", None)), f"{name} ไม่มีฟังก์ชัน render"


def test_app_entry_point_compiles() -> None:
    """ไม่ import app.py ตรง ๆ เพราะมันสั่ง set_page_config ทันที แต่ตรวจว่า syntax ถูก"""
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    compile(source, "app.py", "exec")
