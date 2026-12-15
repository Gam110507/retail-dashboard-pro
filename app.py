"""แดชบอร์ดยอดขายร้านค้าปลีก — จุดเริ่มต้นของแอป

รัน:  streamlit run app.py
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

sys.path.insert(0, str(Path(__file__).resolve().parent))

from retaildash import auth, demo, etl, fmt, metrics, storage, ui  # noqa: E402
from retaildash.config import CHANNEL_LABELS, SETTINGS  # noqa: E402
from retaildash.views import (  # noqa: E402
    data_sources, forecast_view, monthly, overview, products, timing,
)


def _tab_title() -> str:
    """ชื่อบนแท็บเบราว์เซอร์ — ตามชื่อร้านที่ตั้งไว้ในแอป"""
    try:
        return f"แดชบอร์ดยอดขาย | {ui.shop_name()}"
    except Exception:  # noqa: BLE001 — ต่อฐานไม่ได้ก็ใช้ชื่อตั้งต้น
        return f"แดชบอร์ดยอดขาย | {SETTINGS.shop_name}"


st.set_page_config(
    page_title=_tab_title(),
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="auto",   # พับเมนูเองบนจอมือถือ
)

PAGES = {
    "ยอดขายตอนนี้": "overview",
    "สินค้าขายดี": "products",
    "วันเวลาขายดี": "timing",
    "ยอดรายเดือน": "monthly",
    "พยากรณ์ยอดขาย": "forecast",
    "ข้อมูล": "data",
}

PRESETS = {
    "7 วันล่าสุด": 7,
    "30 วันล่าสุด": 30,
    "90 วันล่าสุด": 90,
    "12 เดือนล่าสุด": 365,
    "ทั้งหมด": None,
    "กำหนดเอง": "custom",
}


#: หน้าที่ตั้งใจให้ดูทั้งร้านย้อนหลังทั้งหมด ไม่ขึ้นกับตัวกรอง
WHOLE_SHOP_PAGES = {"forecast"}


def scroll_to_top_on_page_change(page: str) -> None:
    """เปลี่ยนหน้าแล้วเลื่อนขึ้นบนสุด และบนมือถือให้เมนูพับเองหลังเลือกหน้า

    ต้องใช้ components.html เพราะ st.markdown ตัดแท็ก script ทิ้ง สคริปต์จึงไม่เคยทำงาน
    """
    if st.session_state.get("_last_page") == page:
        return
    first = "_last_page" not in st.session_state
    st.session_state["_last_page"] = page
    if first:
        return      # เปิดแอปครั้งแรก อยู่บนสุดอยู่แล้ว ไม่ต้องพับเมนู
    # ใส่ชื่อหน้าไว้ในเนื้อหาด้วย ถ้าเนื้อหาเหมือนเดิมทุกครั้ง เบราว์เซอร์จะไม่โหลดใหม่
    # สคริปต์เลยทำงานแค่ครั้งแรก เปลี่ยนหน้าครั้งถัดไปเมนูก็ไม่พับ
    components.html(
        f"<!-- {page} -->" + """
<script>
const doc = window.parent.document;
// เนื้อหาหน้าใหม่ทยอยวาด ถ้าเลื่อนครั้งเดียวบางทีเบราว์เซอร์เลื่อนกลับลงไปที่เดิม
// จึงสั่งซ้ำอีกสองสามจังหวะจนกว่าหน้าจะวาดเสร็จ
const toTop = () => {
  doc.querySelector('section.main, .stMain')?.scrollTo({top: 0, behavior: 'instant'});
  doc.querySelector('[data-testid="stAppViewContainer"] > .main')?.scrollTo({top: 0, behavior: 'instant'});
  window.parent.scrollTo({top: 0, behavior: 'instant'});
  doc.documentElement.scrollTop = 0;
  doc.body.scrollTop = 0;
};
toTop();
[60, 250, 600, 1200].forEach(ms => setTimeout(toTop, ms));
if (window.parent.innerWidth < 768) {
  // บนมือถือเมนูทับเนื้อหาทั้งจอ เลือกหน้าแล้วต้องพับเองไม่งั้นต้องกดปิดทุกครั้ง
  // ปุ่มพับเมนูอาจยังวาดไม่เสร็จตอนสคริปต์ทำงาน จึงลองซ้ำสองสามจังหวะ
  const closeMenu = () => {
    const sb = doc.querySelector('[data-testid="stSidebar"]');
    if (!sb || sb.getAttribute('aria-expanded') === 'false' || sb.offsetWidth < 50) return true;
    const btn = doc.querySelector('[data-testid="stSidebarCollapseButton"] button')
             || doc.querySelector('[data-testid="stSidebarCollapseButton"]');
    btn?.click();
    return false;
  };
  if (!closeMenu()) [120, 400, 900].forEach(ms => setTimeout(closeMenu, ms));
}
</script>
        """,
        height=0,
    )


@st.cache_data(ttl=600, show_spinner="กำลังโหลดข้อมูลยอดขาย...")
def load_data() -> pd.DataFrame:
    return storage.load_sales()


@st.cache_data(ttl=600, show_spinner=False)
def load_stock(_sales: pd.DataFrame, token: str) -> pd.DataFrame:
    """ของคงเหลือ — ร้านที่ยังไม่เคยส่งไฟล์สต๊อกมาจะได้ตารางว่าง ไม่ใช่ error

    ถ้าเป็นฐานข้อมูลตัวอย่างและยังไม่มีสต๊อกเลย จะแต่งให้เองหนึ่งครั้ง (ของร้านจริงไม่แตะ)
    """
    try:
        current = storage.load_stock()
        if current.empty and demo.ensure_sample_stock(_sales):
            current = storage.load_stock()
        return current
    except Exception:  # noqa: BLE001 — ฟีเจอร์เสริม ห้ามทำให้แดชบอร์ดเปิดไม่ได้
        return pd.DataFrame()


def ensure_data_exists() -> None:
    """เปิดครั้งแรกแล้วยังไม่มีข้อมูลเลย — สร้างข้อมูลตัวอย่างให้ใช้ได้ทันที

    กรณีนี้เกิดบน Streamlit Community Cloud ที่ไม่มีไฟล์ข้อมูลติดมากับรีโพ
    ถ้ามีไฟล์จริงอยู่แล้วจะข้ามไปเฉย ๆ
    """
    if st.session_state.get("_bootstrapped"):
        return
    st.session_state["_bootstrapped"] = True
    try:
        if demo.needs_bootstrap():
            with st.spinner("เปิดครั้งแรก กำลังสร้างข้อมูลตัวอย่างให้ลองใช้ สักครู่..."):
                demo.bootstrap()
            st.cache_data.clear()
        elif demo.needs_reseed():
            # ฐานที่ประกาศว่าเป็นข้อมูลตัวอย่าง และข้อมูลยังเป็นชุดเก่า — สร้างใหม่ให้ตรงของจริง
            with st.spinner("กำลังปรับข้อมูลตัวอย่างให้เป็นชุดใหม่ สักครู่..."):
                demo.reseed()
            st.cache_data.clear()
    except Exception as exc:  # noqa: BLE001 — เปิดแอปให้ได้ก่อน แล้วค่อยบอกว่าพลาดตรงไหน
        st.session_state["_bootstrap_error"] = str(exc)


def auto_refresh_if_stale() -> None:
    """อัปเดตข้อมูลเองเมื่อข้อมูลเก่ากว่ารอบที่ตั้งไว้ — ทำครั้งเดียวต่อการเปิดแอป"""
    if st.session_state.get("_auto_checked"):
        return
    st.session_state["_auto_checked"] = True
    try:
        if etl.is_stale():
            with st.spinner("กำลังอัปเดตข้อมูลให้เป็นล่าสุด..."):
                report = etl.run()
            if report.rows_new:
                st.cache_data.clear()
    except Exception as exc:  # noqa: BLE001 — แดชบอร์ดต้องเปิดได้แม้การอัปเดตล้มเหลว
        st.session_state["_auto_error"] = str(exc)


@st.cache_data(ttl=60, show_spinner=False)
def _status_pills() -> tuple[bool, dict | None]:
    """สถานะที่โชว์ในเมนูข้าง — ถามฐานข้อมูลนาทีละครั้งพอ ไม่ใช่ทุกครั้งที่กด"""
    try:
        return demo.is_demo(), storage.last_run()
    except Exception:  # noqa: BLE001 — เมนูต้องขึ้นเสมอ
        return False, None


def sidebar(full: pd.DataFrame):
    with st.sidebar:
        logo = ui.shop_logo_src()
        if logo:
            st.markdown(f'<img class="rd-logo" src="{logo}" alt="โลโก้ร้าน">',
                        unsafe_allow_html=True)
        st.markdown(f'<div class="rd-brand">{ui.shop_name()}</div>'
                    '<div class="rd-brand-sub">แดชบอร์ดยอดขาย</div>', unsafe_allow_html=True)

        is_demo, info = _status_pills()
        if is_demo:
            st.markdown(ui.pill("ข้อมูลตัวอย่างสำหรับทดลองใช้", "warning"),
                        unsafe_allow_html=True)

        if info and info.get("finished_at") is not None:
            ts = pd.to_datetime(info["finished_at"])
            stamp = f"{fmt.thai_date(ts)} {ts:%H:%M} น."
            kind = {"success": "good", "warning": "warning", "error": "critical"}.get(
                info.get("status", ""), "good")
            st.markdown(ui.pill(f"อัปเดต {stamp}", kind), unsafe_allow_html=True)

        st.divider()
        page = st.radio("เมนู", list(PAGES), label_visibility="collapsed")
        scroll_to_top_on_page_change(page)
        whole_shop = PAGES[page] in WHOLE_SHOP_PAGES

        if full.empty:
            return page, pd.Timestamp.today(), pd.Timestamp.today(), [], [], "ไม่มีข้อมูล"

        data_min = full["order_date"].min().normalize()
        data_max = full["order_date"].max().normalize()

        st.divider()
        st.markdown('<div class="rd-side-label">ช่วงเวลา</div>', unsafe_allow_html=True)
        if whole_shop:
            st.caption("หน้านี้ดูข้อมูลทั้งร้านย้อนหลังทั้งหมด จึงเลือกช่วงเวลาไม่ได้")
        preset = st.selectbox("ช่วงเวลา", list(PRESETS), index=2, label_visibility="collapsed",
                              disabled=whole_shop)
        span = PRESETS[preset]
        if span == "custom":
            picked = st.date_input("เลือกช่วงวันที่",
                                   value=(data_max - dt.timedelta(days=29), data_max),
                                   min_value=data_min.date(), max_value=data_max.date(),
                                   format="DD/MM/YYYY", label_visibility="collapsed")
            if isinstance(picked, tuple) and len(picked) == 2:
                start, end = pd.Timestamp(picked[0]), pd.Timestamp(picked[1])
            else:
                start, end = data_max - pd.Timedelta(days=29), data_max
        elif span is None:
            start, end = data_min, data_max
        else:
            start, end = data_max - pd.Timedelta(days=span - 1), data_max
        start = max(start, data_min)

        st.markdown('<div class="rd-side-label">ช่องทางการขาย</div>', unsafe_allow_html=True)
        all_channels = sorted(full["channel"].unique())
        channels = st.multiselect("ช่องทาง", all_channels, default=all_channels,
                                  format_func=lambda c: CHANNEL_LABELS.get(c, c),
                                  label_visibility="collapsed", disabled=whole_shop)

        st.markdown('<div class="rd-side-label">หมวดสินค้า</div>', unsafe_allow_html=True)
        all_cats = sorted(full["category"].unique())
        categories = st.multiselect("หมวดสินค้า", all_cats, default=[],
                                    placeholder="ทุกหมวด", label_visibility="collapsed",
                                    disabled=whole_shop)

        st.divider()
        st.markdown(
            '<div class="rd-side-card">'
            '<div class="rd-side-card-label">ช่วงข้อมูล</div>'
            f'<div class="rd-side-card-value">{fmt.thai_date(data_min)} – '
            f'{fmt.thai_date(data_max)}</div></div>',
            unsafe_allow_html=True)

        label = f"{fmt.thai_date(start)} – {fmt.thai_date(end)} · {(end - start).days + 1} วัน"
        return page, start, end, channels or all_channels, categories, label


def main() -> None:
    ui.inject_css()
    if not auth.login_gate():      # ตั้ง APP_PASSWORD ไว้เมื่อไร หน้านี้จะขวางก่อนทุกครั้ง
        return
    ensure_data_exists()
    auto_refresh_if_stale()

    full = load_data()
    token = metrics.frame_token(full)       # กุญแจ cache ราคาถูก แทนการแฮชทั้งตาราง
    page, start, end, channels, categories, label = sidebar(full)

    if st.session_state.get("_bootstrap_error"):
        st.warning(f"สร้างข้อมูลตัวอย่างไม่สำเร็จ: {st.session_state['_bootstrap_error']}")

    if st.session_state.get("_auto_error"):
        st.warning(f"อัปเดตข้อมูลอัตโนมัติไม่สำเร็จ: {st.session_state['_auto_error']} "
                   "— ตัวเลขที่เห็นคือข้อมูลรอบล่าสุดที่สำเร็จ")

    if full.empty:
        ui.page_title("ยังไม่มีข้อมูล", "เริ่มด้วยการนำเข้าไฟล์ยอดขาย")
        ui.note('วางไฟล์ไว้ในโฟลเดอร์ <b>data/raw</b> แล้วสั่ง <code>python scripts/run_etl.py</code> '
                'หรือกดปุ่มอัปโหลดไฟล์ด้านล่าง · อยากลองเล่นก่อนให้สั่ง '
                '<code>python scripts/generate_demo_data.py</code> เพื่อสร้างข้อมูลตัวอย่าง')
        data_sources.render(full)
        return

    target = PAGES[page]
    if target in WHOLE_SHOP_PAGES:
        channels, categories = [], []
    # กรองช่องทาง/หมวดก่อน แล้วค่อยตัดช่วงวัน การเทียบย้อนหลังจะได้ใช้ตัวกรองชุดเดียวกัน
    entity = metrics.filter_entities(full, channels, categories)
    scoped = metrics.filter_period(entity, start, end)

    if target == "overview":
        overview.render(scoped, entity, label)
    elif target == "products":
        products.render(scoped, label, load_stock(full, token), full)
    elif target == "timing":
        timing.render(scoped, label)
    elif target == "monthly":
        monthly.render(scoped, entity, label)
    elif target == "forecast":
        forecast_view.render(full, SETTINGS.forecast_horizon_days)
    else:
        data_sources.render(full)


if __name__ == "__main__":
    main()
