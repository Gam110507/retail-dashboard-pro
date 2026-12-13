"""สร้างไฟล์ข้อมูลตัวอย่าง 3 แหล่ง สำหรับชุดสาธิต (POS + Shopee + Lazada)

ไฟล์ที่ได้ "ไม่สะอาด" โดยตั้งใจ — มีแถวว่าง บิลซ้ำ รายการยกเลิก วันที่ พ.ศ.
ชื่อสินค้าสะกดต่างกัน และราคาที่ติดสัญลักษณ์เงิน เพื่อให้เห็นว่าขั้นตอนทำความสะอาดทำงานจริง

    python scripts/generate_demo_data.py --years 2 --seed 7
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from retaildash.config import RAW_DIR  # noqa: E402

# สินค้า: (รหัส, ชื่อ, หมวด, ราคา, ความนิยมพื้นฐาน, ช่องทางที่ขายดี)
PRODUCTS = [
    ("SKU-1001", "กาแฟคั่วบด อาราบิก้า 250 ก.", "เครื่องดื่ม", 185, 1.00, "all"),
    ("SKU-1002", "ชาไทยผงสำเร็จรูป 400 ก.", "เครื่องดื่ม", 125, 0.72, "all"),
    ("SKU-1003", "น้ำผึ้งดอกลำไย 500 มล.", "ของฝาก", 320, 0.46, "online"),
    ("SKU-1004", "ข้าวหอมมะลิ 5 กก.", "ของแห้ง", 265, 0.88, "pos"),
    ("SKU-1005", "น้ำมันมะพร้าวสกัดเย็น 250 มล.", "สุขภาพ", 240, 0.38, "online"),
    ("SKU-1006", "ขนมปังโฮลวีต", "เบเกอรี่", 55, 1.25, "pos"),
    ("SKU-1007", "นมสดพาสเจอร์ไรส์ 1 ลิตร", "เครื่องดื่ม", 68, 1.40, "pos"),
    ("SKU-1008", "เซ็ตของขวัญกาแฟ+แก้ว", "ของฝาก", 690, 0.22, "online"),
    ("SKU-1009", "ถุงผ้าลดโลกร้อน", "ของใช้", 120, 0.30, "online"),
    ("SKU-1010", "ไข่ไก่เบอร์ 2 (10 ฟอง)", "ของสด", 72, 1.15, "pos"),
    ("SKU-1011", "ผงซักฟอกสูตรเข้มข้น 2 กก.", "ของใช้", 149, 0.55, "all"),
    ("SKU-1012", "ทิชชู่เปียกเด็ก (แพ็ก 3)", "ของใช้", 99, 0.62, "online"),
    ("SKU-1013", "กล้วยตากอบน้ำผึ้ง 200 ก.", "ของฝาก", 89, 0.58, "all"),
    ("SKU-1014", "ซอสพริกศรีราชา 570 ก.", "เครื่องปรุง", 62, 0.68, "pos"),
    ("SKU-1015", "วิตามินซี 1000 มก. (60 เม็ด)", "สุขภาพ", 420, 0.26, "online"),
    ("SKU-1016", "กาแฟดริปซอง (แพ็ก 10)", "เครื่องดื่ม", 159, 0.64, "online"),
    ("SKU-1017", "ชาเขียวมัทฉะ 100 ก.", "เครื่องดื่ม", 265, 0.28, "online"),
    ("SKU-1018", "โกโก้ผง 200 ก.", "เครื่องดื่ม", 135, 0.34, "all"),
    ("SKU-1019", "น้ำดื่ม 1.5 ลิตร (แพ็ก 6)", "เครื่องดื่ม", 65, 1.05, "pos"),
    ("SKU-1020", "น้ำส้มคั้นสด 1 ลิตร", "เครื่องดื่ม", 95, 0.52, "pos"),
    ("SKU-1021", "ข้าวกล้องหอมมะลิ 2 กก.", "ของแห้ง", 148, 0.44, "all"),
    ("SKU-1022", "เส้นหมี่อบแห้ง 500 ก.", "ของแห้ง", 45, 0.60, "pos"),
    ("SKU-1023", "ถั่วลิสงอบเกลือ 300 ก.", "ของแห้ง", 78, 0.50, "all"),
    ("SKU-1024", "ปลากระป๋องซอสมะเขือเทศ", "ของแห้ง", 25, 0.95, "pos"),
    ("SKU-1025", "บะหมี่กึ่งสำเร็จรูป (แพ็ก 6)", "ของแห้ง", 42, 1.10, "pos"),
    ("SKU-1026", "น้ำปลาแท้ 700 มล.", "เครื่องปรุง", 52, 0.66, "pos"),
    ("SKU-1027", "ซีอิ๊วขาวสูตรดั้งเดิม 700 มล.", "เครื่องปรุง", 48, 0.58, "pos"),
    ("SKU-1028", "น้ำมันรำข้าว 1 ลิตร", "เครื่องปรุง", 115, 0.48, "all"),
    ("SKU-1029", "พริกแกงเขียวหวาน 100 ก.", "เครื่องปรุง", 28, 0.54, "pos"),
    ("SKU-1030", "น้ำจิ้มสุกี้ 300 มล.", "เครื่องปรุง", 45, 0.40, "all"),
    ("SKU-1031", "ครัวซองต์เนยสด", "เบเกอรี่", 45, 0.72, "pos"),
    ("SKU-1032", "เค้กกล้วยหอม", "เบเกอรี่", 65, 0.50, "pos"),
    ("SKU-1033", "คุกกี้เนยสดกล่องของฝาก", "ของฝาก", 185, 0.36, "online"),
    ("SKU-1034", "มะม่วงอบแห้ง 150 ก.", "ของฝาก", 95, 0.44, "online"),
    ("SKU-1035", "ผลไม้รวมอบกรอบ 120 ก.", "ของฝาก", 110, 0.32, "online"),
    ("SKU-1036", "ผักสลัดออร์แกนิก 200 ก.", "ของสด", 55, 0.62, "pos"),
    ("SKU-1037", "อกไก่สดแช่เย็น 500 ก.", "ของสด", 85, 0.70, "pos"),
    ("SKU-1038", "หมูสับอนามัย 500 ก.", "ของสด", 95, 0.78, "pos"),
    ("SKU-1039", "โยเกิร์ตรสธรรมชาติ (แพ็ก 4)", "ของสด", 72, 0.56, "pos"),
    ("SKU-1040", "น้ำยาล้างจานมะนาว 800 มล.", "ของใช้", 59, 0.64, "all"),
    ("SKU-1041", "กระดาษชำระ (แพ็ก 12)", "ของใช้", 179, 0.52, "all"),
    ("SKU-1042", "สบู่เหลวอาบน้ำ 450 มล.", "ของใช้", 125, 0.46, "online"),
    ("SKU-1043", "ยาสีฟันสมุนไพร 160 ก.", "ของใช้", 79, 0.50, "all"),
    ("SKU-1044", "คอลลาเจนผงชงดื่ม 100 ก.", "สุขภาพ", 590, 0.18, "online"),
    ("SKU-1045", "น้ำมันปลา 1000 มก. (90 เม็ด)", "สุขภาพ", 480, 0.20, "online"),
]

CHANNEL_WEIGHT = {"pos": 0.46, "shopee": 0.33, "lazada": 0.21}


def seasonal_multiplier(d: dt.date, channel: str) -> float:
    """ตัวคูณตามฤดูกาล: วันในสัปดาห์ + วันเงินเดือนออก + เทศกาล + แคมเปญเลขเบิ้ล"""
    m = 1.0
    dow = d.weekday()
    if channel == "pos":
        m *= [0.88, 0.86, 0.92, 0.98, 1.18, 1.42, 1.30][dow]      # ศุกร์-อาทิตย์คนเข้าร้านเยอะ
    else:
        m *= [1.12, 1.08, 1.02, 1.00, 1.05, 0.92, 0.88][dow]      # ออนไลน์สั่งวันธรรมดา

    if d.day in (1, 2, 25, 26, 27, 28):                            # เงินเดือนออก
        m *= 1.22
    if d.month == 4 and 11 <= d.day <= 16:                         # สงกรานต์
        m *= 1.55 if channel == "pos" else 0.75
    if d.month == 12 and d.day >= 20:                              # ปีใหม่
        m *= 1.70
    if d.month == 1 and d.day <= 3:
        m *= 1.25
    if channel != "pos" and d.day == d.month and d.month in (9, 10, 11, 12):   # 9.9 / 10.10 / 11.11 / 12.12
        m *= 3.40
    if channel != "pos" and d.day == 15:                           # แคมเปญกลางเดือน
        m *= 1.45
    return m


def build_orders(start: dt.date, end: dt.date, rng: np.random.Generator) -> pd.DataFrame:
    days = pd.date_range(start, end, freq="D")
    rows: list[dict] = []
    order_seq = 0

    for i, ts in enumerate(days):
        d = ts.date()
        growth = 1.0 + 0.18 * (i / 365.0)                          # โต ~18% ต่อปี
        for channel, cw in CHANNEL_WEIGHT.items():
            day_mult = seasonal_multiplier(d, channel) * growth * cw
            for pid, name, cat, price, pop, pref in PRODUCTS:
                fit = 1.0
                if pref == "pos":
                    fit = 1.5 if channel == "pos" else 0.5
                elif pref == "online":
                    fit = 0.45 if channel == "pos" else 1.5
                lam = 1.15 * pop * day_mult * fit
                lines = rng.poisson(lam)
                if lines <= 0:
                    continue
                for _ in range(int(lines)):
                    order_seq += 1
                    qty = int(1 + rng.poisson(0.6))
                    disc = 0.0
                    if rng.random() < (0.28 if channel != "pos" else 0.10):
                        disc = round(price * qty * rng.choice([0.05, 0.10, 0.15]), 2)
                    # หน้าร้านเปิด 9:00–21:00 เท่านั้น · ออนไลน์สั่งดึกได้แต่เบาลงตามจริง
                    if channel == "pos":
                        hour = int(np.clip(rng.normal(14.5, 2.8), 9, 20))
                    else:
                        hour = int(np.clip(rng.normal(19.5, 3.2), 8, 23))
                    rows.append({
                        "order_id": f"{channel[:2].upper()}{d:%y%m%d}-{order_seq:06d}",
                        "order_date": dt.datetime.combine(d, dt.time(hour, int(rng.integers(0, 60)))),
                        "channel": channel,
                        "product_id": pid,
                        "product_name": name,
                        "category": cat,
                        "qty": qty,
                        "unit_price": float(price),
                        "discount": disc,
                        "customer_id": f"C{int(rng.integers(1, 2600)):05d}",
                        "status": "completed",
                    })
    return pd.DataFrame(rows)


def dirty(df: pd.DataFrame, rng: np.random.Generator, how: dict) -> pd.DataFrame:
    """ใส่ความสกปรกแบบที่เจอจริงในไฟล์ของร้านค้า"""
    out = df.copy()

    n_cancel = int(len(out) * how.get("cancel", 0.0))
    if n_cancel:
        idx = rng.choice(out.index, n_cancel, replace=False)
        out.loc[idx, "status"] = rng.choice(how["cancel_labels"], n_cancel)

    n_dup = int(len(out) * how.get("dup", 0.0))
    if n_dup:
        out = pd.concat([out, out.loc[rng.choice(out.index, n_dup, replace=False)]], ignore_index=True)

    n_blank = how.get("blank_rows", 0)
    if n_blank:
        out = pd.concat([out, pd.DataFrame([{c: None for c in out.columns}] * n_blank)], ignore_index=True)

    n_badqty = int(len(out) * how.get("bad_qty", 0.0))
    if n_badqty:
        idx = rng.choice(out.index, n_badqty, replace=False)
        out.loc[idx, "qty"] = rng.choice(["", "0", "-1", "สองชิ้น"], n_badqty)

    n_alias = int(len(out) * how.get("alias", 0.0))
    if n_alias:
        idx = rng.choice(out.index, n_alias, replace=False)
        suffix = rng.choice([" - โปรโมชั่น", " (ใหม่)", "  "], n_alias)
        out.loc[idx, "product_name"] = out.loc[idx, "product_name"].astype(str).str.replace(
            " ", "  ", regex=False) + suffix

    return out.sample(frac=1.0, random_state=int(rng.integers(0, 10**6))).reset_index(drop=True)


def write_pos(df: pd.DataFrame, rng: np.random.Generator, path: Path) -> None:
    d = dirty(df, rng, {"cancel": 0.021, "cancel_labels": ["void", "cancelled"],
                        "dup": 0.004, "blank_rows": 6, "bad_qty": 0.002})
    out = pd.DataFrame({
        "receipt_no": d["order_id"],
        "datetime": pd.to_datetime(d["order_date"]).dt.strftime("%d/%m/%Y %H:%M"),
        "sku": d["product_id"],
        "item_name": d["product_name"],
        "group": d["category"],
        "qty": d["qty"],
        "price": d["unit_price"],
        "discount": d["discount"],
        "member_id": d["customer_id"],
        "state": d["status"],
    })
    out.to_csv(path, index=False, encoding="cp874", errors="replace")


def write_shopee(df: pd.DataFrame, rng: np.random.Generator, path: Path) -> None:
    d = dirty(df, rng, {"cancel": 0.058, "cancel_labels": ["ยกเลิก", "คืนเงิน", "ตีกลับ"],
                        "dup": 0.006, "blank_rows": 3, "alias": 0.03})
    out = pd.DataFrame({
        "หมายเลขคำสั่งซื้อ": d["order_id"],
        "วันที่ทำการสั่งซื้อ": pd.to_datetime(d["order_date"]).dt.strftime("%Y-%m-%d %H:%M:%S"),
        "เลขอ้างอิง SKU": d["product_id"],
        "ชื่อสินค้า": d["product_name"],
        "หมวดหมู่": d["category"],
        "จำนวน": d["qty"],
        "ราคาขาย": d["unit_price"].map(lambda v: f"฿{v:,.2f}" if pd.notna(v) else ""),
        "ส่วนลดจากผู้ขาย": d["discount"],
        "ชื่อผู้ใช้ (ผู้ซื้อ)": d["customer_id"],
        "สถานะการสั่งซื้อ": d["status"].replace({"completed": "สำเร็จแล้ว"}),
    })
    out.to_csv(path, index=False, encoding="utf-8-sig")


def write_lazada(df: pd.DataFrame, rng: np.random.Generator, path: Path) -> None:
    d = dirty(df, rng, {"cancel": 0.047, "cancel_labels": ["canceled", "returned"],
                        "dup": 0.003, "blank_rows": 2, "alias": 0.02})
    # Lazada ส่งออกวันที่เป็น พ.ศ. บางงวด — ทดสอบตัวแปลงวันที่
    ts = pd.to_datetime(d["order_date"])
    be_year = (ts.dt.year + 543).astype("Int64").astype(str)      # กัน .0 ต่อท้ายจากแถวว่าง
    be = ts.dt.strftime("%d/%m/") + be_year + ts.dt.strftime(" %H:%M")
    ad = ts.dt.strftime("%d/%m/%Y %H:%M")
    use_be = rng.random(len(d)) < 0.35
    out = pd.DataFrame({
        "orderNumber": d["order_id"],
        "createTime": np.where(use_be, be, ad),
        "sellerSku": d["product_id"],
        "itemName": d["product_name"],
        "category": d["category"],
        "quantity": d["qty"],
        "unitPrice": d["unit_price"],
        "sellerDiscountTotal": d["discount"],
        "customerName": d["customer_id"],
        "status": d["status"].replace({"completed": "delivered"}),
    })
    out.to_csv(path, index=False, encoding="utf-8-sig")


def write_stock(orders: pd.DataFrame, rng, path) -> int:
    """สร้างไฟล์ของคงเหลือให้สมจริง — ของส่วนใหญ่พอขายอีก 2 สัปดาห์ขึ้นไป
    แต่มีบางตัวที่ใกล้หมด จะได้เห็นว่าหน้า "สินค้าใกล้หมด" ทำงานจริง
    """
    last = orders["order_date"].max()
    window = orders[orders["order_date"] >= last - pd.Timedelta(days=28)]
    per_day = (window.groupby(["product_id", "product_name"])["qty"].sum() / 28.0)
    rows = []
    for (pid, name), rate in per_day.items():
        cover = rng.choice([3, 6, 9, 16, 24, 32, 45],
                           p=[.07, .08, .10, .25, .22, .18, .10])
        qty = max(0, int(round(rate * cover + rng.normal(0, rate))))
        rows.append({"รหัสสินค้า": pid, "สินค้า": name, "คงเหลือ": qty})
    frame = pd.DataFrame(rows)
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    return len(frame)


def generate(years: float = 2.0, seed: int = 7, end: dt.date | None = None,
             quiet: bool = False) -> int:
    """สร้างไฟล์ข้อมูลตัวอย่าง 3 แหล่งลงใน data/raw แล้วคืนจำนวนออเดอร์ที่สร้าง

    แยกออกมาเป็นฟังก์ชันเพื่อให้แอปเรียกเองได้ตอนเปิดครั้งแรกบน Streamlit Cloud
    ที่ไม่มีไฟล์ข้อมูลติดมากับรีโพ
    """
    rng = np.random.default_rng(seed)
    end = end or dt.date.today()
    start = end - dt.timedelta(days=int(365 * years))

    if not quiet:
        print(f"กำลังสร้างข้อมูล {start} ถึง {end} ...")
    orders = build_orders(start, end, rng)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    write_pos(orders[orders.channel == "pos"], rng, RAW_DIR / "pos_export.csv")
    write_shopee(orders[orders.channel == "shopee"], rng, RAW_DIR / "shopee_orders.csv")
    write_lazada(orders[orders.channel == "lazada"], rng, RAW_DIR / "lazada_orders.csv")
    write_stock(orders, rng, RAW_DIR / "stock_onhand.csv")

    if not quiet:
        for p in sorted(RAW_DIR.glob("*.csv")):
            print(f"  {p.name:22s} {p.stat().st_size/1_048_576:5.2f} MB")
        print(f"รวม {len(orders):,} แถวก่อนใส่ความสกปรก")
    return len(orders)


def main() -> None:
    ap = argparse.ArgumentParser(description="สร้างไฟล์ข้อมูลตัวอย่าง 3 แหล่ง")
    ap.add_argument("--years", type=float, default=2.0, help="ย้อนหลังกี่ปี")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--end", type=str, default=None, help="วันสุดท้าย (YYYY-MM-DD)")
    args = ap.parse_args()
    generate(years=args.years, seed=args.seed,
             end=dt.date.fromisoformat(args.end) if args.end else None)


if __name__ == "__main__":
    main()
