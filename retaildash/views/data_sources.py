"""หน้าข้อมูล — ตัวเลขมาจากไหน อัปเดตล่าสุดเมื่อไร และเชื่อได้แค่ไหน"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import streamlit as st

from .. import branding, demo, drive, etl, fmt, storage, ui
from ..config import CHANNEL_LABELS, MAX_SOURCES, RAW_DIR, SETTINGS
from ..theme import STATUS

STATUS_TH = {"success": "สำเร็จ", "warning": "สำเร็จ มีคำเตือน", "error": "ผิดพลาด",
             "empty": "ไม่พบไฟล์", "running": "กำลังทำงาน"}


def render(full: pd.DataFrame) -> None:
    ui.page_title("ข้อมูล", "ทุกตัวเลขบนแดชบอร์ดมาจากไฟล์เหล่านี้")

    info = storage.last_run()
    if info and info.get("finished_at") is not None:
        age = dt.datetime.now() - pd.to_datetime(info["finished_at"]).to_pydatetime()
        hours = age.total_seconds() / 3600
        fresh = f"{int(hours)} ชม.ที่แล้ว" if hours >= 1 else f"{int(age.total_seconds()/60)} นาทีที่แล้ว"
        ts = pd.to_datetime(info["finished_at"])
        fresh_note = f"{fmt.thai_date(ts)} {ts:%H:%M} น."
    else:
        fresh, fresh_note = "ยังไม่เคย", "กดปุ่มอัปเดตด้านล่าง"

    sources = ", ".join(CHANNEL_LABELS.get(c, c) for c in sorted(full["channel"].unique())) \
        if not full.empty else "—"
    ui.headline(f'ตัวเลขทุกหน้ามาจากยอดขาย <b>{len(full):,} รายการ</b> ของ {sources} '
                f'รวมล่าสุดเมื่อ {fresh}')

    ui.kpi_row([
        ui.Kpi("อัปเดตล่าสุด", fresh, note=fresh_note),
        ui.Kpi("ยอดขายในระบบ", f"{len(full):,} รายการ", note="ผ่านการตรวจและทำความสะอาดแล้ว"),
        ui.Kpi("ร้านที่เชื่อมอยู่",
               f'{full["channel"].nunique() if not full.empty else 0} จาก {MAX_SOURCES}',
               note=sources),
    ])

    ui.section("อัปเดตข้อมูล")
    # เรียงเป็นแนวตั้ง: บอกก่อนว่าจะเกิดอะไร → ช่องอัปโหลด → ชนิดไฟล์ → ปุ่มสั่งเองไว้ท้ายสุด
    if drive.is_configured():
        ui.note('โยนไฟล์ลงโฟลเดอร์ <b>Google Drive</b> ของร้าน ระบบดึงไปอัปเดตให้เองทุก '
                f'<b>{SETTINGS.refresh_every_hours} ชั่วโมง</b> '
                'หรืออัปโหลดไฟล์ด้านล่างก็<b>อัปเดตทันที</b>')
    else:
        ui.note('อัปโหลดไฟล์ด้านล่าง ระบบ<b>รวมเข้าระบบให้ทันที</b> ไม่ต้องกดปุ่มเพิ่ม')

    ui.spacer(8)
    uploaded = st.file_uploader(
        "เพิ่มไฟล์ยอดขายใหม่ หรือไฟล์ของคงเหลือ",
        type=["csv", "xlsx", "xls"], accept_multiple_files=True)
    ui.caption("รองรับ .csv และ .xlsx จากหน้าร้าน Shopee Lazada และ Excel · "
               "ไฟล์สต๊อกตั้งชื่อให้มีคำว่า stock หรือ คงเหลือ")
    if uploaded:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        for file in uploaded:
            Path(RAW_DIR / file.name).write_bytes(file.getbuffer())
        # อัปโหลดแล้วรวมเข้าระบบให้เลย ร้านไม่ต้องกดปุ่มอีกขั้น
        _run_update(f"กำลังรวม {len(uploaded)} ไฟล์เข้าระบบ...")

    ui.spacer(8)
    if st.button("อัปเดตตอนนี้", type="secondary"):
        _run_update("กำลังดึงไฟล์และทำความสะอาด...")
    if st.session_state.get("_last_update_msg"):
        st.success(st.session_state.pop("_last_update_msg"))
    if not drive.is_configured():
        ui.caption("อยากให้อัปเดตเองโดยไม่ต้องเปิดแอป ต่อโฟลเดอร์ Google Drive เพิ่มได้ "
                   "มีคู่มือทีละขั้นให้แล้ว")

    _drive_status()

    _shop_identity()
    _demo_tools()

    ui.section("ตรวจคุณภาพข้อมูล")
    checks = etl.quality_checks(full)
    passed = sum(1 for c in checks if c["ผ่าน"])
    st.markdown(ui.pill(f"ผ่าน {passed} จาก {len(checks)} ข้อ",
                        "good" if passed == len(checks) else "warning"),
                unsafe_allow_html=True)
    ui.spacer(8)
    quality = pd.DataFrame({
        "ผล": ["ผ่าน" if c["ผ่าน"] else "ไม่ผ่าน" for c in checks],
        "ด่านตรวจ": [c["ด่านตรวจ"] for c in checks],
        "รายละเอียด": [c["รายละเอียด"] for c in checks],
    })
    with ui.card():
        st.dataframe(
            quality.style.map(
                lambda v: f"color: {STATUS['good' if v == 'ผ่าน' else 'critical']}; font-weight: 600",
                subset=["ผล"]),
            use_container_width=True, hide_index=True, height=35 * (len(checks) + 1) + 3)
        ui.caption("ถ้าข้อไหนไม่ผ่าน แดชบอร์ดจะขึ้นคำเตือนแทนที่จะแสดงตัวเลขผิด")

    if not full.empty:
        ui.section("ข้อมูลแต่ละแหล่ง")
        g = (full.groupby("channel")
                 .agg(แถว=("revenue", "size"), ยอด=("revenue", "sum"),
                      แรก=("order_date", "min"), ล่าสุด=("order_date", "max"))
                 .reset_index())
        source_table = pd.DataFrame({
            "ร้าน": [CHANNEL_LABELS.get(c, c) for c in g["channel"]],
            "จำนวนรายการ": g["แถว"].map(lambda v: f"{v:,}"),
            "ยอดขายรวม": g["ยอด"].map(fmt.baht),
            "ตั้งแต่": [fmt.thai_date(d) for d in g["แรก"]],
            "ถึง": [fmt.thai_date(d) for d in g["ล่าสุด"]],
        })
        st.dataframe(ui.style_numbers(source_table, right_cols=["จำนวนรายการ", "ยอดขายรวม"]),
                     use_container_width=True, hide_index=True)

    with st.expander("ไฟล์ที่ระบบอ่านอยู่"):
        files = etl.discover_files()
        if files:
            st.dataframe(pd.DataFrame({
                "ไฟล์": [f.name for f in files],
                "ขนาด": [f"{f.stat().st_size/1_048_576:.2f} MB" for f in files],
                "แก้ไขล่าสุด": [
                    f"{fmt.thai_date(dt.datetime.fromtimestamp(f.stat().st_mtime))} "
                    f"{dt.datetime.fromtimestamp(f.stat().st_mtime):%H:%M} น."
                    for f in files],
            }), use_container_width=True, hide_index=True)
        else:
            st.info("ยังไม่มีไฟล์ — อัปโหลดไฟล์ยอดขายด้านบนได้เลย")

    with st.expander("สิ่งที่ทำความสะอาดในรอบล่าสุด"):
        log = storage.clean_log()
        show = log[log["rule"] != "รวมเข้าระบบ"] if not log.empty else log
        if log.empty or show.empty:
            st.info("รอบล่าสุดไม่พบข้อมูลที่ต้องแก้")
        else:
            st.dataframe(pd.DataFrame({
                "ร้าน": [CHANNEL_LABELS.get(s, s) for s in show["source"]],
                "สิ่งที่แก้ให้": show["rule"],
                "จำนวนรายการ": show["rows"].map(lambda v: f"{v:,}"),
            }), use_container_width=True, hide_index=True,
                height=min(38 * (len(show) + 1) + 3, 520))

    with st.expander("รายละเอียดเชิงเทคนิค (สำหรับผู้ดูแลระบบ)"):
        db = "PostgreSQL" if SETTINGS.using_postgres else "SQLite"
        st.markdown(f"""
- ที่เก็บข้อมูล: **{db}** ย้ายได้โดยตั้งค่า `DATABASE_URL`
- โฟลเดอร์ไฟล์ดิบ: `{RAW_DIR}`
- รวมยอดใหม่อัตโนมัติทุก {SETTINGS.refresh_every_hours} ชั่วโมง
- วิธีขึ้นเว็บและตั้งเวลาอัปเดต: `docs/deploy-streamlit-cloud.md`
""")

    with st.expander("ประวัติการอัปเดต"):
        hist = storage.run_history(15)
        if hist.empty:
            st.info("ยังไม่มีประวัติ")
        else:
            st.dataframe(pd.DataFrame({
                "รอบที่": hist["run_id"],
                "เวลาเริ่ม": [f"{fmt.thai_date(t)} {t:%H:%M} น."
                              for t in pd.to_datetime(hist["started_at"])],
                "อ่านได้": hist["rows_in"].map(lambda v: f"{v:,}" if pd.notna(v) else "—"),
                "เพิ่มใหม่": hist["rows_new"].map(lambda v: f"{int(v):,}" if pd.notna(v) else "—"),
                "ผล": hist["status"].map(lambda s: STATUS_TH.get(s, s)),
            }), use_container_width=True, hide_index=True)


def _run_update(spinner: str) -> None:
    """อัปเดตข้อมูลหนึ่งรอบแล้วบอกผลเป็นภาษาร้าน — ใช้ทั้งปุ่มและตอนอัปโหลดไฟล์"""
    with st.spinner(spinner):
        try:
            report = etl.run()
            st.cache_data.clear()
        except Exception as exc:  # noqa: BLE001
            st.error(f"อัปเดตไม่สำเร็จ: {exc}")
            return
    if report.status == "empty":
        st.warning(report.message)
        return
    msg = (f"อ่านไฟล์ได้ {report.rows_in:,} รายการ "
           f"เพิ่มเข้าระบบใหม่ {report.rows_new:,} รายการ")
    if report.stock_rows:
        msg += f" · อัปเดตของคงเหลือ {report.stock_rows:,} รายการ"
    if report.drive.downloaded:
        msg += f" · ดึงจาก Google Drive {len(report.drive.downloaded)} ไฟล์"
    st.session_state["_last_update_msg"] = msg
    st.rerun()


def _drive_status() -> None:
    """สถานะโฟลเดอร์ Google Drive — ไม่ได้ต่อไว้ก็ไม่ต้องขึ้นให้รก"""
    if not drive.is_configured():
        return
    last = drive.last_sync()
    if last:
        ts = pd.to_datetime(last)
        when = f"{fmt.thai_date(ts)} {ts:%H:%M} น."
    else:
        when = "ยังไม่เคยดึง"
    with st.expander("โฟลเดอร์ Google Drive ของร้าน"):
        st.markdown(ui.pill("เชื่อมต่อแล้ว", "good"), unsafe_allow_html=True)
        ui.spacer(8)
        st.caption(f"ดึงไฟล์ล่าสุดเมื่อ {when} · "
                   "วางไฟล์ที่ export จาก Shopee / Lazada / POS หรือไฟล์สต๊อก "
                   "ลงในโฟลเดอร์ได้เลย ระบบจะดึงไฟล์ใหม่และไฟล์ที่แก้ไขไปอัปเดตให้เอง "
                   "ไฟล์เดิมจะไม่ถูกนับซ้ำ")
        if st.button("ดึงจาก Google Drive ตอนนี้"):
            with st.spinner("กำลังดึงไฟล์จาก Google Drive..."):
                result = drive.sync()
            if result.error:
                st.error(f"ดึงไม่สำเร็จ: {result.error}")
            else:
                st.success(f"เจอ {result.found} ไฟล์ · ดึงใหม่ {len(result.downloaded)} ไฟล์")
            if result.downloaded:
                _run_update("กำลังรวมไฟล์ใหม่เข้าระบบ...")


def _shop_identity() -> None:
    """ให้ร้านใส่โลโก้และชื่อร้านของตัวเองได้ — เก็บในฐานข้อมูล จึงไม่หายตอนแอปรีสตาร์ต"""
    with st.expander("โลโก้และชื่อร้าน"):
        st.caption("โลโก้กับชื่อร้านเก็บไว้ในฐานข้อมูล ไม่หายเวลาแอปรีสตาร์ตหรืออัปเดตโค้ด")
        current = ui.shop_logo_src()
        if current:
            st.markdown(f'<img class="rd-logo" src="{current}" alt="โลโก้ร้านตอนนี้">',
                        unsafe_allow_html=True)

        if SETTINGS.shop_name_from_secrets:
            st.caption(f"ชื่อร้านตอนนี้คือ “{ui.shop_name()}” "
                       "ตั้งมาจากค่า SHOP_NAME (หน้า Settings → Secrets ของแอป) "
                       "จึงแก้ที่นี่ไม่ได้")
        else:
            with st.form("shop_name_form"):
                name = st.text_input("ชื่อร้าน", value=ui.shop_name())
                if st.form_submit_button("บันทึกชื่อร้าน") and name.strip():
                    branding.save_name(name)
                    st.cache_data.clear()
                    st.success("เปลี่ยนชื่อร้านแล้ว")
                    st.rerun()

        if SETTINGS.shop_logo_url:
            st.caption("โลโก้ตอนนี้มาจากลิงก์ SHOP_LOGO_URL ใน Secrets "
                       "ถ้าอยากอัปโหลดไฟล์เอง ให้เอาค่านั้นออกก่อน")
            return

        logo = st.file_uploader("อัปโหลดโลโก้ (ไฟล์ .png .jpg .webp หรือ .svg)",
                                type=["png", "jpg", "jpeg", "webp", "svg"],
                                accept_multiple_files=False, key="logo_upload")
        if logo is not None:
            try:
                branding.save_logo(logo.getbuffer().tobytes(), logo.name)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.cache_data.clear()
                st.success("เปลี่ยนโลโก้แล้ว")
                st.rerun()
        if branding.has_own_logo() and st.button("เอาโลโก้ออก"):
            branding.clear_logo()
            st.cache_data.clear()
            st.rerun()


def _demo_tools() -> None:
    """ปุ่มสร้างข้อมูลตัวอย่างใหม่ — ขึ้นเฉพาะฐานที่ประกาศว่าเป็นข้อมูลตัวอย่าง (DEMO_DATA=1)"""
    if not SETTINGS.demo_data:
        return
    with st.expander("ข้อมูลตัวอย่าง (สำหรับลิงก์โชว์ผลงาน)"):
        st.caption("ฐานข้อมูลนี้ตั้งค่า DEMO_DATA ไว้ จึงสร้างข้อมูลตัวอย่างชุดใหม่ทับได้ "
                   "ถ้าเป็นข้อมูลของร้านจริง ให้เอาค่านี้ออกจาก Secrets")
        if st.button("สร้างข้อมูลตัวอย่างใหม่", type="secondary"):
            with st.spinner("กำลังสร้างข้อมูลตัวอย่างชุดใหม่..."):
                try:
                    report = demo.reseed()
                except Exception as exc:  # noqa: BLE001
                    st.error(f"สร้างไม่สำเร็จ: {exc}")
                else:
                    st.cache_data.clear()
                    st.session_state["_last_update_msg"] = (
                        f"สร้างข้อมูลตัวอย่างใหม่แล้ว {report.rows_new:,} รายการ")
                    st.rerun()
