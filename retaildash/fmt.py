"""ฟังก์ชันจัดรูปแบบตัวเลขและวันที่เป็นภาษาไทย"""

from __future__ import annotations

import datetime as dt
import math

TH_MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
             "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
TH_MONTHS_FULL = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
                  "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]
TH_DOW = ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์"]
TH_DOW_SHORT = ["จ.", "อ.", "พ.", "พฤ.", "ศ.", "ส.", "อา."]


def baht(value: float, decimals: int = 0) -> str:
    """1234567 -> '฿1,234,567'"""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    return f"฿{value:,.{decimals}f}"


def baht_short(value: float) -> str:
    """ย่อหน่วยสำหรับการ์ด: 1,250,000 -> '฿1.25 ล้าน'"""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    av = abs(value)
    if av >= 1_000_000:
        return f"฿{value/1_000_000:,.2f} ล้าน"
    if av >= 100_000:
        return f"฿{value/1_000:,.0f}K"
    return f"฿{value:,.0f}"


def num(value: float, decimals: int = 0) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    return f"{value:,.{decimals}f}"


def pct(value: float, decimals: int = 1, sign: bool = False) -> str:
    """0.1234 -> '12.3%'"""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    s = f"{value*100:+.{decimals}f}%" if sign else f"{value*100:.{decimals}f}%"
    return s


def thai_date(d, short: bool = True) -> str:
    """2026-03-07 -> '7 มี.ค. 69' (พ.ศ.)"""
    if d is None:
        return "—"
    if isinstance(d, str):
        d = dt.date.fromisoformat(d[:10])
    if hasattr(d, "date") and not isinstance(d, dt.date):
        d = d.date()
    months = TH_MONTHS if short else TH_MONTHS_FULL
    year = d.year + 543
    return f"{d.day} {months[d.month-1]} {year % 100 if short else year}"


def thai_month(period) -> str:
    """Period('2026-03') -> 'มี.ค. 69'"""
    y, m = int(str(period)[:4]), int(str(period)[5:7])
    return f"{TH_MONTHS[m-1]} {(y+543) % 100}"


def thai_dow(idx: int, short: bool = False) -> str:
    return (TH_DOW_SHORT if short else TH_DOW)[int(idx)]
