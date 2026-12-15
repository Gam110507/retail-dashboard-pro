"""หน้าพยากรณ์ยอดขาย — เดือนหน้าควรเตรียมแค่ไหน และตัวเลขนี้แม่นแค่ไหน

หมายเหตุ: หน้านี้ปรับเฉพาะการจัดวางและถ้อยคำ ตัวเลขและโมเดลเหมือนเดิมทุกค่า
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, forecast as fc_mod, forecast_store, metrics, ui


@st.cache_data(show_spinner="กำลังคำนวณพยากรณ์...", ttl=3600)
def _bundle(_daily: pd.Series, version: str, horizon: int, folds: int):
    """ผลพยากรณ์ + ความแม่น — เก็บไว้ในฐานข้อมูลตามรุ่นของข้อมูล

    ข้อมูลไม่เปลี่ยน = ไม่คำนวณใหม่ ต่อให้แอปรีสตาร์ตจน cache ในหน่วยความจำหายไปแล้ว
    """
    return forecast_store.forecast_bundle(_daily, version, horizon, folds)


def render(full: pd.DataFrame, horizon_default: int = 30) -> None:
    ui.page_title("พยากรณ์ยอดขาย")

    daily = metrics.daily_revenue(full)
    if len(daily) < 400:
        st.warning("ต้องมีข้อมูลย้อนหลังอย่างน้อยประมาณ 13 เดือน จึงจะวัดความแม่นได้ "
                   f"ตอนนี้มี {len(daily)} วัน")
        return

    c1, _ = st.columns([1, 3])
    with c1:
        horizon = st.selectbox("พยากรณ์ล่วงหน้า", [14, 30, 60, 90],
                               index=[14, 30, 60, 90].index(horizon_default)
                               if horizon_default in (14, 30, 60, 90) else 1,
                               format_func=lambda v: f"{v} วัน")
    # ตัวเลือกจำนวนงวดทดสอบอยู่ในกล่องรายละเอียดเชิงเทคนิคด้านล่าง
    # ต้องตั้งค่าเริ่มต้นไว้ก่อน ไม่งั้น selectbox จะไปหยิบตัวเลือกแรก (3 งวด)
    # แล้วตัวเลขความแม่นจะเปลี่ยนไปเองหลังเปิดกล่องนั้นครั้งแรก
    st.session_state.setdefault("fc_folds", 6)
    folds = int(st.session_state["fc_folds"])

    bt, fc = _bundle(daily, forecast_store.data_version(full), horizon, folds)

    miss = bt.month_total_error
    ui.headline(f'อีก {horizon} วันข้างหน้าคาดว่าจะขายได้ราว '
                f'<b>{fmt.baht(fc["พยากรณ์"].sum())}</b> · '
                f'ลองทายย้อนหลังแล้ว คลาดเคลื่อนประมาณ <b>{fmt.pct(miss)}</b>')

    ui.kpi_row([
        ui.Kpi(f"คาดว่าจะขายได้ใน {horizon} วัน", fmt.baht(fc["พยากรณ์"].sum()),
               note="ตัวเลขที่น่าจะเป็นมากที่สุด"),
        ui.Kpi("ถ้าขายได้น้อย–ขายได้ดี",
               f'{fmt.baht(fc["ต่ำสุด"].sum())} – {fmt.baht(fc["สูงสุด"].sum())}',
               note="ช่วงกว้างเพราะรวมวันที่เงียบสุดกับวันที่ดีสุดไว้ด้วย",
               text_value=True),
        ui.Kpi("คลาดเคลื่อนเฉลี่ย", fmt.pct(miss),
               note="เอาข้อมูลเก่ามาทายล่วงหน้า แล้วเทียบกับยอดที่ขายได้จริง"),
    ])

    ui.section(f"ยอดจริง 90 วันย้อนหลัง และพยากรณ์ {horizon} วันข้างหน้า")
    st.plotly_chart(charts.forecast_chart(daily, fc), use_container_width=True,
                    config=charts.PLOTLY_CONFIG)
    ui.caption("แถบจางคือช่วงที่ยอดน่าจะอยู่ (มั่นใจ 8 ใน 10) · สั่งของเผื่อตามช่วงนี้")

    week = fc.head(7)
    best_day = week.loc[week["พยากรณ์"].idxmax()]
    ui.note(f'7 วันข้างหน้าคาดว่าขายได้รวม <b>{fmt.baht(week["พยากรณ์"].sum())}</b> · '
            f'วันที่น่าจะดีที่สุดคือ <b>{fmt.thai_date(best_day["วันที่"])}</b> '
            f'({fmt.baht(best_day["พยากรณ์"])})')

    table = _readable_methods(bt.summary)
    # "โมเดล" เป็นศัพท์คนทำระบบ หน้าร้านเรียกว่า "วิธีทาย"
    table["คลาดเคลื่อนรายวัน"] = table["WAPE"].map(lambda v: fmt.pct(v))
    table["คลาดเคลื่อนรายวัน (ถ่วงทุกวันเท่ากัน)"] = table["MAPE"].map(lambda v: fmt.pct(v))
    table["คลาดเคลื่อนยอดรวมงวด"] = table["คลาดเคลื่อนยอดรวมงวด"].map(lambda v: fmt.pct(v))
    table["คลาดเคลื่อนเฉลี่ย (บาท/วัน)"] = table["RMSE"].map(lambda v: fmt.baht(v))
    left, right = st.columns(2, gap="large")
    with left:
        ui.section("อะไรทำให้ยอดขึ้น")
        model = fc_mod.fit(daily, lam=bt.best_lam)
        st.plotly_chart(charts.factor_bars(_readable_factors(model.coefficients())),
                        use_container_width=True, config=charts.PLOTLY_CONFIG)
        # ในโมเดล วันในสัปดาห์ใช้วันจันทร์เป็นฐาน ส่วนโปรและเทศกาลเทียบกับวันที่ไม่มีเหตุนั้น
        ui.caption("วันโปร วันเงินเดือนออก และเทศกาล เทียบกับวันปกติในเดือนเดียวกัน · "
                   "วันในสัปดาห์ เช่น วันเสาร์ เทียบกับวันจันทร์ · "
                   "ตัวเลขจึงไม่เท่ากับหน้าวันเวลาขายดี ที่ดูยอดรวมตรง ๆ · "
                   "ไม่แสดงปัจจัยที่มีผลไม่ถึง 2%")
    with right:
        ui.section(f"คาดว่าสินค้าไหนจะขายได้กี่ชิ้น ใน {horizon} วัน")
        by_product = fc_mod.expected_units_by_product(full, fc, top_n=10)
        if by_product.empty:
            ui.note("ยังคำนวณไม่ได้ ต้องมียอดขายย้อนหลังอย่างน้อย 90 วัน")
        else:
            product_table = pd.DataFrame({
                "สินค้า": by_product["product_name"],
                f"คาดว่าจะขายได้ ({horizon} วัน)":
                    by_product["forecast_units"].map(lambda v: f"{v:,.0f} ชิ้น"),
                "เฉลี่ยต่อวัน": by_product["forecast_per_day"].map(lambda v: f"{v:,.1f} ชิ้น"),
            })
            ui.table(product_table,
                     right_cols=[f"คาดว่าจะขายได้ ({horizon} วัน)", "เฉลี่ยต่อวัน"])
            ui.caption("สินค้าขายดี 10 อันดับแรก · อยากรู้ว่าควรสั่งอะไรก่อน "
                       "ดูตาราง “ควรสั่งอะไรบ้าง” ที่หน้าสินค้าขายดี")

    with st.expander("รายละเอียดเชิงเทคนิค — วิธีวัดความแม่นและเทียบกับวิธีอื่น"):
        st.selectbox("งวดที่ใช้ทดสอบ", [3, 4, 5, 6], key="fc_folds",
                     format_func=lambda v: f"{v} งวด",
                     help="จำนวนช่วงเวลาในอดีตที่เอามาลองทายย้อนหลัง ยิ่งมากยิ่งมั่นใจได้มากขึ้น")
        st.markdown("**เทียบกับวิธีเดาแบบเดิม** แท่งสั้นกว่าคือแม่นกว่า "
                    "ทุกวิธีทดสอบด้วยข้อมูลชุดเดียวกัน")
        st.plotly_chart(charts.error_bars(_readable_methods(bt.summary), "WAPE",
                                          _METHOD_LABELS["โมเดลหลัก (ฤดูกาล+เทศกาล)"]),
                        use_container_width=True, config=charts.PLOTLY_CONFIG, key="cmp_bars")
        st.dataframe(ui.style_numbers(
            table.rename(columns={"โมเดล": "วิธีทาย"})[
                ["วิธีทาย", "คลาดเคลื่อนรายวัน", "คลาดเคลื่อนรายวัน (ถ่วงทุกวันเท่ากัน)",
                 "คลาดเคลื่อนยอดรวมงวด", "คลาดเคลื่อนเฉลี่ย (บาท/วัน)"]],
            right_cols=["คลาดเคลื่อนรายวัน", "คลาดเคลื่อนรายวัน (ถ่วงทุกวันเท่ากัน)",
                        "คลาดเคลื่อนยอดรวมงวด", "คลาดเคลื่อนเฉลี่ย (บาท/วัน)"]),
            use_container_width=True, hide_index=True)
        st.caption(f"คลาดเคลื่อนรายวัน = เฉลี่ยแล้วทายพลาดกี่เปอร์เซ็นต์ของยอดขายในวันนั้น · "
                   f"วิธีที่แอปใช้อยู่ทายถูกราว {fmt.pct(bt.accuracy)}")

        st.markdown("**หลักฐาน: ที่ทายไว้ เทียบกับของจริง**")
        folds_list = sorted(bt.detail["งวด"].unique(), key=lambda s: int(str(s).split()[-1]))
        pick = st.selectbox("เลือกงวดที่ทดสอบ", folds_list, index=len(folds_list) - 1)
        sub = bt.detail[bt.detail["งวด"] == pick]
        st.plotly_chart(charts.backtest_chart(sub), use_container_width=True,
                        config=charts.PLOTLY_CONFIG, key="bt_chart")
        fold_rows = bt.per_fold[(bt.per_fold["งวด"] == pick)
                                & (bt.per_fold["โมเดล"] == "โมเดลหลัก (ฤดูกาล+เทศกาล)")]
        if not fold_rows.empty:
            row = fold_rows.iloc[0]
            span_text = " ถึง ".join(fmt.thai_date(part)
                                      for part in str(row["ช่วงที่ทดสอบ"]).split(" ถึง "))
            st.caption(f'งวดนี้ทดสอบช่วง {span_text} — ยอดจริง '
                       f'{fmt.baht(row["ยอดจริงรวม"])} · ทายไว้ {fmt.baht(row["ยอดทายรวม"])} '
                       f'(ต่างกัน {fmt.pct(row["คลาดเคลื่อนยอดรวมงวด"])})')

        st.markdown("**แอปทายยอดจากอะไรบ้าง**")
        st.markdown(f"""
แอปเรียนรู้จากยอดขายย้อนหลังของร้านนี้ว่ายอดขึ้นกับ **สิ่งที่รู้ล่วงหน้าได้** เป็นหลัก

1. **วันในสัปดาห์** — เสาร์อาทิตย์กับวันธรรมดาไม่เท่ากัน
2. **วันเงินเดือนออก** — ต้นเดือนและวันที่ 25–28
3. **เทศกาล** — สงกรานต์ ปีใหม่
4. **วันโปรเลขเบิ้ล** — 9.9 / 10.10 / 11.11 / 12.12 และโปรกลางเดือน
5. **แนวโน้มระยะยาว** และ **ฤดูกาลรายปี**

เพราะใช้แต่ปัจจัยที่รู้วันล่วงหน้าได้ จึงทายไปข้างหน้าทีเดียว {horizon} วัน โดยไม่ต้องเดาซ้อนเดา
ตัวเลขความแม่นด้านบนวัดจากช่วงเวลาที่ **ปิดคำตอบไว้ไม่ให้ระบบเห็นตอนเรียนรู้** ทุกงวด
จึงเป็นความแม่นแบบใช้งานจริง ไม่ใช่การทายข้อสอบที่เคยเห็นเฉลยแล้ว
        """)


#: ชื่อวิธีทายที่เอาไว้โชว์ — "โมเดล" เป็นคำของคนทำระบบ ไม่ใช่ของคนขายของ
_METHOD_LABELS = {"โมเดลหลัก (ฤดูกาล+เทศกาล)": "วิธีที่แอปใช้ (ดูวัน เดือน เทศกาล)"}


def _readable_methods(frame: pd.DataFrame) -> pd.DataFrame:
    """เปลี่ยนเฉพาะชื่อที่เอาไปแสดง ตัวเลขทุกค่าเหมือนเดิม"""
    out = frame.copy()
    out["โมเดล"] = out["โมเดล"].map(lambda v: _METHOD_LABELS.get(v, v))
    return out


def _readable_factors(coefs: pd.DataFrame) -> pd.DataFrame:
    """เอาเฉพาะปัจจัยที่เจ้าของร้านอ่านรู้เรื่อง — ตัดแนวโน้มและฤดูกาลเชิงเทคนิคออก

    เป็นการจัดการเฉพาะ "สิ่งที่เอามาแสดง" ไม่ได้แก้สูตรหรือโมเดล
    """
    labels = {"แคมเปญเลขเบิ้ล": "วันโปรเลขเบิ้ล"}
    out = coefs[~coefs["ปัจจัย"].astype(str).str.startswith(("แนวโน้ม", "ฤดูกาลปี_"))].copy()
    out["ปัจจัย"] = out["ปัจจัย"].map(lambda v: labels.get(v, v))
    return out.reset_index(drop=True)
