"""หน้ายอดรายเดือน — เดือนนี้ดีกว่าเดือนก่อนไหม และยอดมาจากช่องทางไหน"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, metrics, ui
from ..config import CHANNEL_LABELS


def render(df: pd.DataFrame, full: pd.DataFrame, period_label: str) -> None:
    ui.page_title("ยอดรายเดือน", "ย้อนหลัง 12 เดือน (ช่วงเวลาในเมนูข้างไม่มีผลกับหน้านี้)")

    if full.empty:
        st.warning("ไม่มีข้อมูลในระบบ")
        return

    mtd = metrics.mtd_compare(full)
    monthly = metrics.by_month(full)
    if mtd:
        _headline(mtd)
        ui.kpi_row([
            ui.Kpi("เดือนนี้ถึงวันนี้", fmt.baht(mtd["mtd"]),
                   note=f'{mtd["days_elapsed"]} จาก {mtd["days_in_month"]} วัน'),
            ui.Kpi("เทียบเดือนก่อน", fmt.pct(mtd["mom"], sign=True) if mtd["mom"] is not None else "—",
                   note="ช่วงวันเดียวกัน", tone=mtd["mom"]),
            ui.Kpi("เทียบปีก่อน", fmt.pct(mtd["yoy"], sign=True) if mtd["yoy"] is not None else "—",
                   note="ช่วงวันเดียวกัน", tone=mtd["yoy"]),
            ui.Kpi("เดือนก่อนทั้งเดือน",
                   fmt.baht(monthly["revenue"].iloc[-2]) if len(monthly) > 1 else "—",
                   note=fmt.thai_month(monthly["month"].iloc[-2]) if len(monthly) > 1 else ""),
        ])

    ui.section("ยอดขายรายเดือน")
    st.plotly_chart(charts.month_bars(monthly.tail(13)),
                    use_container_width=True, config=charts.PLOTLY_CONFIG)
    ui.caption("ตัวเลขบนแท่ง = เพิ่มหรือลดจากเดือนก่อน · แท่งสีจาง = เดือนนี้ที่ยังไม่จบ")

    ui.section("ยอดขายแยกตามช่องทาง", "ย้อนหลัง 12 เดือน")
    cutoff = full["order_date"].max() - pd.DateOffset(months=12)
    year = full[full["order_date"] >= cutoff]
    st.plotly_chart(charts.channel_bars(metrics.channel_split(year), CHANNEL_LABELS),
                    use_container_width=True, config=charts.PLOTLY_CONFIG)

    with st.expander("ตารางยอดรายเดือน"):
        table = monthly.copy()
        table["เดือน"] = [fmt.thai_month(p) + (" (ยังไม่จบ)" if part else "")
                          for p, part in zip(table["month"], table["partial"])]
        table["ยอดขาย"] = table["revenue"].map(fmt.baht)
        table["เทียบเดือนก่อน"] = table["mom"].map(
            lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—")
        table["เทียบปีก่อน"] = table["yoy"].map(
            lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—")
        shown = table[["เดือน", "ยอดขาย", "เทียบเดือนก่อน", "เทียบปีก่อน"]][::-1]
        st.dataframe(ui.style_numbers(shown, direction_cols=["เทียบเดือนก่อน", "เทียบปีก่อน"],
                                      right_cols=["ยอดขาย"]),
                     use_container_width=True, hide_index=True)


def _headline(mtd: dict) -> None:
    """ประโยคเดียวใต้ชื่อหน้า — เดือนนี้ดีกว่าเดือนก่อนไหม เทียบวันเท่ากัน"""
    if mtd.get("mom") is None:
        ui.headline(f'เดือนนี้ถึงวันที่ {mtd["days_elapsed"]} ขายได้ <b>{fmt.baht(mtd["mtd"])}</b>')
        return
    word = "ดีกว่า" if mtd["mom"] >= 0 else "น้อยกว่า"
    ui.headline(f'{mtd["days_elapsed"]} วันแรกของเดือนนี้ขายได้ <b>{fmt.baht(mtd["mtd"])}</b> '
                f'{word}ช่วงเดียวกันของเดือนก่อน <b>{fmt.pct(abs(mtd["mom"]))}</b> '
                f'(เดือนก่อนได้ {fmt.baht(mtd["prev_month_same_days"])})')
