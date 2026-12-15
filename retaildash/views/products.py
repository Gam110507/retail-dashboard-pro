"""หน้าสินค้าขายดี — ควรสต๊อกอะไร และตัวไหนกำลังมา/กำลังตก"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, forecast as fc_mod, forecast_store, metrics, ui



# ทุก cache ใช้ "ลายนิ้วมือ" ของตารางเป็นกุญแจ (metrics.frame_token) แทนการแฮชทั้งตาราง
# ตัวตารางเองส่งเข้าไปแบบขึ้นต้นด้วย _ เพื่อบอก Streamlit ว่าไม่ต้องแฮช

@st.cache_data(ttl=600, show_spinner=False)
def _all_products(_df: pd.DataFrame, token: str) -> pd.DataFrame:
    """อันดับสินค้าทั้งหมด — cache ไว้ เพราะหน้านี้เรียกใช้ซ้ำหลายจุดในรอบเดียว"""
    return metrics.top_products(_df, n=10_000)


@st.cache_data(ttl=600, show_spinner=False)
def _rising_falling(_df: pd.DataFrame, token: str, days: int) -> pd.DataFrame:
    return metrics.rising_falling(_df, days=days)


@st.cache_data(ttl=600, show_spinner=False)
def _reorder_plan(_full: pd.DataFrame, _stock: pd.DataFrame, token: str,
                  cover_days: int) -> pd.DataFrame:
    """ใช้ยอดขายทั้งร้านย้อนหลังทั้งหมด (ไม่ขึ้นกับตัวกรอง) เหมือนหน้าพยากรณ์

    ผลเก็บไว้ในฐานข้อมูลตามรุ่นของข้อมูล ข้อมูลไม่เปลี่ยนก็ไม่คำนวณใหม่
    """
    return forecast_store.reorder_plan(
        _full, metrics.daily_revenue(_full), forecast_store.data_version(_full),
        cover_days, _stock)


@st.cache_data(ttl=600, show_spinner=False)
def _category_mix(_df: pd.DataFrame, token: str) -> pd.DataFrame:
    return metrics.category_mix(_df)


def render(df: pd.DataFrame, period_label: str, stock: pd.DataFrame | None = None,
           full: pd.DataFrame | None = None) -> None:
    ui.page_title("สินค้าขายดี", period_label)
    if df.empty:
        st.warning("ไม่มีข้อมูลในช่วงที่เลือก")
        return

    token = metrics.frame_token(df)
    all_products = _all_products(df, token)
    n80 = int((all_products["cum_share"] < 0.8).sum() + 1)
    total_skus = len(all_products)
    top_one = all_products.iloc[0]

    ui.headline(f'สินค้า <b>{n80} จาก {total_skus} รายการ</b> ทำยอดได้ 80% ของร้าน '
                f'สินค้ากลุ่มนี้ต้องไม่ปล่อยให้ขาด · ขายดีที่สุดคือ '
                f'<b>{top_one["product_name"]}</b> ({fmt.baht(top_one["revenue"])})')

    ui.kpi_row([
        ui.Kpi("สินค้าขายดีที่สุด", top_one["product_name"],
               note=f'{fmt.baht(top_one["revenue"])} · {fmt.pct(top_one["share"])} ของยอดขาย',
               text_value=True),
        ui.Kpi("สินค้าหลัก", f"{n80} รายการ", note="ทำยอดรวมกันได้ 80% ของร้าน"),
        ui.Kpi("สินค้าที่ขายได้", f"{total_skus} รายการ", note="ในช่วงที่เลือก"),
    ])

    ui.spacer(24)       # การ์ดกับแถวตัวเลือกชิดกันเกินไป
    c1, c2, _ = st.columns([1, 1.5, 2])
    with c1:
        top_n = st.selectbox("แสดงกี่อันดับ", [5, 10, 15, 20], index=1)
    with c2:
        rank_by = st.radio("เรียงตาม", ["revenue", "qty"], index=0,
                           format_func=lambda v: "ยอดขาย" if v == "revenue" else "จำนวนชิ้น",
                           horizontal=True)
    top = (all_products.sort_values(rank_by, ascending=False).head(top_n)
           if rank_by in all_products.columns else metrics.top_products(df, n=top_n, by=rank_by))

    ui.section(f"อันดับสินค้าขายดี {top_n} อันดับแรก")
    st.plotly_chart(charts.top_product_bars(top), use_container_width=True,
                    config=charts.PLOTLY_CONFIG)

    ui.section("ยอดขายตามหมวด")
    st.plotly_chart(charts.category_bars(_category_mix(df, token)),
                    use_container_width=True, config=charts.PLOTLY_CONFIG)

    with st.expander("ดูรายชื่อสินค้าหลักของร้าน"):
        core = all_products.head(n80).copy()
        core_table = pd.DataFrame({
            "อันดับ": range(1, len(core) + 1),
            "สินค้า": core["product_name"],
            "ยอดขาย": core["revenue"].map(fmt.baht),
            "ส่วนแบ่ง": core["share"].map(lambda v: fmt.pct(v)),
        })
        ui.table(core_table, right_cols=["อันดับ", "ยอดขาย", "ส่วนแบ่ง"],
                 narrow_cols=["อันดับ"], max_height=420, hide_on_phone=["ส่วนแบ่ง"])
        st.plotly_chart(charts.pareto_line(all_products, n80=n80), use_container_width=True,
                        config=charts.PLOTLY_CONFIG)
        ui.caption("เส้นบอกว่าสินค้ากี่รายการแรกรวมกันได้กี่เปอร์เซ็นต์ของยอดขาย")

    _reorder_section(full if full is not None else df, stock)

    ui.section("มาแรงและยอดตก", "4 สัปดาห์ล่าสุด เทียบ 4 สัปดาห์ก่อน")
    rf = _rising_falling(df, token, 28)
    if rf.empty:
        st.info("ช่วงที่เลือกสั้นเกินกว่าจะเทียบสองช่วง ลองขยายช่วงวันที่ให้ยาวกว่า 8 สัปดาห์")
    else:
        up, down = st.columns(2, gap="large")
        with up:
            st.markdown("**มาแรง**")
            ui.table(_fmt_rf(rf.head(5)), right_cols=["4 สัปดาห์ก่อน", "4 สัปดาห์ล่าสุด"],
                     direction_cols=["เปลี่ยนแปลง"], hide_on_phone=["4 สัปดาห์ก่อน"])
        with down:
            st.markdown("**ยอดตก**")
            ui.table(_fmt_rf(rf.tail(5)[::-1]), right_cols=["4 สัปดาห์ก่อน", "4 สัปดาห์ล่าสุด"],
                     direction_cols=["เปลี่ยนแปลง"], hide_on_phone=["4 สัปดาห์ก่อน"])

    with st.expander("ตารางสินค้าทั้งหมด"):
        table = all_products.copy()
        table["อันดับ"] = range(1, len(table) + 1)
        table["สินค้า"] = table["product_name"]
        table["ยอดขาย"] = table["revenue"].map(fmt.baht)
        table["จำนวนชิ้น"] = table["qty"].map(lambda v: fmt.num(v))
        table["บิล"] = table["orders"].map(lambda v: fmt.num(v))
        table["ส่วนแบ่ง"] = table["share"].map(lambda v: fmt.pct(v))
        shown = table[["อันดับ", "สินค้า", "ยอดขาย", "จำนวนชิ้น", "บิล", "ส่วนแบ่ง"]]
        ui.table(shown, right_cols=["อันดับ", "ยอดขาย", "จำนวนชิ้น", "บิล", "ส่วนแบ่ง"],
                 narrow_cols=["อันดับ"],
                 max_height=460, hide_on_phone=["บิล", "จำนวนชิ้น", "ส่วนแบ่ง"])
        st.download_button("ดาวน์โหลดตาราง (เปิดใน Excel ได้)",
                           all_products.to_csv(index=False).encode("utf-8-sig"),
                           file_name="สินค้าขายดี.csv", mime="text/csv")


@st.fragment
def _reorder_section(full: pd.DataFrame, stock: pd.DataFrame | None) -> None:
    """ตารางสั่งของตารางเดียวของทั้งแอป — ใช้ยอดพยากรณ์เป็นฐาน เรียงจากของที่จะหมดก่อน"""
    # เป็น fragment: เปลี่ยนจำนวนวันแล้วคิดใหม่เฉพาะตารางนี้ ไม่ต้องวาดทั้งหน้าใหม่
    ui.section("ควรสั่งอะไรบ้าง",
               "เรียงจากของที่จะหมดก่อน · คิดจากยอดที่คาดว่าจะขายได้ และเผื่อของไว้กันขาด")
    if stock is None or stock.empty:
        ui.note('ยังไม่มีข้อมูลของคงเหลือ · ส่งไฟล์สต๊อกเข้ามาที่หน้า <b>ข้อมูล</b> '
                '(ตั้งชื่อไฟล์ให้มีคำว่า <b>stock</b> หรือ <b>คงเหลือ</b> '
                'และมีคอลัมน์ รหัสสินค้า · สินค้า · คงเหลือ) แล้วหน้านี้จะบอกว่าควรสั่งอะไรก่อน')
        return

    choices = list(fc_mod.COVER_CHOICES)
    c1, _ = st.columns([1, 3])
    with c1:
        cover_days = st.selectbox(
            "อยากให้มีของพอขายกี่วัน", choices,
            index=choices.index(fc_mod.DEFAULT_COVER_DAYS),
            format_func=lambda v: f"{v} วัน",
            help="ตัวเลขที่ควรสั่งคือ ยอดที่คาดว่าจะขายได้ในช่วงนี้ บวกเผื่อกันขาด "
                 "แล้วหักของที่มีอยู่แล้ว")

    # กุญแจ cache รวมลายนิ้วมือของสต๊อกด้วย ของคงเหลือเปลี่ยนเมื่อไรตารางต้องคิดใหม่
    key = f"{metrics.frame_token(full)}#{len(stock)}|{float(stock['qty_on_hand'].sum()):.0f}"
    plan = _reorder_plan(full, stock, key, int(cover_days))
    plan = plan[plan["qty_on_hand"].notna()]
    if plan.empty:
        ui.note("ยังคำนวณไม่ได้ ต้องมียอดขายย้อนหลังอย่างน้อย 90 วัน "
                "และรหัสสินค้าในไฟล์สต๊อกต้องตรงกับในยอดขาย")
        return

    need = plan[plan["reorder_qty"] > 0]
    if need.empty:
        ui.headline(f'ของที่มีอยู่พอขายได้ครบ <b>{cover_days} วัน</b> ทุกรายการ ยังไม่ต้องสั่งเพิ่ม')
        return

    first = need.iloc[0]
    ui.headline(f'ถ้าอยากมีของพอขายอีก <b>{cover_days} วัน</b> ต้องสั่งเพิ่ม '
                f'<b>{len(need)} รายการ</b> · ตัวที่ด่วนที่สุดคือ '
                f'<b>{first["product_name"]}</b> '
                f'(เหลือพอขายอีก {first["days_left"]:.0f} วัน ควรสั่ง '
                f'{first["reorder_qty"]:,.0f} ชิ้น)')

    table = pd.DataFrame({
        "สินค้า": need["product_name"],
        "คงเหลือ": need["qty_on_hand"].map(lambda v: f"{v:,.0f} ชิ้น"),
        f"คาดว่าจะขายได้ ({cover_days} วัน)":
            need["forecast_units"].map(lambda v: f"{v:,.0f} ชิ้น"),
        "เผื่อกันขาด": need["safety_qty"].map(lambda v: f"{v:,.0f} ชิ้น"),
        "พอขายอีกกี่วัน": need["days_left"].map(
            lambda v: "—" if pd.isna(v) else f"{v:,.0f} วัน"),
        "ควรสั่งเพิ่ม": need["reorder_qty"].map(lambda v: f"{v:,.0f} ชิ้น"),
    })
    ui.table(table, right_cols=list(table.columns)[1:],
             max_height=482 if len(table) > 10 else None,
             hide_on_phone=[f"คาดว่าจะขายได้ ({cover_days} วัน)", "เผื่อกันขาด"])
    st.download_button("ดาวน์โหลดรายการที่ควรสั่ง (เปิดใน Excel ได้)",
                       table.to_csv(index=False).encode("utf-8-sig"),
                       file_name="ของที่ควรสั่ง.csv", mime="text/csv",
                       key="dl_reorder")
    ui.caption("เผื่อกันขาด = ของที่สั่งเพิ่มไว้สำหรับวันที่ขายดีกว่าปกติ ของจะได้ไม่ขาด · "
               "คิดจากยอดขายทั้งร้านย้อนหลังทั้งหมด ไม่ขึ้นกับช่วงเวลาในเมนูข้าง")


def _fmt_rf(frame: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "สินค้า": frame["product_name"],
        "4 สัปดาห์ก่อน": frame["ก่อนหน้า"].map(fmt.baht),
        "4 สัปดาห์ล่าสุด": frame["ล่าสุด"].map(fmt.baht),
        "เปลี่ยนแปลง": frame["เปลี่ยนแปลง %"].map(
            lambda v: fmt.pct(v, sign=True) if pd.notna(v) else "—"),
    })
