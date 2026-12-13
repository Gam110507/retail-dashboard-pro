"""หน้าวันเวลาขายดี — ควรจัดคนและจัดโปรวันไหน เวลาไหน"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, metrics, ui
from ..config import CHANNEL_LABELS


def render(df: pd.DataFrame, period_label: str) -> None:
    ui.page_title("วันเวลาขายดี", period_label)
    if df.empty:
        st.warning("ไม่มีข้อมูลในช่วงที่เลือก")
        return

    summary = metrics.best_day_summary(df)
    if summary:
        ui.kpi_row([
            ui.Kpi("วันที่ขายดีที่สุด", f'วัน{fmt.thai_dow(summary["best_dow"])}',
                   note=f'เฉลี่ย {fmt.baht(summary["best_avg"])} ต่อวัน', accent=True),
            ui.Kpi("วันที่ขายน้อยที่สุด", f'วัน{fmt.thai_dow(summary["worst_dow"])}',
                   note=f'เฉลี่ย {fmt.baht(summary["worst_avg"])} ต่อวัน'),
            ui.Kpi("ห่างกัน", fmt.pct(summary["gap"]), note="วันดีที่สุดเทียบวันแย่ที่สุด"),
        ])

    ui.section("วันไหนคนซื้อเยอะ")
    with ui.card():
        st.plotly_chart(charts.weekday_bars(metrics.by_weekday(df)), use_container_width=True,
                        config=charts.PLOTLY_CONFIG)
        ui.caption("ใช้ยอดเฉลี่ยต่อวัน ไม่ใช่ผลรวม จึงไม่เอนเอียงเพราะบางวันมีจำนวนครั้งมากกว่า")

    channels = sorted(df["channel"].unique())
    if len(channels) > 1:
        ui.section("แยกตามช่องทาง", "ทุกกราฟใช้สเกลเดียวกัน จึงเทียบความสูงข้ามช่องทางได้ตรง ๆ")
        per_channel = {ch: metrics.by_weekday(df[df["channel"] == ch]) for ch in channels}
        y_max = max(float(w["revenue_avg"].max()) for w in per_channel.values())
        cols = st.columns(len(channels), gap="medium")
        for col, ch in zip(cols, channels):
            with col:
                with ui.card():
                    st.markdown(f"**{CHANNEL_LABELS.get(ch, ch)}**")
                    st.plotly_chart(
                        charts.weekday_bars(per_channel[ch], show_values=False,
                                            y_max=y_max, short_labels=True),
                        use_container_width=True, config=charts.PLOTLY_CONFIG, key=f"wd_{ch}")
        ui.caption("หน้าร้านกับออนไลน์คนละจังหวะ จึงวางแผนคนละแบบ")

    ui.section("ช่วงเวลาที่ขายดี")
    pivot = metrics.hour_weekday_heat(df)
    if pivot.empty:
        st.info("ข้อมูลชุดนี้ไม่มีเวลาในบิล จึงแสดงตารางช่วงเวลาไม่ได้")
    else:
        with ui.card():
            st.plotly_chart(charts.heatmap(pivot), use_container_width=True,
                            config=charts.PLOTLY_CONFIG)
            ui.caption("ช่องสีเข้มคือชั่วโมงที่ยอดขายรวมสูง")
        flat = pivot.stack()
        (dow, hour), value = flat.idxmax(), flat.max()
        ui.note(f'ช่วงที่ขายดีที่สุดคือ <b>วัน{fmt.thai_dow(dow)} {int(hour):02d}:00 น.</b> '
                f'ยอดรวม {fmt.baht(value)} — ควรมีคนอยู่ครบและของพร้อม')

    with st.expander("ตารางยอดเฉลี่ยรายวันในสัปดาห์"):
        wd = metrics.by_weekday(df)
        st.dataframe(pd.DataFrame({
            "วัน": [fmt.thai_dow(d) for d in wd["dow"]],
            "ยอดเฉลี่ยต่อวัน": wd["revenue_avg"].map(fmt.baht),
            "บิลเฉลี่ยต่อวัน": wd["orders_avg"].map(lambda v: fmt.num(v, 1)),
        }), use_container_width=True, hide_index=True)
