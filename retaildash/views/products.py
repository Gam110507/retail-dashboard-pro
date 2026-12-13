"""หน้าสินค้าขายดี — ขายดีจริงตัวไหน กี่ตัวแรกทำยอดได้ 80% และตัวไหนกำลังมา/กำลังตก"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, metrics, ui


def render(df: pd.DataFrame, period_label: str) -> None:
    ui.page_title("สินค้าขายดี", f"ช่วงที่เลือก: {period_label}")
    if df.empty:
        st.warning("ไม่มีข้อมูลในช่วงที่เลือก")
        return

    c1, c2, _ = st.columns([1, 1.4, 2.2])
    with c1:
        top_n = st.selectbox("แสดงกี่อันดับ", [5, 10, 15, 20], index=1)
    with c2:
        rank_by = st.radio("เรียงตาม", ["revenue", "qty"], index=0,
                           format_func=lambda v: "ยอดขาย (บาท)" if v == "revenue" else "จำนวนชิ้น",
                           horizontal=True)
    top = metrics.top_products(df, n=top_n, by=rank_by)

    ui.section(f"อันดับสินค้าขายดี {top_n} อันดับแรก",
               "ตัวเลขในแท่งคือยอดขายและส่วนแบ่งของยอดขายทั้งหมดในช่วงนี้")
    st.plotly_chart(charts.top_product_bars(top), use_container_width=True,
                    config=charts.PLOTLY_CONFIG)

    # กฎ 80/20
    all_products = metrics.top_products(df, n=10_000)
    n80 = int((all_products["cum_share"] < 0.8).sum() + 1)
    total_skus = len(all_products)
    ui.note(f'สินค้าเพียง <b>{n80} ตัว</b> จากทั้งหมด <b>{total_skus} ตัว</b> '
            f'({fmt.pct(n80/total_skus)}) ทำยอดขายรวมกันได้ถึง <b>80%</b> — '
            f'สินค้ากลุ่มนี้คือกลุ่มที่ห้ามของขาดสต๊อก')

    left, right = st.columns([1, 1], gap="large")
    with left:
        ui.section("ส่วนแบ่งสะสมของสินค้าทั้งร้าน",
                   "ใช้ดูว่าต้องดูแลสินค้ากี่ตัวจึงครอบคลุมยอดขายส่วนใหญ่")
        st.plotly_chart(charts.pareto_line(all_products, n80=n80), use_container_width=True,
                        config=charts.PLOTLY_CONFIG)
    with right:
        ui.section("ยอดขายแยกตามหมวดสินค้า", "")
        st.plotly_chart(charts.category_bars(metrics.category_mix(df)),
                        use_container_width=True, config=charts.PLOTLY_CONFIG)

    # ---- มาแรง / ตกลง ----
    ui.section("สินค้าที่กำลังมาและกำลังตก", "เทียบยอด 28 วันล่าสุด กับ 28 วันก่อนหน้า")
    rf = metrics.rising_falling(df, days=28)
    if rf.empty:
        st.info("ข้อมูลในช่วงที่เลือกยังไม่พอเทียบ 28 วันสองช่วง ลองขยายช่วงวันที่")
    else:
        up, down = st.columns(2, gap="large")
        with up:
            st.markdown("**มาแรง 5 อันดับแรก**")
            st.dataframe(_fmt_rf(rf.head(5)), use_container_width=True, hide_index=True)
        with down:
            st.markdown("**ยอดตก 5 อันดับแรก**")
            st.dataframe(_fmt_rf(rf.tail(5)[::-1]), use_container_width=True, hide_index=True)

    with st.expander("ดูตารางสินค้าทั้งหมด"):
        table = all_products.copy()
        table["อันดับ"] = range(1, len(table) + 1)
        table["สินค้า"] = table["product_name"]
        table["ยอดขาย"] = table["revenue"].map(fmt.baht)
        table["จำนวนชิ้น"] = table["qty"].map(lambda v: fmt.num(v))
        table["บิล"] = table["orders"].map(lambda v: fmt.num(v))
        table["ส่วนแบ่ง"] = table["share"].map(lambda v: fmt.pct(v))
        st.dataframe(table[["อันดับ", "สินค้า", "ยอดขาย", "จำนวนชิ้น", "บิล", "ส่วนแบ่ง"]],
                     use_container_width=True, hide_index=True)
        st.download_button("ดาวน์โหลดเป็น CSV",
                           all_products.to_csv(index=False).encode("utf-8-sig"),
                           file_name="สินค้าขายดี.csv", mime="text/csv")


def _fmt_rf(frame: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({
        "สินค้า": frame["product_name"],
        "28 วันก่อนหน้า": frame["ก่อนหน้า"].map(fmt.baht),
        "28 วันล่าสุด": frame["ล่าสุด"].map(fmt.baht),
        "เปลี่ยนแปลง": frame["เปลี่ยนแปลง %"].map(
            lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—"),
    })
    return out
