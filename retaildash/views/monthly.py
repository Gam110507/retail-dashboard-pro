"""หน้ายอดรายเดือน — เดือนนี้ดีกว่าเดือนก่อนไหม และยอดมาจากช่องทางไหน"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, metrics, ui
from ..config import CHANNEL_LABELS


def render(df: pd.DataFrame, full: pd.DataFrame, period_label: str) -> None:
    ui.page_title("ยอดรายเดือน", "ดูทั้งปีย้อนหลัง ไม่ขึ้นกับช่วงวันที่ที่เลือก")

    if full.empty:
        st.warning("ไม่มีข้อมูลในระบบ")
        return

    mtd = metrics.mtd_compare(full)
    monthly = metrics.by_month(full)
    if mtd:
        ui.kpi_row([
            ui.Kpi("เดือนนี้ถึงวันนี้", fmt.baht(mtd["mtd"]),
                   note=f'{mtd["days_elapsed"]} จาก {mtd["days_in_month"]} วัน', accent=True),
            ui.Kpi("เทียบเดือนก่อน", fmt.pct(mtd["mom"], sign=True) if mtd["mom"] is not None else "—",
                   note="ช่วงวันเดียวกัน", tone=mtd["mom"]),
            ui.Kpi("เทียบปีก่อน", fmt.pct(mtd["yoy"], sign=True) if mtd["yoy"] is not None else "—",
                   note="ช่วงวันเดียวกัน", tone=mtd["yoy"]),
            ui.Kpi("เดือนก่อนทั้งเดือน",
                   fmt.baht(monthly["revenue"].iloc[-2]) if len(monthly) > 1 else "—",
                   note=fmt.thai_month(monthly["month"].iloc[-2]) if len(monthly) > 1 else ""),
        ])

    ui.section("ยอดขายรายเดือน")
    with ui.card():
        st.plotly_chart(charts.month_bars(monthly.tail(13),
                                          partial_last=bool(mtd.get("is_partial"))),
                        use_container_width=True, config=charts.PLOTLY_CONFIG)
        ui.caption("แท่งสีจางคือเดือนที่ยังไม่จบ จึงยังเทียบทั้งเดือนไม่ได้")

    if mtd:
        ui.note(f'เทียบเฉพาะ {mtd["days_elapsed"]} วันแรกของแต่ละเดือน: เดือนนี้ '
                f'<b>{fmt.baht(mtd["mtd"])}</b> · เดือนก่อน '
                f'<b>{fmt.baht(mtd["prev_month_same_days"])}</b>')

    ui.section("ยอดขายแยกตามช่องทาง", period_label)
    with ui.card():
        st.plotly_chart(charts.channel_bars(metrics.channel_split(df), CHANNEL_LABELS),
                        use_container_width=True, config=charts.PLOTLY_CONFIG)
        ui.caption("เรียงจากช่องทางที่ทำยอดได้มากที่สุด ตัวเลขท้ายแท่งคือยอดขายและส่วนแบ่ง")

    with st.expander("ตารางยอดรายเดือน"):
        table = monthly.copy()
        table["เดือน"] = [fmt.thai_month(p) for p in table["month"]]
        table["ยอดขาย"] = table["revenue"].map(fmt.baht)
        table["เทียบเดือนก่อน"] = table["mom"].map(
            lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—")
        table["เทียบปีก่อน"] = table["yoy"].map(
            lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—")
        st.dataframe(table[["เดือน", "ยอดขาย", "เทียบเดือนก่อน", "เทียบปีก่อน"]][::-1],
                     use_container_width=True, hide_index=True)
