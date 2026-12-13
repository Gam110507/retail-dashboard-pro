"""แดชบอร์ดยอดขายร้านค้าปลีก — จุดเริ่มต้นของแอป

รัน:  streamlit run app.py
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

from retaildash import etl, fmt, metrics, storage, ui  # noqa: E402
from retaildash.config import CHANNEL_LABELS, SETTINGS  # noqa: E402
from retaildash.views import data_sources, forecast_view, overview, products, timing  # noqa: E402

st.set_page_config(
    page_title=f"แดชบอร์ดยอดขาย | {SETTINGS.shop_name}",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = {
    "ภาพรวมยอดขาย": "overview",
    "สินค้าขายดี": "products",
    "วันและเวลาที่ขายดี": "timing",
    "พยากรณ์ยอดขาย": "forecast",
    "ข้อมูลและการอัปเดต": "data",
}

PRESETS = {
    "7 วันล่าสุด": 7,
    "30 วันล่าสุด": 30,
    "90 วันล่าสุด": 90,
    "12 เดือนล่าสุด": 365,
    "ทั้งหมด": None,
    "กำหนดเอง": "custom",
}


@st.cache_data(ttl=600, show_spinner="กำลังโหลดข้อมูลยอดขาย...")
def load_data() -> pd.DataFrame:
    return storage.load_sales()


def auto_refresh_if_stale() -> None:
    """อัปเดตข้อมูลเองเมื่อข้อมูลเก่ากว่ารอบที่ตั้งไว้ — ทำครั้งเดียวต่อการเปิดแอป"""
    if st.session_state.get("_auto_checked"):
        return
    st.session_state["_auto_checked"] = True
    try:
        if etl.is_stale():
            with st.spinner("ข้อมูลเก่ากว่ารอบที่ตั้งไว้ กำลังอัปเดตให้อัตโนมัติ..."):
                report = etl.run()
            if report.rows_new:
                st.cache_data.clear()
    except Exception as exc:  # noqa: BLE001 — แดชบอร์ดต้องเปิดได้แม้การอัปเดตล้มเหลว
        st.session_state["_auto_error"] = str(exc)


def sidebar(full: pd.DataFrame) -> tuple[str, pd.Timestamp, pd.Timestamp, list[str], list[str], str]:
    with st.sidebar:
        st.markdown(f'<div class="rd-side-brand">{SETTINGS.shop_name}</div>', unsafe_allow_html=True)
        st.markdown('<div class="rd-side-meta">แดชบอร์ดยอดขายและพยากรณ์</div>',
                    unsafe_allow_html=True)

        info = storage.last_run()
        if info and info.get("finished_at") is not None:
            stamp = pd.to_datetime(info["finished_at"]).strftime("%d/%m/%Y %H:%M")
            kind = {"success": "good", "warning": "warning", "error": "critical"}.get(
                info.get("status", ""), "good")
            st.markdown(ui.pill(f"ข้อมูลอัปเดต {stamp}", kind), unsafe_allow_html=True)
        st.divider()

        page = st.radio("เมนู", list(PAGES), label_visibility="collapsed")
        st.divider()

        if full.empty:
            return page, pd.Timestamp.today(), pd.Timestamp.today(), [], [], "ไม่มีข้อมูล"

        data_min = full["order_date"].min().normalize()
        data_max = full["order_date"].max().normalize()

        st.markdown("**ช่วงเวลา**")
        preset = st.selectbox("ช่วงเวลา", list(PRESETS), index=2, label_visibility="collapsed")
        span = PRESETS[preset]
        if span == "custom":
            picked = st.date_input("เลือกช่วงวันที่", value=(data_max - dt.timedelta(days=29), data_max),
                                   min_value=data_min.date(), max_value=data_max.date())
            if isinstance(picked, tuple) and len(picked) == 2:
                start, end = pd.Timestamp(picked[0]), pd.Timestamp(picked[1])
            else:
                start, end = data_max - pd.Timedelta(days=29), data_max
        elif span is None:
            start, end = data_min, data_max
        else:
            start, end = data_max - pd.Timedelta(days=span - 1), data_max
        start = max(start, data_min)

        st.markdown("**ช่องทางการขาย**")
        all_channels = sorted(full["channel"].unique())
        channels = st.multiselect(
            "ช่องทาง", all_channels, default=all_channels,
            format_func=lambda c: CHANNEL_LABELS.get(c, c), label_visibility="collapsed")

        st.markdown("**หมวดสินค้า**")
        all_cats = sorted(full["category"].unique())
        categories = st.multiselect("หมวดสินค้า", all_cats, default=[],
                                    placeholder="ทุกหมวด", label_visibility="collapsed")

        st.divider()
        st.caption(f"ข้อมูลที่มี: {fmt.thai_date(data_min)} – {fmt.thai_date(data_max)}\n\n"
                   f"ฐานข้อมูล: {'PostgreSQL' if SETTINGS.using_postgres else 'SQLite ในเครื่อง'}")

        label = f"{fmt.thai_date(start)} – {fmt.thai_date(end)} ({(end-start).days + 1} วัน)"
        return page, start, end, channels or all_channels, categories, label


def main() -> None:
    ui.inject_css()
    auto_refresh_if_stale()

    full = load_data()
    page, start, end, channels, categories, label = sidebar(full)

    if st.session_state.get("_auto_error"):
        st.warning(f"อัปเดตข้อมูลอัตโนมัติไม่สำเร็จ: {st.session_state['_auto_error']} "
                   "— ตัวเลขที่เห็นคือข้อมูลรอบล่าสุดที่อัปเดตสำเร็จ")

    if full.empty:
        ui.page_title("ยังไม่มีข้อมูลในระบบ", "เริ่มต้นด้วยการนำเข้าไฟล์ยอดขาย")
        ui.note('วางไฟล์ยอดขายไว้ในโฟลเดอร์ <b>data/raw</b> แล้วสั่ง '
                '<code>python scripts/run_etl.py</code> '
                'หรือสร้างข้อมูลตัวอย่างด้วย <code>python scripts/generate_demo_data.py</code>')
        data_sources.render(full)
        return

    scoped = metrics.filter_period(full, start, end, channels, categories)

    if PAGES[page] == "overview":
        overview.render(scoped, full, label)
    elif PAGES[page] == "products":
        products.render(scoped, label)
    elif PAGES[page] == "timing":
        timing.render(scoped, label)
    elif PAGES[page] == "forecast":
        forecast_view.render(full, SETTINGS.forecast_horizon_days)
    else:
        data_sources.render(full)


if __name__ == "__main__":
    main()
