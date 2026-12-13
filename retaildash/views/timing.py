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
        ui.headline(f'<b>วัน{fmt.thai_dow(summary["best_dow"])}</b> ขายดีที่สุด '
                    f'เฉลี่ย {fmt.baht(summary["best_avg"])} ต่อวัน '
                    f'มากกว่าวัน{fmt.thai_dow(summary["worst_dow"])}ซึ่งเงียบที่สุดอยู่ '
                    f'<b>{fmt.pct(summary["gap"])}</b>')
        ui.kpi_row([
            ui.Kpi("วันที่ขายดีที่สุด", f'วัน{fmt.thai_dow(summary["best_dow"])}',
                   note=f'เฉลี่ย {fmt.baht(summary["best_avg"])} ต่อวัน'),
            ui.Kpi("วันที่ขายน้อยที่สุด", f'วัน{fmt.thai_dow(summary["worst_dow"])}',
                   note=f'เฉลี่ย {fmt.baht(summary["worst_avg"])} ต่อวัน'),
            ui.Kpi("ห่างกัน", fmt.pct(summary["gap"]), note="วันดีที่สุดเทียบวันแย่ที่สุด"),
        ])

    ui.section("วันไหนคนซื้อเยอะ")
    st.plotly_chart(charts.weekday_bars(metrics.by_weekday(df)), use_container_width=True,
                    config=charts.PLOTLY_CONFIG)
    ui.caption("ใช้ยอดเฉลี่ยต่อวัน ไม่ใช่ผลรวม")

    channels = sorted(df["channel"].unique())
    if len(channels) > 1:
        ui.section("แยกตามช่องทาง", "ทุกกราฟใช้สเกลเดียวกัน จึงเทียบความสูงข้ามช่องทางได้ตรง ๆ")
        per_channel = {ch: metrics.by_weekday(df[df["channel"] == ch]) for ch in channels}
        y_max = max(float(w["revenue_avg"].max()) for w in per_channel.values())
        st.plotly_chart(charts.weekday_by_channel(per_channel, CHANNEL_LABELS),
                        use_container_width=True, config=charts.PLOTLY_CONFIG, key="wd_all")
        ui.caption("หน้าร้านกับออนไลน์คนละจังหวะ จึงวางแผนคนละแบบ")

    ui.section("ช่วงเวลาที่ขายดี")
    pivot = metrics.hour_weekday_heat(df)
    if pivot.empty:
        st.info("ข้อมูลชุดนี้ไม่มีเวลาในบิล จึงแสดงตารางช่วงเวลาไม่ได้")
    else:
        flat = pivot.stack().sort_values(ascending=False)
        top3 = [(fmt.thai_dow(d), int(h), v) for (d, h), v in flat.head(3).items()]
        st.markdown("".join(
            f'<div class="rd-rank"><span class="rd-rank-no">{i}</span>'
            f'<span class="rd-rank-label">วัน{d} {h:02d}:00–{h + 1:02d}:00 น.</span>'
            f'<span class="rd-rank-value">{fmt.baht(v)}</span></div>'
            for i, (d, h, v) in enumerate(top3, 1)), unsafe_allow_html=True)
        ui.caption("ช่วงเวลาที่ทำยอดรวมได้สูงสุด ควรมีคนอยู่ครบและของพร้อม")

        ui.spacer(8)
    with st.expander("ดูทั้งสัปดาห์เป็นตารางสี"):
            st.plotly_chart(charts.heatmap(pivot), use_container_width=True,
                            config=charts.PLOTLY_CONFIG)
            ui.caption("ช่องสีเข้มคือชั่วโมงที่ยอดขายรวมสูง")

    with st.expander("ตารางยอดเฉลี่ยรายวันในสัปดาห์"):
        wd = metrics.by_weekday(df)
        st.dataframe(pd.DataFrame({
            "วัน": [fmt.thai_dow(d) for d in wd["dow"]],
            "ยอดเฉลี่ยต่อวัน": wd["revenue_avg"].map(fmt.baht),
            "บิลเฉลี่ยต่อวัน": wd["orders_avg"].map(lambda v: fmt.num(v, 1)),
        }), use_container_width=True, hide_index=True)
