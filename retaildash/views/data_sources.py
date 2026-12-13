"""หน้าข้อมูลและการอัปเดต — ตอบว่าข้อมูลมาจากไหน อัปเดตล่าสุดเมื่อไร และสะอาดแค่ไหน"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import streamlit as st

from .. import etl, fmt, storage, ui
from ..config import CHANNEL_LABELS, MAX_SOURCES, RAW_DIR, SETTINGS


def render(full: pd.DataFrame) -> None:
    ui.page_title("ข้อมูลและการอัปเดต",
                  "ทุกตัวเลขบนแดชบอร์ดมาจากไฟล์เหล่านี้ และอัปเดตตามรอบที่ตั้งไว้")

    info = storage.last_run()

    # ---- สถานะความสดของข้อมูล ----
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if info and info.get("finished_at") is not None:
            age = dt.datetime.now() - pd.to_datetime(info["finished_at"]).to_pydatetime()
            hours = age.total_seconds() / 3600
            text_age = f"{int(hours)} ชม.ที่แล้ว" if hours >= 1 else f"{int(age.total_seconds()/60)} นาทีที่แล้ว"
            ui.kpi("อัปเดตล่าสุด", text_age,
                   foot=pd.to_datetime(info["finished_at"]).strftime("%d/%m/%Y %H:%M น."))
        else:
            ui.kpi("อัปเดตล่าสุด", "ยังไม่เคย", foot="กดปุ่มอัปเดตด้านล่าง")
    with c2:
        ui.kpi("จำนวนแถวในฐานข้อมูล", f"{len(full):,} แถว",
               foot="หลังทำความสะอาดแล้ว")
    with c3:
        n_src = full["channel"].nunique() if not full.empty else 0
        ui.kpi("แหล่งข้อมูลที่เชื่อมอยู่", f"{n_src} / {MAX_SOURCES} แหล่ง",
               foot=", ".join(CHANNEL_LABELS.get(c, c) for c in sorted(full["channel"].unique()))
               if not full.empty else "—")
    with c4:
        ui.kpi("ฐานข้อมูล", "PostgreSQL" if SETTINGS.using_postgres else "SQLite",
               foot="ย้ายไป PostgreSQL ได้โดยตั้งค่า DATABASE_URL")

    # ---- ปุ่มอัปเดตและการตั้งเวลา ----
    ui.spacer(18)
    left, right = st.columns([1, 2], gap="large")
    with left:
        if st.button("อัปเดตข้อมูลตอนนี้", type="primary", use_container_width=True):
            with st.spinner("กำลังอ่านไฟล์ ทำความสะอาด และบันทึกลงฐานข้อมูล..."):
                try:
                    report = etl.run()
                    st.cache_data.clear()
                except Exception as exc:  # noqa: BLE001
                    st.error(f"อัปเดตไม่สำเร็จ: {exc}")
                else:
                    if report.status == "empty":
                        st.warning(report.message)
                    else:
                        st.success(f"อ่านได้ {report.rows_in:,} แถว "
                                   f"เพิ่มใหม่ {report.rows_new:,} แถว")
                        st.rerun()
    with right:
        ui.note(
            f'ระบบตั้งให้ตรวจและอัปเดตข้อมูลเองทุก <b>{SETTINGS.refresh_every_hours} ชั่วโมง</b> '
            'เมื่อมีคนเปิดแดชบอร์ด และยังตั้งเวลาอัตโนมัติแบบไม่ต้องมีคนเปิดได้ด้วย '
            '(GitHub Actions หรือ Task Scheduler) — ดูวิธีในไฟล์ docs/deploy-streamlit-cloud.md'
        )

    # ---- ไฟล์ที่ระบบเห็น ----
    ui.section("ไฟล์ข้อมูลที่ระบบอ่านอยู่", f"โฟลเดอร์ {RAW_DIR}")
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

    uploaded = st.file_uploader(
        "เพิ่มไฟล์ใหม่ (ลากไฟล์มาวางได้) — รองรับ .csv และ .xlsx จาก POS, Shopee, Lazada หรือ Excel ที่คีย์เอง",
        type=["csv", "xlsx", "xls"], accept_multiple_files=True)
    if uploaded:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        for file in uploaded:
            Path(RAW_DIR / file.name).write_bytes(file.getbuffer())
        st.success(f"บันทึกแล้ว {len(uploaded)} ไฟล์ — กดปุ่ม 'อัปเดตข้อมูลตอนนี้' เพื่อรวมเข้าระบบ")

    # ---- ช่วงข้อมูลของแต่ละแหล่ง ----
    if not full.empty:
        ui.section("ช่วงข้อมูลของแต่ละแหล่ง", "")
        g = (full.groupby("channel")
                 .agg(แถว=("revenue", "size"), ยอดขายรวม=("revenue", "sum"),
                      วันแรก=("order_date", "min"), วันล่าสุด=("order_date", "max"))
                 .reset_index())
        st.dataframe(pd.DataFrame({
            "แหล่งข้อมูล": [CHANNEL_LABELS.get(c, c) for c in g["channel"]],
            "จำนวนแถว": g["แถว"].map(lambda v: f"{v:,}"),
            "ยอดขายรวม": g["ยอดขายรวม"].map(fmt.baht),
            "ข้อมูลตั้งแต่": [fmt.thai_date(d) for d in g["วันแรก"]],
            "ถึง": [fmt.thai_date(d) for d in g["วันล่าสุด"]],
        }), use_container_width=True, hide_index=True)

    # ---- ด่านตรวจคุณภาพ ----
    ui.section("ด่านตรวจคุณภาพข้อมูล", "ถ้าข้อไหนไม่ผ่าน ระบบจะขึ้นเตือนแทนที่จะปล่อยตัวเลขผิดขึ้นหน้าจอ")
    checks = etl.quality_checks(full)
    rows = "".join(
        f'<tr><td style="padding:.45rem .8rem">{ui.pill("ผ่าน" if c["ผ่าน"] else "ไม่ผ่าน", "good" if c["ผ่าน"] else "critical")}</td>'
        f'<td style="padding:.45rem .8rem">{c["ด่านตรวจ"]}</td>'
        f'<td style="padding:.45rem .8rem;color:#666">{c["รายละเอียด"]}</td></tr>'
        for c in checks)
    st.markdown(f'<table style="width:100%;border-collapse:collapse">{rows}</table>',
                unsafe_allow_html=True)

    # ---- สิ่งที่ทำความสะอาดไป ----
    ui.section("สิ่งที่ระบบทำความสะอาดให้ในรอบล่าสุด",
               "ทุกแถวที่ถูกตัดออกถูกบันทึกไว้ว่าตัดเพราะกฎข้อไหน จึงตรวจย้อนได้เสมอ")
    log = storage.clean_log()
    if log.empty:
        st.info("ยังไม่มีบันทึกการทำความสะอาด")
    else:
        show = log[log["rule"] != "รวมเข้าระบบ"].copy()
        if show.empty:
            st.success("รอบล่าสุดไม่พบข้อมูลที่ต้องแก้")
        else:
            st.dataframe(pd.DataFrame({
                "แหล่งข้อมูล": [CHANNEL_LABELS.get(s, s) for s in show["source"]],
                "กฎที่ทำงาน": show["rule"],
                "จำนวนแถว": show["rows"].map(lambda v: f"{v:,}"),
            }), use_container_width=True, hide_index=True,
                height=min(38 * (len(show) + 1) + 3, 620))

    # ---- ประวัติการอัปเดต ----
    ui.section("ประวัติการอัปเดตข้อมูล", "")
    hist = storage.run_history(15)
    if hist.empty:
        st.info("ยังไม่มีประวัติ")
    else:
        status_th = {"success": "สำเร็จ", "warning": "สำเร็จ แต่มีคำเตือน",
                     "error": "ผิดพลาด", "empty": "ไม่พบไฟล์", "running": "กำลังทำงาน"}
        st.dataframe(pd.DataFrame({
            "รอบที่": hist["run_id"],
            "เวลาเริ่ม": pd.to_datetime(hist["started_at"]).dt.strftime("%d/%m/%Y %H:%M"),
            "แถวที่อ่านได้": hist["rows_in"].map(lambda v: f"{v:,}" if pd.notna(v) else "—"),
            "แถวใหม่": hist["rows_new"].map(lambda v: f"{int(v):,}" if pd.notna(v) else "—"),
            "ผล": hist["status"].map(lambda s: status_th.get(s, s)),
        }), use_container_width=True, hide_index=True)
