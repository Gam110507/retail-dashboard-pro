"""หน้าแรก — ตอบคำถามเดียว: ช่วงนี้ขายดีไหม

ตัวเลขใหญ่ 4 ตัว กราฟหลัก 1 อัน และสรุป 1 บรรทัด ที่เหลืออยู่หน้าอื่น
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import charts, fmt, metrics, ui


def render(df: pd.DataFrame, full: pd.DataFrame, period_label: str) -> None:
    ui.page_title("ยอดขายตอนนี้", period_label)

    if df.empty:
        st.warning("ไม่มีข้อมูลในช่วงที่เลือก ลองขยายช่วงวันที่หรือเอาตัวกรองออก")
        return

    # เทียบกับช่วงก่อนหน้าที่ยาวเท่ากันพอดี
    span = (df["order_date"].max() - df["order_date"].min()).days + 1
    prev_end = df["order_date"].min() - pd.Timedelta(days=1)
    prev = full[(full["order_date"] >= prev_end - pd.Timedelta(days=span - 1))
                & (full["order_date"] <= prev_end)]
    k = metrics.headline_kpis(df, prev)
    delta = k.get("delta", {})
    mtd = metrics.mtd_compare(full)

    daily = metrics.daily_revenue(df)
    best_day = daily.idxmax()
    _headline(delta.get("revenue"), span, best_day, daily.max())

    _today_cards(metrics.today_vs_yesterday(df))

    ui.section("ช่วงที่เลือก")
    # ทุกแถวบนหน้านี้มีการ์ด 3 ใบเท่ากัน ตัวเลขเทียบเดือนอยู่เป็นบรรทัดสรุปใต้แถว
    ui.kpi_row([
        ui.Kpi("ยอดขาย", fmt.baht(k["revenue"]), delta.get("revenue"), f"เทียบ {span} วันก่อน"),
        ui.Kpi("จำนวนบิล", f'{fmt.num(k["orders"])}', delta.get("orders"), f"เทียบ {span} วันก่อน"),
        ui.Kpi("ยอดเฉลี่ยต่อบิล", fmt.baht(k["basket"]), delta.get("basket"), f"เทียบ {span} วันก่อน"),
    ])
    if mtd and mtd["mom"] is not None:
        ui.spacer(8)    # การ์ดมีเงาแล้ว คำกำกับต้องไม่ชิดขอบล่างการ์ด
        word = "มากกว่า" if mtd["mom"] >= 0 else "น้อยกว่า"
        ui.caption(f'เดือนนี้ {mtd["days_elapsed"]} วันแรก ขายได้{word}เดือนก่อนช่วงเดียวกัน '
                   f'{fmt.pct(abs(mtd["mom"]))}')

    ui.section("ยอดขายรายวัน")
    st.plotly_chart(charts.revenue_line(daily), use_container_width=True,
                    config=charts.PLOTLY_CONFIG)
    ui.caption("เส้นเข้มคือค่าเฉลี่ย 7 วัน")


def _today_cards(today: dict) -> None:
    """ยอดวันล่าสุด เทียบเมื่อวาน — สิ่งแรกที่เจ้าของร้านอยากรู้ตอนเปิดแดชบอร์ด"""
    if not today:
        return
    when = fmt.thai_date(today["date"])
    prev = fmt.thai_date(today["prev_date"])
    if today["partial_day"]:
        clock = f'{today["as_of"]:%H:%M}'
        ui.section(f"ล่าสุด {when} (ถึง {clock} น.)",
                   f"เทียบกับ {prev} ถึงเวลาเดียวกัน จะได้ไม่เอาครึ่งวันไปเทียบทั้งวัน · "
                   "ยอดวันต่อวันขึ้นลงแรงเป็นปกติ ดูแนวโน้มจากกราฟด้านล่างจะชัดกว่า")
        note = f"เทียบ {prev} ถึง {clock} น."
    else:
        ui.section(f"ล่าสุด {when}", f"ยอดทั้งวัน เทียบกับทั้งวันของ {prev} · "
                   "ยอดวันต่อวันขึ้นลงแรงเป็นปกติ ดูแนวโน้มจากกราฟด้านล่างจะชัดกว่า")
        note = f"เทียบ {prev} ทั้งวัน"
    ui.kpi_row([
        # ขึ้นลงรายวันใช้ลูกศรสีเทา สีแดงเก็บไว้ให้เรื่องที่ต้องลงมือทำ เช่น ของใกล้หมด
        ui.Kpi("ยอดขาย", fmt.baht(today["revenue"]), today["delta_revenue"], note,
               quiet_delta=True),
        ui.Kpi("จำนวนบิล", fmt.num(today["orders"]), today["delta_orders"], note,
               quiet_delta=True),
        ui.Kpi("ยอดเฉลี่ยต่อบิล", fmt.baht(today["basket"]), today["delta_basket"], note,
               quiet_delta=True),
    ])


def _headline(delta_revenue: float | None, span: int, best_day, best_value: float) -> None:
    """ข้อสรุปของหน้าเป็นประโยคเดียว อ่านจบรู้เรื่องโดยไม่ต้องดูกราฟ"""
    if delta_revenue is None:
        trend = "ช่วงนี้"
    elif delta_revenue >= 0:
        trend = f"ช่วงนี้ขายดีขึ้น <b>{fmt.pct(delta_revenue)}</b> เทียบ {span} วันก่อนหน้า"
    else:
        trend = f"ช่วงนี้ยอดลดลง <b>{fmt.pct(abs(delta_revenue))}</b> เทียบ {span} วันก่อนหน้า"
    ui.headline(f'{trend} · วันที่ขายดีที่สุดคือ <b>{fmt.thai_date(best_day)}</b> '
                f'({fmt.baht(best_value)})')
