"""หน้าข้อมูล — ตัวเลขมาจากไหน อัปเดตล่าสุดเมื่อไร และเชื่อได้แค่ไหน"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import streamlit as st

from .. import etl, fmt, storage, ui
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
        fresh_note = pd.to_datetime(info["finished_at"]).strftime("%d/%m/%Y %H:%M น.")
    else:
        fresh, fresh_note = "ยังไม่เคย", "กดปุ่มอัปเดตด้านล่าง"

    ui.kpi_row([
        ui.Kpi("อัปเดตล่าสุด", fresh, note=fresh_note, accent=True),
        ui.Kpi("ข้อมูลในระบบ", f"{len(full):,} แถว", note="หลังทำความสะอาดแล้ว"),
        ui.Kpi("แหล่งข้อมูล",
               f'{full["channel"].nunique() if not full.empty else 0} / {MAX_SOURCES}',
               note=", ".join(CHANNEL_LABELS.get(c, c) for c in sorted(full["channel"].unique()))
               if not full.empty else "—"),
        ui.Kpi("ฐานข้อมูล", "PostgreSQL" if SETTINGS.using_postgres else "SQLite",
               note="ย้ายได้โดยตั้งค่า DATABASE_URL"),
    ])

    ui.section("อัปเดตข้อมูล")
    left, right = st.columns([1, 2], gap="large")
    with left:
        if st.button("อัปเดตตอนนี้", type="primary", use_container_width=True):
            with st.spinner("กำลังอ่านไฟล์และทำความสะอาด..."):
                try:
                    report = etl.run()
                    st.cache_data.clear()
                except Exception as exc:  # noqa: BLE001
                    st.error(f"อัปเดตไม่สำเร็จ: {exc}")
                else:
                    if report.status == "empty":
                        st.warning(report.message)
                    else:
                        st.success(f"อ่านได้ {report.rows_in:,} แถว เพิ่มใหม่ {report.rows_new:,} แถว")
                        st.rerun()
    with right:
        ui.note(f'ระบบตรวจและอัปเดตให้เองทุก <b>{SETTINGS.refresh_every_hours} ชั่วโมง</b> '
                'เมื่อมีคนเปิดแดชบอร์ด และตั้งเวลาแบบไม่ต้องมีคนเปิดได้ด้วย '
                '(ดูวิธีใน docs/deploy-streamlit-cloud.md)')

    uploaded = st.file_uploader(
        "เพิ่มไฟล์ใหม่ — ลากมาวางได้ รองรับ .csv และ .xlsx จาก POS, Shopee, Lazada และ Excel",
        type=["csv", "xlsx", "xls"], accept_multiple_files=True)
    if uploaded:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        for file in uploaded:
            Path(RAW_DIR / file.name).write_bytes(file.getbuffer())
        st.success(f"บันทึกแล้ว {len(uploaded)} ไฟล์ — กด “อัปเดตตอนนี้” เพื่อรวมเข้าระบบ")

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
        with ui.card():
            st.dataframe(pd.DataFrame({
                "แหล่งข้อมูล": [CHANNEL_LABELS.get(c, c) for c in g["channel"]],
                "จำนวนแถว": g["แถว"].map(lambda v: f"{v:,}"),
                "ยอดขายรวม": g["ยอด"].map(fmt.baht),
                "ตั้งแต่": [fmt.thai_date(d) for d in g["แรก"]],
                "ถึง": [fmt.thai_date(d) for d in g["ล่าสุด"]],
            }), use_container_width=True, hide_index=True)

    with st.expander("ไฟล์ที่ระบบอ่านอยู่"):
        files = etl.discover_files()
        if files:
            st.dataframe(pd.DataFrame({
                "ไฟล์": [f.name for f in files],
                "ขนาด": [f"{f.stat().st_size/1_048_576:.2f} MB" for f in files],
                "แก้ไขล่าสุด": [dt.datetime.fromtimestamp(f.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
                                for f in files],
            }), use_container_width=True, hide_index=True)
        else:
            st.info("ยังไม่มีไฟล์ในโฟลเดอร์ data/raw")
        st.caption(f"โฟลเดอร์ {RAW_DIR}")

    with st.expander("สิ่งที่ทำความสะอาดในรอบล่าสุด"):
        log = storage.clean_log()
        show = log[log["rule"] != "รวมเข้าระบบ"] if not log.empty else log
        if log.empty or show.empty:
            st.info("รอบล่าสุดไม่พบข้อมูลที่ต้องแก้")
        else:
            st.dataframe(pd.DataFrame({
                "แหล่งข้อมูล": [CHANNEL_LABELS.get(s, s) for s in show["source"]],
                "กฎที่ทำงาน": show["rule"],
                "จำนวนแถว": show["rows"].map(lambda v: f"{v:,}"),
            }), use_container_width=True, hide_index=True,
                height=min(38 * (len(show) + 1) + 3, 520))

    with st.expander("ประวัติการอัปเดต"):
        hist = storage.run_history(15)
        if hist.empty:
            st.info("ยังไม่มีประวัติ")
        else:
            st.dataframe(pd.DataFrame({
                "รอบที่": hist["run_id"],
                "เวลาเริ่ม": pd.to_datetime(hist["started_at"]).dt.strftime("%d/%m/%Y %H:%M"),
                "แถวที่อ่านได้": hist["rows_in"].map(lambda v: f"{v:,}" if pd.notna(v) else "—"),
                "แถวใหม่": hist["rows_new"].map(lambda v: f"{int(v):,}" if pd.notna(v) else "—"),
                "ผล": hist["status"].map(lambda s: STATUS_TH.get(s, s)),
            }), use_container_width=True, hide_index=True)
