"""หน้าพยากรณ์ยอดขาย — เดือนหน้าควรเตรียมแค่ไหน และตัวเลขนี้แม่นแค่ไหน

หมายเหตุ: หน้านี้ปรับเฉพาะการจัดวางและถ้อยคำ ตัวเลขและโมเดลเหมือนเดิมทุกค่า
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, forecast as fc_mod, metrics, ui


@st.cache_data(show_spinner="กำลังทดสอบความแม่นย้อนหลัง...", ttl=3600)
def _run_backtest(daily: pd.Series, horizon: int, folds: int):
    return fc_mod.backtest(daily, horizon=horizon, folds=folds)


def render(full: pd.DataFrame, horizon_default: int = 30) -> None:
    ui.page_title("พยากรณ์ยอดขาย", "ใช้ข้อมูลย้อนหลังทั้งหมด ไม่ขึ้นกับช่วงวันที่ที่เลือก")

    daily = metrics.daily_revenue(full)
    if len(daily) < 400:
        st.warning("ต้องมีข้อมูลย้อนหลังอย่างน้อยประมาณ 13 เดือน จึงจะวัดความแม่นได้ "
                   f"ตอนนี้มี {len(daily)} วัน")
        return

    c1, c2, _ = st.columns([1, 1, 2])
    with c1:
        horizon = st.selectbox("พยากรณ์ล่วงหน้า", [14, 30, 60, 90],
                               index=[14, 30, 60, 90].index(horizon_default)
                               if horizon_default in (14, 30, 60, 90) else 1,
                               format_func=lambda v: f"{v} วัน")
    with c2:
        folds = st.selectbox("งวดที่ใช้ทดสอบ", [3, 4, 5, 6], index=3,
                             format_func=lambda v: f"{v} งวด",
                             help="จำนวนช่วงเวลาในอดีตที่เอามาทดสอบว่าโมเดลทายแม่นแค่ไหน "
                                  "ยิ่งมากยิ่งมั่นใจได้มากขึ้น")

    bt = _run_backtest(daily, horizon, folds)
    fc = fc_mod.forecast(daily, horizon, bt)

    base = bt.summary[bt.summary["โมเดล"] != "โมเดลหลัก (ฤดูกาล+เทศกาล)"]["WAPE"].min()
    improve = (base - bt.summary.iloc[0]["WAPE"]) / base if base else None

    ui.kpi_row([
        ui.Kpi(f"คาดว่าจะขายได้ใน {horizon} วัน", fmt.baht_short(fc["พยากรณ์"].sum()),
               note=f'ช่วง {fmt.baht_short(fc["ต่ำสุด"].sum())} – {fmt.baht_short(fc["สูงสุด"].sum())}',
               accent=True),
        ui.Kpi("ความแม่นรายวัน", fmt.pct(bt.accuracy), note="จากงวดที่โมเดลไม่เคยเห็น"),
        ui.Kpi("ความแม่นของยอดรวมงวด", fmt.pct(1 - bt.month_total_error),
               note=f"คลาดเคลื่อน {fmt.pct(bt.month_total_error)}"),
        ui.Kpi("ดีกว่าวิธีเดาแบบเดิม", fmt.pct(improve) if improve else "—",
               note="เทียบวิธีพื้นฐานที่ดีที่สุด"),
    ])

    ui.section(f"ยอดจริง 90 วันหลัง และพยากรณ์ {horizon} วันข้างหน้า")
    with ui.card():
        st.plotly_chart(charts.forecast_chart(daily, fc), use_container_width=True,
                        config=charts.PLOTLY_CONFIG)
        ui.caption("แถบจาง ๆ คือช่วงที่ยอดจริงมีโอกาสตกอยู่ 80% — สั่งของเผื่อตามช่วงนี้")

    week = fc.head(7)
    best_day = week.loc[week["พยากรณ์"].idxmax()]
    ui.note(f'7 วันข้างหน้าคาดว่าขายได้รวม <b>{fmt.baht(week["พยากรณ์"].sum())}</b> · '
            f'วันที่น่าจะดีที่สุดคือ <b>{fmt.thai_date(best_day["วันที่"])}</b> '
            f'({fmt.baht(best_day["พยากรณ์"])})')

    ui.section("เทียบกับวิธีเดาแบบเดิม", "แท่งสั้นกว่าคือแม่นกว่า ทุกวิธีทดสอบด้วยข้อมูลชุดเดียวกัน")
    with ui.card():
        st.plotly_chart(charts.error_bars(bt.summary, "WAPE", "โมเดลหลัก (ฤดูกาล+เทศกาล)"),
                        use_container_width=True, config=charts.PLOTLY_CONFIG, key="cmp_bars")
        ui.caption("ความคลาดเคลื่อนของยอดรายวัน (WAPE) — ยิ่งน้อยยิ่งดี")

    table = bt.summary.copy()
    table["คลาดเคลื่อนรายวัน"] = table["WAPE"].map(lambda v: fmt.pct(v))
    table["MAPE"] = table["MAPE"].map(lambda v: fmt.pct(v))
    table["คลาดเคลื่อนยอดรวมงวด"] = table["คลาดเคลื่อนยอดรวมงวด"].map(lambda v: fmt.pct(v))
    table["คลาดเคลื่อนเฉลี่ย (บาท/วัน)"] = table["RMSE"].map(lambda v: fmt.baht(v))
    with st.expander("ตารางตัวเลขเต็มทุกวิธี"):
        st.dataframe(table[["โมเดล", "คลาดเคลื่อนรายวัน", "MAPE",
                            "คลาดเคลื่อนยอดรวมงวด", "คลาดเคลื่อนเฉลี่ย (บาท/วัน)"]],
                     use_container_width=True, hide_index=True)

    ui.section("หลักฐาน: ที่ทายไว้ เทียบกับของจริง")
    folds_list = sorted(bt.detail["งวด"].unique(), key=lambda s: int(str(s).split()[-1]))
    pick = st.selectbox("เลือกงวด", folds_list, index=len(folds_list) - 1,
                        label_visibility="collapsed")
    sub = bt.detail[bt.detail["งวด"] == pick]
    with ui.card():
        st.plotly_chart(charts.backtest_chart(sub), use_container_width=True,
                        config=charts.PLOTLY_CONFIG, key="bt_chart")
        ui.caption("เส้นประคือที่โมเดลทายไว้ก่อนเห็นช่วงนี้ เส้นทึบคือยอดจริง")

    fold_rows = bt.per_fold[(bt.per_fold["งวด"] == pick)
                            & (bt.per_fold["โมเดล"] == "โมเดลหลัก (ฤดูกาล+เทศกาล)")]
    if not fold_rows.empty:
        row = fold_rows.iloc[0]
        ui.note(f'งวดนี้ทดสอบช่วง <b>{row["ช่วงที่ทดสอบ"]}</b> — ยอดจริง '
                f'<b>{fmt.baht(row["ยอดจริงรวม"])}</b> · ทายไว้ '
                f'<b>{fmt.baht(row["ยอดทายรวม"])}</b> (ต่างกัน {fmt.pct(row["คลาดเคลื่อนยอดรวมงวด"])})')

    left, right = st.columns(2, gap="large")
    with left:
        ui.section("อะไรทำให้ยอดขึ้น")
        model = fc_mod.fit(daily, lam=bt.best_lam)
        with ui.card():
            st.plotly_chart(charts.factor_bars(model.coefficients()), use_container_width=True,
                            config=charts.PLOTLY_CONFIG)
            ui.caption("อ่านว่า วันที่มีปัจจัยนี้ ยอดต่างจากวันปกติกี่เปอร์เซ็นต์")
    with right:
        ui.section("คาดว่าสินค้าไหนจะขายได้เท่าไร")
        by_product = fc_mod.forecast_by_product(full, fc)
        if not by_product.empty:
          with ui.card():
            st.dataframe(pd.DataFrame({
                "สินค้า": by_product["สินค้า"],
                "ส่วนแบ่งล่าสุด": by_product["ส่วนแบ่งล่าสุด"].map(lambda v: fmt.pct(v)),
                f"ใน {horizon} วัน": by_product["ยอดพยากรณ์ในงวด"].map(fmt.baht),
            }), use_container_width=True, hide_index=True)
            ui.caption("ประมาณจากส่วนแบ่ง 90 วันล่าสุด ควรใช้คู่กับความรู้หน้าร้าน")

    with st.expander("โมเดลทำงานอย่างไร"):
        st.markdown(f"""
โมเดลเรียนรู้ว่ายอดขายของร้านนี้ขึ้นกับ **สิ่งที่รู้ล่วงหน้าได้** เป็นหลัก

1. **วันในสัปดาห์** — เสาร์อาทิตย์กับวันธรรมดาไม่เท่ากัน
2. **วันเงินเดือนออก** — ต้นเดือนและวันที่ 25–28
3. **เทศกาล** — สงกรานต์ ปีใหม่
4. **แคมเปญมาร์เก็ตเพลส** — 9.9 / 10.10 / 11.11 / 12.12 และโปรกลางเดือน
5. **แนวโน้มระยะยาว** และ **ฤดูกาลรายปี**

เพราะใช้แต่ปัจจัยที่รู้วันล่วงหน้าได้ จึงพยากรณ์ไปข้างหน้าทีเดียว {horizon} วันโดยไม่ต้องเดาซ้อนเดา
และตัวเลขความแม่นด้านบนมาจากช่วงเวลาที่โมเดล **ไม่เคยเห็นตอนฝึก** ทุกงวด
ค่าปรับความเรียบของโมเดล (ridge λ) ที่เลือกได้รอบนี้คือ **{bt.best_lam}**
        """)
