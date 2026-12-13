"""หน้าสินค้าขายดี — ควรสต๊อกอะไร และตัวไหนกำลังมา/กำลังตก"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, metrics, ui
from ..theme import DIRECTION


def render(df: pd.DataFrame, period_label: str) -> None:
    ui.page_title("สินค้าขายดี", period_label)
    if df.empty:
        st.warning("ไม่มีข้อมูลในช่วงที่เลือก")
        return

    all_products = metrics.top_products(df, n=10_000)
    n80 = int((all_products["cum_share"] < 0.8).sum() + 1)
    total_skus = len(all_products)
    top_one = all_products.iloc[0]

    ui.kpi_row([
        ui.Kpi("สินค้าขายดีที่สุด", top_one["product_name"],
               note=f'{fmt.baht(top_one["revenue"])} · {fmt.pct(top_one["share"])} ของยอดขาย',
               text_value=True, accent=True),
        ui.Kpi("ทำยอดได้ 80%", f"{n80} ตัว", note=f"จากสินค้าทั้งหมด {total_skus} ตัว"),
        ui.Kpi("สินค้าที่ขายได้", f"{total_skus} ตัว", note="ในช่วงที่เลือก"),
    ])

    c1, c2, _ = st.columns([1, 1.5, 2])
    with c1:
        top_n = st.selectbox("แสดงกี่อันดับ", [5, 10, 15, 20], index=1)
    with c2:
        rank_by = st.radio("เรียงตาม", ["revenue", "qty"], index=0,
                           format_func=lambda v: "ยอดขาย" if v == "revenue" else "จำนวนชิ้น",
                           horizontal=True)
    top = metrics.top_products(df, n=top_n, by=rank_by)

    ui.section(f"อันดับสินค้าขายดี {top_n} อันดับแรก")
    with ui.card():
        st.plotly_chart(charts.top_product_bars(top), use_container_width=True,
                        config=charts.PLOTLY_CONFIG)
        ui.caption("ตัวเลขท้ายแท่งคือยอดขายและส่วนแบ่งของยอดทั้งหมดในช่วงนี้")

    ui.note(f'สินค้า <b>{n80} ตัว</b> จาก <b>{total_skus} ตัว</b> ทำยอดรวมกันได้ <b>80%</b> — '
            f'กลุ่มนี้คือกลุ่มที่ห้ามของขาด')

    left, right = st.columns(2, gap="large")
    with left:
        ui.section("ต้องดูแลสินค้ากี่ตัว")
        with ui.card():
            st.plotly_chart(charts.pareto_line(all_products, n80=n80), use_container_width=True,
                            config=charts.PLOTLY_CONFIG)
            ui.caption("เส้นบอกว่าสินค้ากี่ตัวแรกรวมกันได้กี่เปอร์เซ็นต์ของยอดขาย")
    with right:
        ui.section("ยอดขายตามหมวด")
        with ui.card():
            st.plotly_chart(charts.category_bars(metrics.category_mix(df)),
                            use_container_width=True, config=charts.PLOTLY_CONFIG)
            ui.caption("ตัวเลขท้ายแท่งคือยอดขายและส่วนแบ่งของยอดทั้งหมด")

    ui.section("มาแรงและยอดตก", "เทียบ 28 วันล่าสุด กับ 28 วันก่อนหน้า")
    rf = metrics.rising_falling(df, days=28)
    if rf.empty:
        st.info("ช่วงที่เลือกสั้นเกินกว่าจะเทียบ 28 วันสองช่วง ลองขยายช่วงวันที่")
    else:
        up, down = st.columns(2, gap="large")
        with up:
            with ui.card():
                st.markdown("**มาแรง**")
                st.dataframe(_styled_rf(rf.head(5)), use_container_width=True, hide_index=True)
        with down:
            with ui.card():
                st.markdown("**ยอดตก**")
                st.dataframe(_styled_rf(rf.tail(5)[::-1]), use_container_width=True,
                             hide_index=True)

    with st.expander("ตารางสินค้าทั้งหมด"):
        table = all_products.copy()
        table["อันดับ"] = range(1, len(table) + 1)
        table["สินค้า"] = table["product_name"]
        table["ยอดขาย"] = table["revenue"].map(fmt.baht)
        table["จำนวนชิ้น"] = table["qty"].map(lambda v: fmt.num(v))
        table["บิล"] = table["orders"].map(lambda v: fmt.num(v))
        table["ส่วนแบ่ง"] = table["share"].map(lambda v: fmt.pct(v))
        st.dataframe(table[["อันดับ", "สินค้า", "ยอดขาย", "จำนวนชิ้น", "บิล", "ส่วนแบ่ง"]],
                     use_container_width=True, hide_index=True)
        st.download_button("ดาวน์โหลด CSV",
                           all_products.to_csv(index=False).encode("utf-8-sig"),
                           file_name="สินค้าขายดี.csv", mime="text/csv")


def _styled_rf(frame: pd.DataFrame):
    """ระบายสีคอลัมน์เปลี่ยนแปลงตามทิศทาง — เขียวขึ้น แดงลง (ใช้เฉพาะกับทิศทาง)"""
    table = _fmt_rf(frame)

    def tone(value: str) -> str:
        if value.startswith("+"):
            return f"color: {DIRECTION['up']}; font-weight: 600"
        if value.startswith("-"):
            return f"color: {DIRECTION['down']}; font-weight: 600"
        return ""

    return table.style.map(tone, subset=["เปลี่ยนแปลง"])


def _fmt_rf(frame: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "สินค้า": frame["product_name"],
        "28 วันก่อน": frame["ก่อนหน้า"].map(fmt.baht),
        "28 วันล่าสุด": frame["ล่าสุด"].map(fmt.baht),
        "เปลี่ยนแปลง": frame["เปลี่ยนแปลง %"].map(
            lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—"),
    })
