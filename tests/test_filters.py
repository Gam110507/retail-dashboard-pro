"""ทดสอบบั๊กตัวเลขรอบที่ 3 — ตัวกรองต้องมีผลกับการเทียบย้อนหลังด้วย

บั๊กเดิม: เอา "ทั้งร้านเมื่อก่อน" ไปเทียบกับ "บางช่องทางตอนนี้" เปอร์เซ็นต์จึงพลิกทิศ
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from retaildash import metrics, storage  # noqa: E402


def make_sales() -> pd.DataFrame:
    """ร้านสมมติ: POS ยอดเพิ่มขึ้นทุกวัน · Lazada ขายดีมากเฉพาะครึ่งแรก แล้วเกือบหยุดขาย

    ดูรวมทั้งร้านจะเห็นยอดตก แต่ดูเฉพาะ POS จะเห็นยอดขึ้น
    """
    rows = []
    for i in range(60):
        day = pd.Timestamp("2026-01-01") + pd.Timedelta(days=i)
        rows.append({"order_date": day + pd.Timedelta(hours=10), "channel": "pos",
                     "category": "ของแห้ง", "product_id": "P1", "product_name": "ข้าวสาร",
                     "order_id": f"A{i}", "qty": 1, "revenue": 100.0 + i})
        if i < 30 or i >= 58:   # กลับมาขายอีกนิดช่วงท้าย เพื่อให้เดือนสุดท้ายมีทั้งสองช่องทาง
            rows.append({"order_date": day + pd.Timedelta(hours=11), "channel": "lazada",
                         "category": "ของใช้", "product_id": "P2", "product_name": "สบู่",
                         "order_id": f"B{i}", "qty": 1, "revenue": 900.0})
    return pd.DataFrame(rows)


def test_filter_entities_keeps_every_day() -> None:
    df = make_sales()
    only_pos = metrics.filter_entities(df, ["pos"], None)
    assert set(only_pos["channel"]) == {"pos"}
    assert only_pos["order_date"].min().normalize() == df["order_date"].min().normalize()
    assert only_pos["order_date"].max().normalize() == df["order_date"].max().normalize()


def test_previous_period_uses_the_same_channel_filter() -> None:
    """ตัดช่องทางออกแล้ว เปอร์เซ็นต์เทียบช่วงก่อนต้องคิดจากช่องทางที่เหลือเท่านั้น"""
    df = make_sales()
    entity = metrics.filter_entities(df, ["pos"], None)

    cur = metrics.filter_period(entity, "2026-01-31", "2026-03-01")
    prev = metrics.filter_period(entity, "2026-01-01", "2026-01-30")
    k = metrics.headline_kpis(cur, prev)

    # POS ยอดเพิ่มขึ้นทุกวัน ช่วงหลังจึงต้องมากกว่าช่วงแรกเสมอ
    assert k["delta"]["revenue"] > 0

    # ถ้าเผลอใช้ข้อมูลทั้งร้านเป็นช่วงก่อนหน้า (บั๊กเดิม) ทิศจะกลับกัน — ยืนยันว่าต่างกันจริง
    wrong_prev = metrics.filter_period(df, "2026-01-01", "2026-01-30")
    wrong = metrics.headline_kpis(cur, wrong_prev)
    assert wrong["delta"]["revenue"] < 0


def test_mtd_compare_follows_the_filter() -> None:
    df = make_sales()
    whole_shop = metrics.mtd_compare(df)
    only_pos = metrics.mtd_compare(metrics.filter_entities(df, ["pos"], None))
    assert whole_shop["mtd"] != only_pos["mtd"]
    # เดือนล่าสุดในข้อมูลคือ มี.ค. (ข้อมูลจบวันที่ 1 มี.ค.)
    assert only_pos["mtd"] == df[(df["channel"] == "pos")
                                 & (df["order_date"] >= "2026-03-01")]["revenue"].sum()


def test_partial_month_is_compared_day_for_day() -> None:
    """เดือนสุดท้ายที่ยังไม่จบ ต้องเทียบจำนวนวันเท่ากัน ไม่ใช่ครึ่งเดือนเทียบเดือนเต็ม"""
    df = make_sales()   # ข้อมูลจบวันที่ 1 มี.ค. จึงเป็นเดือนที่ยังไม่จบ
    monthly = metrics.by_month(df)
    mtd = metrics.mtd_compare(df)

    last = monthly.iloc[-1]
    assert bool(last["partial"]) is True
    assert last["mom"] == mtd["mom"]

    # ยอดรวมของเดือนที่ยังไม่จบยังเป็นยอดจริง ไม่ถูกแก้
    march = df[df["order_date"] >= "2026-03-01"]["revenue"].sum()
    assert float(last["revenue"]) == float(march)

    # เดือนที่จบแล้วยังเทียบแบบเดิมทั้งเดือน
    assert bool(monthly.iloc[0]["partial"]) is False


def test_full_month_history_has_no_partial_flag() -> None:
    df = make_sales()
    df = df[df["order_date"] < "2026-03-01"]        # ตัดให้จบพอดีสิ้นเดือน ก.พ.
    monthly = metrics.by_month(df)
    assert not monthly["partial"].any()


def test_postgres_url_without_driver_is_mapped_to_psycopg2() -> None:
    """ลิงก์ที่ Neon ให้มาเป็น postgresql:// ล้วน ต้องไม่ทำให้แอปพัง"""
    assert storage.normalize_url("postgresql://u:p@host/db") == \
        "postgresql+psycopg2://u:p@host/db"
    assert storage.normalize_url("postgres://u:p@host/db") == \
        "postgresql+psycopg2://u:p@host/db"
    # ลิงก์ที่ระบุไดรเวอร์มาแล้ว และ SQLite ต้องไม่ถูกแตะ
    assert storage.normalize_url("postgresql+psycopg2://u:p@host/db") == \
        "postgresql+psycopg2://u:p@host/db"
    assert storage.normalize_url("sqlite:///data/processed/retail.sqlite") == \
        "sqlite:///data/processed/retail.sqlite"
