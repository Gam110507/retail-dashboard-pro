"""หน้าพยากรณ์ยอดขาย — ตัวเลขล่วงหน้า พร้อมหลักฐานว่าโมเดลแม่นแค่ไหนกับข้อมูลจริง"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, forecast as fc_mod, metrics, ui


@st.cache_data(show_spinner="กำลังทดสอบความแม่นย้อนหลัง...", ttl=3600)
def _run_backtest(daily: pd.Series, horizon: int, folds: int):
    return fc_mod.backtest(daily, horizon=horizon, folds=folds)


def render(full: pd.DataFrame, horizon_default: int = 30) -> None:
    ui.page_title("พยากรณ์ยอดขาย", "ใช้ข้อมูลย้อนหลังทั้งหมดที่มี ไม่ขึ้นกับตัวกรองช่วงวันที่")

    daily = metrics.daily_revenue(full)
    if len(daily) < 400:
        st.warning("ต้องมีข้อมูลย้อนหลังอย่างน้อยประมาณ 13 เดือน จึงจะทดสอบความแม่นย้อนหลังได้ "
                   f"ตอนนี้มี {len(daily)} วัน")
        return

    c1, c2, _ = st.columns([1, 1, 2])
    with c1:
        horizon = st.selectbox("พยากรณ์ล่วงหน้า", [14, 30, 60, 90],
                               index=[14, 30, 60, 90].index(horizon_default)
                               if horizon_default in (14, 30, 60, 90) else 1,
                               format_func=lambda v: f"{v} วัน")
    with c2:
        folds = st.selectbox("จำนวนงวดที่ใช้ทดสอบย้อนหลัง", [3, 4, 5, 6], index=3,
                             format_func=lambda v: f"{v} งวด")

    bt = _run_backtest(daily, horizon, folds)
    fc = fc_mod.forecast(daily, horizon, bt)

    # ---- ตัวเลขความแม่น ----
    ui.section("ความแม่นของโมเดล วัดจากข้อมูลจริงที่โมเดลไม่เคยเห็น",
               f"แบ่งข้อมูลเป็น {bt.folds} งวด งวดละ {bt.horizon} วัน "
               "ฝึกด้วยข้อมูลก่อนหน้าแล้วให้ทายงวดถัดไป จากนั้นเทียบกับยอดจริง")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        ui.kpi("ความแม่นรายวัน", fmt.pct(bt.accuracy),
               foot="วัดแบบ WAPE จากทุกงวดทดสอบ")
    with k2:
        ui.kpi("ความแม่นของยอดรวมทั้งงวด", fmt.pct(1 - bt.month_total_error),
               foot=f"คลาดเคลื่อน {fmt.pct(bt.month_total_error)} จากของจริง")
    with k3:
        base = bt.summary[bt.summary["โมเดล"] != "โมเดลหลัก (ฤดูกาล+เทศกาล)"]["WAPE"].min()
        improve = (base - bt.summary.iloc[0]["WAPE"]) / base if base else None
        ui.kpi("ดีกว่าวิธีเดาแบบเดิม", fmt.pct(improve) if improve else "—",
               foot="เทียบกับวิธีที่ดีที่สุดในกลุ่มพื้นฐาน")
    with k4:
        ui.kpi(f"ยอดพยากรณ์ {horizon} วันข้างหน้า", fmt.baht_short(fc["พยากรณ์"].sum()),
               foot=f'ช่วง {fmt.baht_short(fc["ต่ำสุด"].sum())} – {fmt.baht_short(fc["สูงสุด"].sum())}')

    # ---- กราฟพยากรณ์ ----
    ui.section(f"ยอดขายย้อนหลัง 90 วัน และพยากรณ์ {horizon} วันข้างหน้า",
               "แถบสีส้มคือช่วงที่ยอดจริงมีโอกาสตกอยู่ 80% คำนวณจากความคลาดเคลื่อนจริงในการทดสอบย้อนหลัง")
    st.plotly_chart(charts.forecast_chart(daily, fc), use_container_width=True,
                    config=charts.PLOTLY_CONFIG)

    week = fc.head(7)
    best_day = week.loc[week["พยากรณ์"].idxmax()]
    ui.note(f'7 วันข้างหน้าคาดว่าจะขายได้รวม <b>{fmt.baht(week["พยากรณ์"].sum())}</b> '
            f'โดยวันที่น่าจะขายดีที่สุดคือ <b>{fmt.thai_date(best_day["วันที่"])}</b> '
            f'({fmt.baht(best_day["พยากรณ์"])}) — เตรียมของและคนให้พอในวันนั้น')

    # ---- เทียบกับวิธีพื้นฐาน ----
    ui.section("เทียบกับวิธีพยากรณ์แบบพื้นฐาน",
               "ตัวเลขยิ่งน้อยยิ่งดี ทุกวิธีถูกทดสอบด้วยข้อมูลชุดเดียวกันทุกงวด")
    table = bt.summary.copy()
    table["ค่าคลาดเคลื่อนรายวัน (WAPE)"] = table["WAPE"].map(lambda v: fmt.pct(v))
    table["MAPE"] = table["MAPE"].map(lambda v: fmt.pct(v))
    table["คลาดเคลื่อนยอดรวมงวด"] = table["คลาดเคลื่อนยอดรวมงวด"].map(lambda v: fmt.pct(v))
    table["RMSE (บาท/วัน)"] = table["RMSE"].map(lambda v: fmt.baht(v))
    st.dataframe(table[["โมเดล", "ค่าคลาดเคลื่อนรายวัน (WAPE)", "MAPE",
                        "คลาดเคลื่อนยอดรวมงวด", "RMSE (บาท/วัน)"]],
                 use_container_width=True, hide_index=True)

    # ---- หลักฐานรายงวด ----
    ui.section("ดูงวดทดสอบจริงทีละงวด", "เส้นน้ำเงินคือยอดจริง เส้นส้มคือยอดที่โมเดลทายไว้ล่วงหน้า")
    folds_list = sorted(bt.detail["งวด"].unique(),
                        key=lambda s: int(str(s).split()[-1]))
    pick = st.selectbox("เลือกงวด", folds_list, index=len(folds_list) - 1)
    sub = bt.detail[bt.detail["งวด"] == pick]
    st.plotly_chart(charts.backtest_chart(sub), use_container_width=True,
                    config=charts.PLOTLY_CONFIG, key="bt_chart")

    fold_rows = bt.per_fold[(bt.per_fold["งวด"] == pick)
                            & (bt.per_fold["โมเดล"] == "โมเดลหลัก (ฤดูกาล+เทศกาล)")]
    if not fold_rows.empty:
        row = fold_rows.iloc[0]
        ui.note(f'งวดนี้ทดสอบช่วง <b>{row["ช่วงที่ทดสอบ"]}</b> — '
                f'ยอดจริงรวม <b>{fmt.baht(row["ยอดจริงรวม"])}</b> '
                f'โมเดลทายไว้ <b>{fmt.baht(row["ยอดทายรวม"])}</b> '
                f'(ต่างกัน {fmt.pct(row["คลาดเคลื่อนยอดรวมงวด"])})')

    # ---- ปัจจัยที่โมเดลจับได้ ----
    left, right = st.columns([1, 1], gap="large")
    with left:
        ui.section("ปัจจัยที่ดันยอดขายของร้านนี้",
                   "อ่านว่า 'วันที่มีปัจจัยนี้ ยอดขายต่างจากวันปกติกี่เปอร์เซ็นต์'")
        model = fc_mod.fit(daily, lam=bt.best_lam)
        st.plotly_chart(charts.factor_bars(model.coefficients()), use_container_width=True,
                        config=charts.PLOTLY_CONFIG)
    with right:
        ui.section("ยอดพยากรณ์รายสินค้า",
                   f"กระจายยอดรวม {horizon} วันข้างหน้าตามส่วนแบ่งยอดขาย 90 วันล่าสุด")
        by_product = fc_mod.forecast_by_product(full, fc)
        if not by_product.empty:
            show = pd.DataFrame({
                "สินค้า": by_product["สินค้า"],
                "ส่วนแบ่งล่าสุด": by_product["ส่วนแบ่งล่าสุด"].map(lambda v: fmt.pct(v)),
                f"คาดว่าจะขายได้ใน {horizon} วัน": by_product["ยอดพยากรณ์ในงวด"].map(fmt.baht),
            })
            st.dataframe(show, use_container_width=True, hide_index=True)
            st.caption("ตัวเลขรายสินค้าเป็นการประมาณจากส่วนแบ่งล่าสุด ไม่ได้ฝึกโมเดลแยกรายตัว "
                       "จึงควรใช้คู่กับความรู้หน้าร้านเรื่องของที่กำลังจะเข้า/หมด")

    with st.expander("วิธีที่โมเดลทำงาน (อธิบายแบบไม่ใช้ศัพท์เทคนิค)"):
        st.markdown(f"""
โมเดลเรียนรู้ว่ายอดขายของร้านนี้ขึ้นกับ **สิ่งที่รู้ล่วงหน้าได้** เป็นหลัก คือ

1. **วันในสัปดาห์** — เสาร์อาทิตย์กับวันธรรมดาไม่เท่ากัน
2. **วันเงินเดือนออก** — ต้นเดือนและวันที่ 25–28
3. **เทศกาล** — สงกรานต์ ปีใหม่
4. **แคมเปญของมาร์เก็ตเพลส** — 9.9 / 10.10 / 11.11 / 12.12 และโปรกลางเดือน
5. **แนวโน้มระยะยาว** — ร้านโตขึ้นหรือหดลงปีต่อปี
6. **ฤดูกาลรายปี** — ช่วงไหนของปีที่ขายดีเป็นประจำ

เพราะใช้แต่ปัจจัยที่รู้วันล่วงหน้าได้ โมเดลจึงพยากรณ์ไปข้างหน้าได้ทีเดียว {horizon} วัน
โดยไม่ต้องเดาซ้อนเดา และตัวเลขความแม่นด้านบนมาจากการทดสอบกับช่วงเวลาที่โมเดล
**ไม่เคยเห็นตอนฝึก** ทุกงวด (rolling origin backtest) — ไม่ใช่การวัดกับข้อมูลที่ใช้ฝึกเอง

ค่าปรับความเรียบของโมเดล (ridge λ) ที่เลือกได้จากการทดสอบรอบนี้คือ **{bt.best_lam}**
        """)
