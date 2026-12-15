"""หน้าข้อมูล — ตัวเลขมาจากไหน อัปเดตล่าสุดเมื่อไร และเชื่อได้แค่ไหน"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import streamlit as st

from .. import auth, branding, demo, drive, etl, fmt, stock as stock_mod, storage, ui
from ..config import CHANNEL_LABELS, RAW_DIR, SETTINGS
from ..theme import STATUS

STATUS_TH = {"success": "สำเร็จ", "warning": "สำเร็จ มีคำเตือน", "error": "ผิดพลาด",
             "empty": "ไม่พบไฟล์", "running": "กำลังทำงาน"}


def render(full: pd.DataFrame) -> None:
    ui.page_title("ข้อมูล")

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
        ui.Kpi("ยอดขายในระบบ", f"{len(full):,} รายการ",
               note="ตรวจแล้ว ไม่มีรายการซ้ำหรือผิด"),
        ui.Kpi("ช่องทางที่เชื่อมแล้ว",
               f'{full["channel"].nunique() if not full.empty else 0} ช่องทาง', note=sources),
    ])

    if st.session_state.get("_last_update_msg"):
        st.success(st.session_state.pop("_last_update_msg"))

    ui.section("เพิ่มไฟล์")
    if drive.is_configured():
        ui.note('โยนไฟล์ลงโฟลเดอร์ <b>Google Drive</b> ของร้าน ระบบดึงไปอัปเดตให้เองทุก '
                f'<b>{SETTINGS.refresh_every_hours} ชั่วโมง</b> '
                'หรือวางไฟล์ตรงนี้ก็<b>อัปเดตทันที</b>')
    else:
        ui.note('วางไฟล์แล้ว<b>ตัวเลขอัปเดตทันที</b> · อยากให้อัปเดตเองทุกวันโดยไม่ต้องเปิดแอป '
                'ต่อกับ Google Drive ได้')

    ui.spacer(6)
    sales_col, stock_col = st.columns(2, gap="large")
    with sales_col:
        sales_files = st.file_uploader(
            "ไฟล์ยอดขาย", type=["csv", "xlsx", "xls"], accept_multiple_files=True,
            key="sales_upload")
        ui.caption("ไฟล์ที่ดาวน์โหลดจาก Shopee · Lazada · เครื่องขายหน้าร้าน หรือ Excel")
        ui.spacer(14)   # บนมือถือสองช่องนี้ตกลงมาเรียงกัน ต้องมีระยะคั่น
    with stock_col:
        stock_files = st.file_uploader(
            "ไฟล์ของคงเหลือ", type=["csv", "xlsx", "xls"], accept_multiple_files=True,
            key="stock_upload")
        ui.caption("ไฟล์สต๊อก มีคอลัมน์ รหัสสินค้า · สินค้า · คงเหลือ")

    if sales_files or stock_files:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        count = 0
        for file in sales_files or []:
            Path(RAW_DIR / file.name).write_bytes(file.getbuffer())
            count += 1
        for file in stock_files or []:
            # เติมคำว่า stock ให้ชื่อไฟล์เอง ร้านจะได้ไม่ต้องตั้งชื่อไฟล์เอง
            name = file.name if stock_mod.is_stock_file(file.name) else f"stock_{file.name}"
            Path(RAW_DIR / name).write_bytes(file.getbuffer())
            count += 1
        _run_update(f"กำลังรวม {count} ไฟล์เข้าระบบ...")

    ui.spacer(10)
    if st.button("รวมยอดใหม่ตอนนี้", type="secondary"):
        _run_update("กำลังดึงไฟล์และรวมเข้าระบบ...")
    ui.caption("อ่านไฟล์ที่ส่งเข้ามาแล้วทั้งหมดอีกรอบ "
               "(รวมไฟล์ในโฟลเดอร์ Google Drive ถ้าต่อไว้) แล้วรวมยอดใหม่")

    _drive_status()

    # 3) เว้นระยะก่อนกล่องโลโก้ ไม่ให้ไปติดกับคำอธิบายไฟล์สต๊อกด้านบน
    ui.spacer(26)
    _shop_identity()
    _demo_tools()

    ui.section("ความถูกต้องของข้อมูล")
    checks = etl.quality_checks(full)
    passed = sum(1 for c in checks if c["ผ่าน"])
    all_ok = passed == len(checks)
    st.markdown(ui.pill("ข้อมูลครบ ตรวจผ่านแล้ว" if all_ok
                        else f"มี {len(checks) - passed} เรื่องที่ต้องดู",
                        "good" if all_ok else "warning"), unsafe_allow_html=True)
    ui.spacer(8)
    with st.expander("ดูผลตรวจทีละข้อ"):
        quality = pd.DataFrame({
            "ผล": ["ผ่าน" if c["ผ่าน"] else "ไม่ผ่าน" for c in checks],
            "สิ่งที่ตรวจ": [c["ด่านตรวจ"] for c in checks],
            "รายละเอียด": [c["รายละเอียด"] for c in checks],
        })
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
        # วันกับเดือนติดกันเสมอ จอแคบตัดได้แค่ก่อนปี ไม่แตกเป็นสามบรรทัด
        def day(d) -> str:
            return fmt.thai_date(d).replace(" ", "\u00a0", 1)

        source_table = pd.DataFrame({
            "ร้าน": [CHANNEL_LABELS.get(c, c) for c in g["channel"]],
            "จำนวนรายการ": g["แถว"].map(lambda v: f"{v:,}"),
            "ยอดขายรวม": g["ยอด"].map(fmt.baht),
            "ตั้งแต่": [day(d) for d in g["แรก"]],
            "ถึง": [day(d) for d in g["ล่าสุด"]],
        })
        ui.table(source_table, right_cols=["จำนวนรายการ", "ยอดขายรวม"],
                 wrap_cols=["ตั้งแต่", "ถึง"])

    with st.expander("รายละเอียดสำหรับผู้ดูแลระบบ"):
        t_files, t_clean, t_hist, t_tech = st.tabs(
            ["ไฟล์ที่ระบบอ่านอยู่", "สิ่งที่ทำความสะอาด", "ประวัติการอัปเดต", "ค่าติดตั้งระบบ"])
        with t_files:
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

        with t_clean:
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

        with t_tech:
            db = "PostgreSQL" if SETTINGS.using_postgres else "SQLite"
            st.markdown(f"""
- ที่เก็บข้อมูล: **{db}** ย้ายได้โดยตั้งค่า `DATABASE_URL`
- โฟลเดอร์ไฟล์ดิบ: `{RAW_DIR}`
- รวมยอดใหม่อัตโนมัติทุก {SETTINGS.refresh_every_hours} ชั่วโมง
- วิธีขึ้นเว็บและตั้งเวลาอัปเดต: `docs/deploy-streamlit-cloud.md`
""")

        with t_hist:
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
    """โลโก้และชื่อร้านอยู่ในกล่องเดียวกัน เรียงบนลงล่าง ปุ่มบันทึกอยู่ใต้ช่องกรอก

    เรียงเป็นแถวบนลงล่างแทนสองคอลัมน์ ความสูงสองฝั่งจึงไม่ลักลั่น และกล่องมีกรอบ
    ของตัวเอง จะได้เห็นว่าเนื้อหาทั้งหมดอยู่ในหัวข้อเดียวกัน
    """
    with st.expander("โลโก้และชื่อร้าน"):
        with st.container(key="rd_shop_box", border=True):
            locked_name = SETTINGS.shop_name_from_secrets
            locked_logo = bool(SETTINGS.shop_logo_url)
            has_logo = branding.has_own_logo()

            with st.form("shop_identity_form", border=False):
                st.markdown("**ชื่อร้าน**")
                name = st.text_input("ชื่อร้าน", value=ui.shop_name(),
                                     disabled=locked_name, label_visibility="collapsed")
                ui.caption("ชื่อร้านนี้ตั้งไว้ตอนติดตั้ง จึงแก้ที่นี่ไม่ได้" if locked_name
                           else "ชื่อนี้จะขึ้นที่เมนูข้างและบนแท็บเบราว์เซอร์")

                ui.spacer(18)
                st.markdown("**โลโก้ร้าน**")
                current = ui.shop_logo_src()
                if locked_logo:
                    logo, removed = None, False
                    if current:
                        st.markdown(
                            f'<img class="rd-logo" src="{current}" alt="โลโก้ร้านตอนนี้">',
                            unsafe_allow_html=True)
                    ui.caption("โลโก้ตอนนี้มาจากลิงก์ที่ตั้งไว้ตอนติดตั้ง "
                               "ถ้าอยากเปลี่ยนเป็นไฟล์ ให้เอาลิงก์นั้นออกก่อน")
                else:
                    # รูปตัวอย่างชิดกับช่องเลือกไฟล์ ให้อ่านเป็นก้อนเดียวกัน
                    # ยังไม่มีโลโก้ก็ไม่ต้องเว้นช่องรูปไว้ ช่องเลือกไฟล์จะได้เริ่มตรงขอบ
                    # รูป · ช่องเลือกไฟล์ · ปุ่มเอาออก อยู่แถวเดียวกัน อ่านเป็นชุดเดียว
                    # บนมือถือ Streamlit จะวางซ้อนลงมาให้เอง
                    removed = False
                    # สัดส่วนคอลัมน์ให้รูปแคบ ช่องเลือกไฟล์พอดีเนื้อหา แล้วปุ่มตามมาติด ๆ
                    if current:
                        pic, picker, rm_col, _rest = st.columns([1, 6, 2, 4], gap="small")
                    else:
                        # ยังไม่มีโลโก้ก็ไม่เว้นช่องรูปไว้ ช่องเลือกไฟล์เริ่มตรงขอบเลย
                        pic = None
                        picker, rm_col, _rest = st.columns([6, 2, 4], gap="small")
                    if pic is not None:
                        with pic:
                            st.markdown(
                                f'<img class="rd-logo" src="{current}" alt="โลโก้ร้านตอนนี้">',
                                unsafe_allow_html=True)
                    with picker:
                        with st.container(key="rd_logo_upload"):
                            logo = st.file_uploader(
                                "เลือกรูปใหม่", type=["png", "jpg", "jpeg", "webp"],
                                accept_multiple_files=False, key="logo_upload",
                                label_visibility="collapsed")
                    with rm_col:
                        if current and has_logo:
                            ui.spacer(10)   # ให้ปุ่มอยู่กลางความสูงของช่องเลือกไฟล์
                            removed = st.form_submit_button("เอาโลโก้ออก")
                    ui.caption("ไม่ใส่โลโก้ก็ได้ เมนูข้างจะใช้ชื่อร้านแทน")

                ui.spacer(16)
                saved = st.form_submit_button(
                    "บันทึก", type="primary", disabled=locked_name and locked_logo)

            if not locked_logo and has_logo and removed:
                branding.clear_logo()
                st.cache_data.clear()
                st.rerun()
            if saved:
                _save_identity(logo, name, locked_name)


def _save_identity(logo, name: str, locked_name: bool) -> None:
    """บันทึกโลโก้และชื่อร้านในครั้งเดียว — ปุ่มเดียวคุมทั้งสองอย่าง"""
    changed = []
    if logo is not None:
        try:
            branding.save_logo(logo.getbuffer().tobytes(), logo.name)
        except ValueError as exc:
            st.error(str(exc))
            return
        changed.append("โลโก้")
    if not locked_name and name.strip() and name.strip() != ui.shop_name():
        branding.save_name(name)
        changed.append("ชื่อร้าน")
    if not changed:
        st.info("ยังไม่มีอะไรเปลี่ยน")
        return
    st.cache_data.clear()
    st.success("บันทึก" + "และ".join(changed) + "แล้ว")
    st.rerun()


def _demo_tools() -> None:
    """ปุ่มสร้างข้อมูลตัวอย่างใหม่

    เห็นเฉพาะเจ้าของร้านที่ใส่รหัสผ่านเข้ามาเท่านั้น คนที่ได้ลิงก์ไปเฉย ๆ จะไม่เห็นกล่องนี้
    และถ้าไม่ได้ตั้งรหัสผ่านไว้ ก็ไม่แสดงให้ใครเลย
    """
    if not SETTINGS.demo_data or not auth.is_owner():
        return
    with st.expander("ข้อมูลตัวอย่าง"):
        st.caption("ข้อมูลในระบบตอนนี้เป็นข้อมูลตัวอย่างสำหรับทดลองใช้ "
                   "กดปุ่มด้านล่างเพื่อสร้างชุดใหม่ทับของเดิมได้")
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
