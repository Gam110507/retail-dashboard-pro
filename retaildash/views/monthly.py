"""หน้ายอดรายเดือน — เดือนนี้ดีกว่าเดือนก่อนไหม และยอดมาจากช่องทางไหน"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, metrics, ui
from ..config import CHANNEL_LABELS


def render(df: pd.DataFrame, full: pd.DataFrame, period_label: str) -> None:
    ui.page_title("ยอดรายเดือน",
                  "12 เดือนเต็มที่ผ่านมา และเดือนนี้ที่ยังไม่จบ "
                  "(ช่วงเวลาในเมนูข้างไม่มีผลกับหน้านี้)")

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
    shown_months = monthly.tail(13)
    # วาดสองแบบแล้วให้ CSS เลือกโชว์ตามที่ว่าง เพราะฝั่งเซิร์ฟเวอร์ไม่รู้ความกว้างจอ
    with st.container(key="month_chart"):
        st.plotly_chart(charts.month_bars(shown_months), key="month_chart_wide",
                        use_container_width=True, config=charts.PLOTLY_CONFIG)
        st.plotly_chart(charts.month_bars(shown_months, narrow=True), key="month_chart_narrow",
                        use_container_width=True, config=charts.PLOTLY_CONFIG)
    ui.caption("ตัวเลขบนแท่ง = เพิ่มหรือลดจากเดือนก่อน · "
               "แท่งสีจาง = เดือนที่ยังไม่ครบเดือน จึงเทียบตรง ๆ กับเดือนอื่นไม่ได้")

    # ใช้เดือนชุดเดียวกับกราฟด้านบนเป๊ะ ๆ ยอดรวมของช่องทางจะได้เท่ากับผลรวมของแท่งข้างบน
    ui.section("ยอดขายแยกตามช่องทาง", "เดือนชุดเดียวกับกราฟด้านบน ยอดรวมจึงตรงกัน")
    keep = set(shown_months["month"])
    year = full[full["order_date"].dt.to_period("M").isin(keep)]
    st.plotly_chart(charts.channel_bars(metrics.channel_split(year), CHANNEL_LABELS),
                    use_container_width=True, config=charts.PLOTLY_CONFIG)

    ui.section("ตารางยอดรายเดือน")
    table = monthly.copy()
    def month_label(period, partial: bool, incomplete: bool) -> str:
        if partial:
            return fmt.thai_month(period) + " (ยังไม่จบ)"
        if incomplete:
            return fmt.thai_month(period) + " (ข้อมูลไม่ครบเดือน)"
        return fmt.thai_month(period)

    table["เดือน"] = [month_label(p, bool(part), bool(inc)) for p, part, inc
                      in zip(table["month"], table["partial"],
                             table.get("incomplete", table["partial"]))]
    table["ยอดขาย"] = table["revenue"].map(fmt.baht)
    table["เทียบเดือนก่อน"] = table["mom"].map(
        lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—")
    table["เทียบปีก่อน"] = table["yoy"].map(
        lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—")
    shown = table[["เดือน", "ยอดขาย", "เทียบเดือนก่อน", "เทียบปีก่อน"]][::-1]

    # เจ้าของร้านเปิดดูตารางนี้บ่อย จึงกางทุกเดือนไว้เลย ไม่ต้องกดอะไรก่อน
    part = shown
    # เลื่อนดูในกล่อง เห็นครบทุกเดือนทุกช่อง โดยที่หน้าไม่ยาวจนดันของข้างล่างหายไป
    ui.table(part, right_cols=["ยอดขาย"],
             direction_cols=["เทียบเดือนก่อน", "เทียบปีก่อน"],
             max_height=460)
    st.download_button("ดาวน์โหลดตาราง (เปิดใน Excel ได้)",
                       shown.to_csv(index=False).encode("utf-8-sig"),
                       file_name="ยอดรายเดือน.csv", mime="text/csv", key="dl_monthly")
    if mtd and mtd.get("is_partial"):
        days = mtd["days_elapsed"]
        ui.caption(f"เดือนที่ยังไม่จบเทียบเฉพาะช่วงวันเดียวกัน (วันที่ 1–{days} ของทั้งสองเดือน) "
                   "เดือนที่จบแล้วเทียบทั้งเดือน · เดือนที่ข้อมูลไม่ครบเดือนไม่เอามาเทียบ "
                   "เพราะจะขึ้นว่าโตพรวดทั้งที่ยอดเท่าเดิม")
    else:
        ui.caption("เทียบยอดทั้งเดือนกับเดือนก่อนและเดือนเดียวกันของปีก่อน")


def _headline(mtd: dict) -> None:
    """ประโยคเดียวใต้ชื่อหน้า — เดือนนี้ดีกว่าเดือนก่อนไหม เทียบวันเท่ากัน"""
    if mtd.get("mom") is None:
        ui.headline(f'เดือนนี้ถึงวันที่ {mtd["days_elapsed"]} ขายได้ <b>{fmt.baht(mtd["mtd"])}</b>')
        return
    word = "ดีกว่า" if mtd["mom"] >= 0 else "น้อยกว่า"
    ui.headline(f'{mtd["days_elapsed"]} วันแรกของเดือนนี้ขายได้ <b>{fmt.baht(mtd["mtd"])}</b> '
                f'{word}ช่วงเดียวกันของเดือนก่อน <b>{fmt.pct(abs(mtd["mom"]))}</b> '
                f'(เดือนก่อนได้ {fmt.baht(mtd["prev_month_same_days"])})')
