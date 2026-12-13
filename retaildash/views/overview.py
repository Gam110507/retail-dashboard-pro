"""หน้าภาพรวม — ตอบ 3 คำถามแรกของเจ้าของร้าน: ขายได้เท่าไร ดีขึ้นไหม มาจากช่องทางไหน"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, metrics, ui
from ..config import CHANNEL_LABELS


def render(df: pd.DataFrame, full: pd.DataFrame, period_label: str) -> None:
    ui.page_title("ภาพรวมยอดขาย", f"ช่วงที่เลือก: {period_label}")

    if df.empty:
        st.warning("ไม่มีข้อมูลในช่วงที่เลือก ลองขยายช่วงวันที่หรือเอาตัวกรองออก")
        return

    # เทียบกับช่วงก่อนหน้าที่ยาวเท่ากันพอดี
    span = (df["order_date"].max() - df["order_date"].min()).days + 1
    prev_end = df["order_date"].min() - pd.Timedelta(days=1)
    prev = full[(full["order_date"] >= prev_end - pd.Timedelta(days=span - 1))
                & (full["order_date"] <= prev_end)]
    k = metrics.headline_kpis(df, prev)
    delta = k.get("delta", {})

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.kpi("ยอดขายรวม", fmt.baht(k["revenue"]), delta.get("revenue"),
               f"เทียบ {span} วันก่อนหน้า")
    with c2:
        ui.kpi("จำนวนบิล", f'{fmt.num(k["orders"])} บิล', delta.get("orders"),
               f"เทียบ {span} วันก่อนหน้า")
    with c3:
        ui.kpi("ยอดต่อบิลเฉลี่ย", fmt.baht(k["basket"], 0), delta.get("basket"),
               f"เทียบ {span} วันก่อนหน้า")
    with c4:
        ui.kpi("จำนวนชิ้นที่ขายได้", f'{fmt.num(k["units"])} ชิ้น', delta.get("units"),
               f"เทียบ {span} วันก่อนหน้า")

    # ---- เดือนนี้เป็นอย่างไร (ตัดวันให้เท่ากันก่อนเทียบ) ----
    mtd = metrics.mtd_compare(full)
    if mtd:
        mom_txt = fmt.pct(mtd["mom"], sign=True) if mtd["mom"] is not None else "—"
        yoy_txt = fmt.pct(mtd["yoy"], sign=True) if mtd["yoy"] is not None else "—"
        direction = "ดีขึ้น" if (mtd["mom"] or 0) >= 0 else "ลดลง"
        ui.spacer(18)
        ui.note(
            f'<b>เดือนนี้ถึงวันที่ {mtd["days_elapsed"]}</b> ขายได้ <b>{fmt.baht(mtd["mtd"])}</b> — '
            f'{direction} <b>{mom_txt}</b> เมื่อเทียบกับ {mtd["days_elapsed"]} วันแรกของเดือนก่อน '
            f'({fmt.baht(mtd["prev_month_same_days"])}) และ <b>{yoy_txt}</b> เมื่อเทียบกับช่วงเดียวกันปีก่อน. '
            f'เทียบเฉพาะวันที่ผ่านมาแล้วเท่านั้น จึงไม่ติดลบเพราะเดือนยังไม่จบ'
        )

    # ---- ยอดรายวัน ----
    ui.section("ยอดขายรายวัน", "เส้นเข้มคือค่าเฉลี่ย 7 วัน ใช้ดูแนวโน้มโดยไม่ต้องสนใจความแกว่งรายวัน")
    daily = metrics.daily_revenue(df)
    st.plotly_chart(charts.revenue_line(daily), use_container_width=True,
                    config=charts.PLOTLY_CONFIG)

    best_day = daily.idxmax()
    ui.note(f'วันที่ขายดีที่สุดในช่วงนี้คือ <b>{fmt.thai_date(best_day)}</b> '
            f'ทำได้ <b>{fmt.baht(daily.max())}</b> หรือราว '
            f'<b>{daily.max()/daily.mean():.1f} เท่า</b>ของวันปกติ')

    # ---- ช่องทางและเดือน ----
    left, right = st.columns([1, 1], gap="large")
    with left:
        ui.section("ยอดขายแยกตามช่องทาง", "รวมข้อมูลจากทุกแหล่งที่เชื่อมไว้")
        st.plotly_chart(charts.channel_bars(metrics.channel_split(df), CHANNEL_LABELS),
                        use_container_width=True, config=charts.PLOTLY_CONFIG)
    with right:
        ui.section("ยอดขายรายเดือน", "แท่งสีจางคือเดือนที่ยังไม่จบ")
        monthly = metrics.by_month(full).tail(13)
        partial = bool(mtd.get("is_partial"))
        st.plotly_chart(charts.month_bars(monthly, partial_last=partial),
                        use_container_width=True, config=charts.PLOTLY_CONFIG)

    with st.expander("ดูตัวเลขรายเดือนเป็นตาราง"):
        table = metrics.by_month(full).copy()
        table["เดือน"] = [fmt.thai_month(p) for p in table["month"]]
        table["ยอดขาย"] = table["revenue"].map(lambda v: fmt.baht(v))
        table["เทียบเดือนก่อน"] = table["mom"].map(lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—")
        table["เทียบปีก่อน"] = table["yoy"].map(lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—")
        st.dataframe(table[["เดือน", "ยอดขาย", "เทียบเดือนก่อน", "เทียบปีก่อน"]][::-1],
                     use_container_width=True, hide_index=True)
