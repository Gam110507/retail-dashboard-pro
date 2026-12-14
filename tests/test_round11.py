"""รอบ 11 — เดือนที่ข้อมูลไม่ครบเดือนต้องไม่ถูกเอาไปเป็นฐานเทียบ และแกนเงินต้องเขียนเต็มจำนวน"""

from __future__ import annotations

import pandas as pd

from retaildash import charts, metrics


def _sales(start: str, days: int, per_day: float = 1000.0) -> pd.DataFrame:
    dates = pd.date_range(start, periods=days, freq="D")
    return pd.DataFrame({
        "order_date": dates,
        "order_id": [f"o{i}" for i in range(days)],
        "revenue": [per_day] * days,
        "channel": ["pos"] * days,
        "category": ["ของใช้"] * days,
        "product_id": ["p1"] * days,
        "product_name": ["สบู่"] * days,
        "qty": [1] * days,
    })


def test_first_partial_month_is_not_a_comparison_base() -> None:
    # เริ่มเก็บข้อมูลวันที่ 20 ม.ค. — เดือนแรกมีแค่ 12 วัน
    df = _sales("2026-01-20", 12 + 28 + 31)
    g = metrics.by_month(df)
    assert bool(g.loc[0, "incomplete"]) is True
    assert pd.isna(g.loc[1, "mom"]), "เดือนที่สองห้ามเทียบกับเดือนแรกที่ข้อมูลไม่ครบ"
    assert pd.notna(g.loc[2, "mom"]), "เดือนที่สามเทียบกับเดือนที่สองได้ตามปกติ"


def test_full_first_month_still_compares() -> None:
    df = _sales("2026-01-01", 31 + 28)
    g = metrics.by_month(df)
    assert bool(g.loc[0, "incomplete"]) is False
    assert pd.notna(g.loc[1, "mom"])


def test_money_axis_writes_full_numbers() -> None:
    fig = charts.revenue_line(metrics.daily_revenue(_sales("2026-01-01", 40)))
    assert fig.layout.yaxis.tickformat == ",.0f"   # ไม่ใช่ ฿10k
    assert fig.layout.yaxis.tickprefix == "฿"


def test_horizontal_bars_share_one_label_column() -> None:
    mix = pd.DataFrame({"category": ["ของใช้ในบ้านชิ้นใหญ่มากจนชื่อยาวเกินคอลัมน์ป้าย", "ขนม"],
                        "revenue": [900.0, 100.0], "share": [0.9, 0.1]})
    fig = charts.category_bars(mix)
    assert fig.layout.margin.l == charts.LABEL_COL_PX
    assert fig.data[0].y[0].endswith("…"), "ชื่อยาวต้องถูกตัดไม่ให้กินที่ของแท่ง"


def test_heatmap_drops_hours_with_no_sales() -> None:
    pivot = pd.DataFrame({8: [0.0, 0.0], 17: [500.0, 700.0]}, index=[0, 1])
    fig = charts.heatmap(pivot)
    assert list(fig.data[0].x) == ["17:00"]


def test_table_marks_columns_hidden_on_phone() -> None:
    import streamlit as st

    captured: list[str] = []
    original = st.markdown
    st.markdown = lambda body, **kw: captured.append(body)   # type: ignore[assignment]
    try:
        from retaildash import ui
        ui.table(pd.DataFrame({"สินค้า": ["สบู่"], "คงเหลือ": ["3 ชิ้น"], "เผื่อกันขาด": ["1 ชิ้น"]}),
                 right_cols=["คงเหลือ", "เผื่อกันขาด"], hide_on_phone=["เผื่อกันขาด"])
    finally:
        st.markdown = original    # type: ignore[assignment]

    html_out = captured[0]
    assert html_out.count("hide-sm") == 2        # หัวตารางและเซลล์ของคอลัมน์นั้น
    assert 'class="num">3 ชิ้น' in html_out      # ตัวเลขชิดขวาจริง


def test_kpi_delta_badge_is_colored_up_and_down() -> None:
    """ขึ้นเขียว ลงแดง ทุกการ์ด — เจ้าของร้านดูปุ๊บรู้ปั๊บว่าดีขึ้นหรือแย่ลง"""
    from retaildash import ui
    from retaildash.theme import DIRECTION

    up = ui._kpi_html(ui.Kpi("ยอดขาย", "฿100", 0.12, "เทียบเมื่อวาน"))
    down = ui._kpi_html(ui.Kpi("ยอดขาย", "฿100", -0.12, "เทียบเมื่อวาน"))

    assert 'class="is-up"' in up and DIRECTION["up"] in up and "↑" in up
    assert 'class="is-down"' in down and DIRECTION["down"] in down and "↓" in down


def test_table_narrow_rank_column() -> None:
    """คอลัมน์อันดับบีบให้แคบ ชื่อสินค้ากับยอดขายจะได้เข้าจอมือถือ"""
    import streamlit as st

    captured: list[str] = []
    original = st.markdown
    st.markdown = lambda body, **kw: captured.append(body)   # type: ignore[assignment]
    try:
        from retaildash import ui
        ui.table(pd.DataFrame({"อันดับ": [1], "สินค้า": ["สบู่"], "ยอดขาย": ["฿100"]}),
                 right_cols=["อันดับ", "ยอดขาย"], narrow_cols=["อันดับ"])
    finally:
        st.markdown = original    # type: ignore[assignment]

    html_out = captured[0]
    assert html_out.count("tight") == 2          # หัวตารางและเซลล์ของคอลัมน์อันดับ
    assert "tight" not in html_out.split("สินค้า")[1].split("</th>")[0]
