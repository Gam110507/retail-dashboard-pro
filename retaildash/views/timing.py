"""หน้าวันและเวลาที่ขายดี — ใช้จัดคนเฝ้าร้าน จัดโปร และตั้งเวลายิงแอด"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, metrics, ui
from ..config import CHANNEL_LABELS


def render(df: pd.DataFrame, period_label: str) -> None:
    ui.page_title("วันและเวลาที่ขายดี", f"ช่วงที่เลือก: {period_label}")
    if df.empty:
        st.warning("ไม่มีข้อมูลในช่วงที่เลือก")
        return

    summary = metrics.best_day_summary(df)
    if summary:
        c1, c2, c3 = st.columns(3)
        with c1:
            ui.kpi("วันที่ขายดีที่สุด", f'วัน{fmt.thai_dow(summary["best_dow"])}',
                   foot=f'เฉลี่ย {fmt.baht(summary["best_avg"])} ต่อวัน')
        with c2:
            ui.kpi("วันที่ขายน้อยที่สุด", f'วัน{fmt.thai_dow(summary["worst_dow"])}',
                   foot=f'เฉลี่ย {fmt.baht(summary["worst_avg"])} ต่อวัน')
        with c3:
            ui.kpi("ห่างกัน", fmt.pct(summary["gap"]),
                   foot="วันดีที่สุดเทียบวันแย่ที่สุด")

    ui.section("ยอดขายเฉลี่ยต่อวัน แยกตามวันในสัปดาห์",
               "ใช้ค่าเฉลี่ยต่อวัน ไม่ใช่ผลรวม จึงไม่เอนเอียงเพราะบางวันมีจำนวนครั้งมากกว่า")
    st.plotly_chart(charts.weekday_bars(metrics.by_weekday(df)), use_container_width=True,
                    config=charts.PLOTLY_CONFIG)

    # แยกตามช่องทาง — พฤติกรรมหน้าร้านกับออนไลน์ไม่เหมือนกัน
    channels = sorted(df["channel"].unique())
    if len(channels) > 1:
        ui.section("วันที่ขายดีของแต่ละช่องทาง", "หน้าร้านกับออนไลน์คนละจังหวะ จึงต้องวางแผนคนละแบบ")
        cols = st.columns(len(channels), gap="large")
        for col, ch in zip(cols, channels):
            with col:
                st.markdown(f"**{CHANNEL_LABELS.get(ch, ch)}**")
                sub = metrics.by_weekday(df[df["channel"] == ch])
                st.plotly_chart(charts.weekday_bars(sub, show_values=False),
                                use_container_width=True,
                                config=charts.PLOTLY_CONFIG, key=f"wd_{ch}")

    ui.section("ช่วงเวลาที่ขายดีในแต่ละวัน", "สีเข้ม = ยอดขายรวมสูง (ชั่วโมงตามเวลาที่บันทึกในบิล)")
    pivot = metrics.hour_weekday_heat(df)
    if pivot.empty:
        st.info("ข้อมูลนี้ไม่มีเวลาในบิล จึงแสดงตารางช่วงเวลาไม่ได้")
    else:
        st.plotly_chart(charts.heatmap(pivot), use_container_width=True,
                        config=charts.PLOTLY_CONFIG)
        flat = pivot.stack()
        (dow, hour), value = flat.idxmax(), flat.max()
        ui.note(f'ช่วงที่ขายดีที่สุดคือ <b>วัน{fmt.thai_dow(dow)} เวลา {int(hour):02d}:00 น.</b> '
                f'ยอดรวมในช่วงนี้ {fmt.baht(value)} — '
                f'เป็นชั่วโมงที่ควรมีคนอยู่หน้าร้านครบและสต๊อกต้องพร้อม')

    with st.expander("ดูตารางยอดเฉลี่ยรายวันในสัปดาห์"):
        wd = metrics.by_weekday(df)
        table = pd.DataFrame({
            "วัน": [fmt.thai_dow(d) for d in wd["dow"]],
            "ยอดเฉลี่ยต่อวัน": wd["revenue_avg"].map(fmt.baht),
            "บิลเฉลี่ยต่อวัน": wd["orders_avg"].map(lambda v: fmt.num(v, 1)),
        })
        st.dataframe(table, use_container_width=True, hide_index=True)
