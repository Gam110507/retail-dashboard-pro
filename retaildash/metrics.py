"""คำนวณตัวเลขที่ร้านใช้ตัดสินใจ — ทุกฟังก์ชันรับ DataFrame สคีมากลาง แล้วคืน DataFrame/ตัวเลข

แยกจากส่วนแสดงผลทั้งหมด จึงทดสอบได้ตรง ๆ และเอาไปใช้ซ้ำในรายงานอื่นได้
"""

from __future__ import annotations

import pandas as pd


# ---------------------------------------------------------------- พื้นฐาน

def filter_entities(df: pd.DataFrame, channels: list[str] | None = None,
                    categories: list[str] | None = None) -> pd.DataFrame:
    """กรองเฉพาะช่องทางและหมวด ไม่ตัดช่วงวัน

    แยกออกมาเพื่อให้การเทียบย้อนหลัง (ช่วงก่อนหน้า เดือนก่อน ปีก่อน) ใช้ตัวกรองชุดเดียวกับ
    ตัวเลขที่เห็นอยู่ ไม่งั้นจะเอา "ทั้งร้านเมื่อก่อน" ไปเทียบกับ "บางช่องทางตอนนี้" ซึ่งผิด
    """
    out = df
    if channels:
        out = out[out["channel"].isin(channels)]
    if categories:
        out = out[out["category"].isin(categories)]
    return out


def filter_period(df: pd.DataFrame, start, end, channels: list[str] | None = None,
                  categories: list[str] | None = None) -> pd.DataFrame:
    start_ts = pd.Timestamp(start).normalize()
    end_ts = pd.Timestamp(end).normalize() + pd.Timedelta(days=1)   # รวมบิลช่วงเย็นของวันสุดท้ายด้วย
    out = df[(df["order_date"] >= start_ts) & (df["order_date"] < end_ts)]
    return filter_entities(out, channels, categories)


def daily_revenue(df: pd.DataFrame) -> pd.Series:
    """ยอดขายรายวัน เติมวันที่ไม่มีการขายด้วย 0 เพื่อให้กราฟและโมเดลเห็นช่องว่างจริง"""
    if df.empty:
        return pd.Series(dtype=float)
    s = df.groupby(df["order_date"].dt.normalize())["revenue"].sum().sort_index()
    full = pd.date_range(s.index.min(), s.index.max(), freq="D")
    return s.reindex(full, fill_value=0.0)


def headline_kpis(df: pd.DataFrame, prev: pd.DataFrame | None = None) -> dict:
    """ตัวเลขสรุป 4 ตัวบนสุด พร้อมเปอร์เซ็นต์เทียบกับช่วงก่อนหน้าที่ยาวเท่ากัน"""
    def pack(frame: pd.DataFrame) -> dict:
        if frame.empty:
            return {"revenue": 0.0, "orders": 0, "units": 0.0, "basket": 0.0}
        orders = frame["order_id"].nunique()
        revenue = float(frame["revenue"].sum())
        return {
            "revenue": revenue,
            "orders": int(orders),
            "units": float(frame["qty"].sum()),
            "basket": revenue / orders if orders else 0.0,
        }

    now = pack(df)
    if prev is None or prev.empty:
        return {**now, "delta": {}}
    before = pack(prev)
    delta = {
        k: ((now[k] - before[k]) / before[k]) if before[k] else None
        for k in ("revenue", "orders", "units", "basket")
    }
    return {**now, "delta": delta, "prev": before}


# ---------------------------------------------------------------- สินค้า

def top_products(df: pd.DataFrame, n: int = 10, by: str = "revenue") -> pd.DataFrame:
    """สินค้าขายดี พร้อมส่วนแบ่งยอดขายและส่วนแบ่งสะสม (ใช้ดูกฎ 80/20)"""
    if df.empty:
        return pd.DataFrame(columns=["product_name", "revenue", "qty", "orders", "share", "cum_share"])
    g = (df.groupby(["product_id", "product_name"])
           .agg(revenue=("revenue", "sum"), qty=("qty", "sum"), orders=("order_id", "nunique"))
           .reset_index()
           .sort_values(by, ascending=False))
    total = g["revenue"].sum()
    g["share"] = g["revenue"] / total if total else 0.0
    g["cum_share"] = g["share"].cumsum()
    return g.head(n).reset_index(drop=True)


def product_trend(df: pd.DataFrame, product_ids: list[str], freq: str = "W") -> pd.DataFrame:
    sub = df[df["product_id"].isin(product_ids)]
    if sub.empty:
        return pd.DataFrame()
    return (sub.set_index("order_date")
               .groupby([pd.Grouper(freq=freq), "product_name"])["revenue"].sum()
               .reset_index())


def category_mix(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["category", "revenue", "share"])
    g = df.groupby("category")["revenue"].sum().sort_values(ascending=False).reset_index()
    g["share"] = g["revenue"] / g["revenue"].sum()
    return g


def rising_falling(df: pd.DataFrame, days: int = 28, min_revenue: float = 3000) -> pd.DataFrame:
    """เทียบยอดสินค้าแต่ละตัว N วันล่าสุด กับ N วันก่อนหน้า — ใช้บอกว่าตัวไหนกำลังมา/กำลังตก"""
    if df.empty:
        return pd.DataFrame()
    end = df["order_date"].max().normalize()
    cur_start = end - pd.Timedelta(days=days - 1)
    prev_start = cur_start - pd.Timedelta(days=days)

    cur = df[df["order_date"] >= cur_start].groupby("product_name")["revenue"].sum()
    prev = df[(df["order_date"] >= prev_start) & (df["order_date"] < cur_start)] \
        .groupby("product_name")["revenue"].sum()

    out = pd.concat([prev.rename("ก่อนหน้า"), cur.rename("ล่าสุด")], axis=1).fillna(0.0)
    out = out[(out["ก่อนหน้า"] + out["ล่าสุด"]) >= min_revenue]
    out["เปลี่ยนแปลง"] = out["ล่าสุด"] - out["ก่อนหน้า"]
    out["เปลี่ยนแปลง %"] = out.apply(
        lambda r: (r["ล่าสุด"] - r["ก่อนหน้า"]) / r["ก่อนหน้า"] if r["ก่อนหน้า"] else None, axis=1)
    return out.sort_values("เปลี่ยนแปลง %", ascending=False).reset_index()


# ---------------------------------------------------------------- เวลา

def by_weekday(df: pd.DataFrame) -> pd.DataFrame:
    """ยอดขายเฉลี่ยต่อวันของแต่ละวันในสัปดาห์ (เฉลี่ย ไม่ใช่ผลรวม จึงไม่ลำเอียงตามจำนวนวัน)"""
    if df.empty:
        return pd.DataFrame(columns=["dow", "revenue_avg", "orders_avg"])
    daily = (df.groupby(df["order_date"].dt.normalize())
               .agg(revenue=("revenue", "sum"), orders=("order_id", "nunique")))
    daily["dow"] = daily.index.weekday
    g = daily.groupby("dow").agg(revenue_avg=("revenue", "mean"),
                                 orders_avg=("orders", "mean")).reset_index()
    return g.sort_values("dow")


def by_month(df: pd.DataFrame) -> pd.DataFrame:
    """ยอดรายเดือน พร้อมเปอร์เซ็นต์เทียบเดือนก่อน (MoM) และเดือนเดียวกันปีก่อน (YoY)

    เดือนสุดท้ายที่ยังไม่จบจะถูกเทียบแบบ "วันเท่ากัน" กับเดือนก่อนและปีก่อน
    ถ้าเอายอดครึ่งเดือนไปเทียบเดือนเต็ม จะขึ้นว่ายอดตกฮวบทุกเดือนทั้งที่ยอดอาจกำลังขึ้น
    คอลัมน์ `partial` บอกว่าแถวนั้นเป็นเดือนที่ยังไม่จบ
    """
    if df.empty:
        return pd.DataFrame(columns=["month", "revenue", "mom", "yoy", "partial"])
    g = (df.groupby(df["order_date"].dt.to_period("M"))["revenue"].sum()
           .rename("revenue").reset_index())
    g.columns = ["month", "revenue"]
    g["mom"] = g["revenue"].pct_change()
    g["yoy"] = g["revenue"].pct_change(12)
    g["partial"] = False

    mtd = mtd_compare(df)
    if mtd and mtd.get("is_partial") and len(g):
        last = len(g) - 1
        g.loc[last, "partial"] = True
        g.loc[last, "mom"] = mtd["mom"]      # เทียบเฉพาะจำนวนวันที่ผ่านมาแล้วของทั้งสองเดือน
        g.loc[last, "yoy"] = mtd["yoy"]
    return g


def hour_weekday_heat(df: pd.DataFrame) -> pd.DataFrame:
    """ตารางความร้อน ชั่วโมง x วันในสัปดาห์ — ใช้จัดกะพนักงานและเวลายิงแอด"""
    if df.empty:
        return pd.DataFrame()
    tmp = df.copy()
    tmp["dow"] = tmp["order_date"].dt.weekday
    tmp["hour"] = tmp["order_date"].dt.hour
    return tmp.pivot_table(index="dow", columns="hour", values="revenue", aggfunc="sum").fillna(0.0)


def channel_split(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["channel", "revenue", "orders", "share"])
    g = (df.groupby("channel")
           .agg(revenue=("revenue", "sum"), orders=("order_id", "nunique"))
           .reset_index().sort_values("revenue", ascending=False))
    g["share"] = g["revenue"] / g["revenue"].sum()
    return g


def best_day_summary(df: pd.DataFrame) -> dict:
    """สรุปเป็นประโยคพร้อมใช้: วันไหนขายดีสุด ดีกว่าวันที่แย่สุดกี่เปอร์เซ็นต์"""
    g = by_weekday(df)
    if g.empty:
        return {}
    best = g.loc[g["revenue_avg"].idxmax()]
    worst = g.loc[g["revenue_avg"].idxmin()]
    return {
        "best_dow": int(best["dow"]),
        "best_avg": float(best["revenue_avg"]),
        "worst_dow": int(worst["dow"]),
        "worst_avg": float(worst["revenue_avg"]),
        "gap": float(best["revenue_avg"] / worst["revenue_avg"] - 1) if worst["revenue_avg"] else None,
    }


def today_vs_yesterday(df: pd.DataFrame) -> dict:
    """ยอดของวันล่าสุดในข้อมูล เทียบกับเมื่อวาน **ถึงเวลาเดียวกัน**

    "วันนี้" คือวันล่าสุดที่มีข้อมูล ไม่ใช่วันที่ตามนาฬิกาเสมอไป (ข้อมูลตัวอย่าง หรือไฟล์ที่ยัง
    ไม่ได้อัปเดตวันนี้) จึงคืน `is_today` มาด้วย ให้หน้าจอเขียนกำกับได้ตรงความจริง

    วันที่ยังไม่จบจะดูยอดตกเสมอถ้าเอาไปเทียบทั้งวันของเมื่อวาน ฟังก์ชันนี้จึงตัดเมื่อวาน
    ที่เวลาเดียวกันก่อนเทียบ — หลักเดียวกับ `mtd_compare` ที่ตัดวันให้เท่ากันก่อนเทียบเดือน
    """
    if df.empty:
        return {}
    as_of = df["order_date"].max()
    day = as_of.normalize()
    prev_day = day - pd.Timedelta(days=1)
    prev_as_of = as_of - pd.Timedelta(days=1)

    def pack(start: pd.Timestamp, end: pd.Timestamp) -> tuple[float, int, float]:
        frame = df[(df["order_date"] >= start) & (df["order_date"] <= end)]
        revenue = float(frame["revenue"].sum())
        orders = int(frame["order_id"].nunique())
        return revenue, orders, (revenue / orders if orders else 0.0)

    revenue, orders, basket = pack(day, as_of)
    prev_revenue, prev_orders, prev_basket = pack(prev_day, prev_as_of)
    has_prev = bool(df["order_date"].min().normalize() <= prev_day)

    def change(now: float, before: float) -> float | None:
        if not has_prev or not before:
            return None
        return (now - before) / before

    return {
        "date": day,
        "as_of": as_of,
        # ยังไม่จบวัน = บิลสุดท้ายยังไม่ถึงช่วงปิดร้าน จึงต้องบอกคนอ่านว่าเทียบถึงกี่โมง
        "partial_day": bool(as_of.hour < 21),
        "is_today": bool(day == pd.Timestamp.today().normalize()),
        "revenue": revenue,
        "orders": orders,
        "basket": basket,
        "prev_date": prev_day,
        "prev_revenue": prev_revenue,
        "prev_orders": prev_orders,
        "prev_basket": prev_basket,
        "delta_revenue": change(revenue, prev_revenue),
        "delta_orders": change(orders, prev_orders),
        "delta_basket": change(basket, prev_basket),
    }


def mtd_compare(df: pd.DataFrame) -> dict:
    """เทียบเดือนปัจจุบัน "เฉพาะวันที่ผ่านมาแล้ว" กับช่วงวันเดียวกันของเดือนก่อนและปีก่อน

    เดือนที่ยังไม่จบจะดูยอดตกเสมอถ้าเอาไปเทียบทั้งเดือน ฟังก์ชันนี้จึงตัดให้เท่ากันก่อนเทียบ
    """
    if df.empty:
        return {}
    last = df["order_date"].max().normalize()
    day_cut = last.day
    cur_start = last.replace(day=1)

    def window_sum(anchor_start: pd.Timestamp) -> float:
        end = anchor_start + pd.Timedelta(days=day_cut)     # ขอบบนแบบไม่รวม จึงนับครบทั้งวันสุดท้าย
        mask = (df["order_date"] >= anchor_start) & (df["order_date"] < end)
        return float(df.loc[mask, "revenue"].sum())

    prev_month_start = (cur_start - pd.Timedelta(days=1)).replace(day=1)
    prev_year_start = cur_start.replace(year=cur_start.year - 1)

    cur = window_sum(cur_start)
    prev_m = window_sum(prev_month_start)
    prev_y = window_sum(prev_year_start)
    month_end_day = (cur_start + pd.offsets.MonthEnd(1)).day

    return {
        "as_of": last,
        "days_elapsed": day_cut,
        "days_in_month": int(month_end_day),
        "mtd": cur,
        "prev_month_same_days": prev_m,
        "prev_year_same_days": prev_y,
        "mom": (cur - prev_m) / prev_m if prev_m else None,
        "yoy": (cur - prev_y) / prev_y if prev_y else None,
        "is_partial": day_cut < month_end_day,
    }


# ---------------------------------------------------------------- ของคงเหลือ

LOW_STOCK_COLUMNS = ["product_id", "product_name", "qty_on_hand", "per_day",
                     "days_left", "reorder_qty"]


def low_stock(sales: pd.DataFrame, stock: pd.DataFrame, days: int = 28,
              cover_days: int = 10, limit: int | None = None) -> pd.DataFrame:
    """สินค้าที่ของจะหมดก่อนครบ `cover_days` วัน เรียงจากเหลือน้อยที่สุด

    ขายเฉลี่ยวันละกี่ชิ้น คิดจาก `days` วันล่าสุดของข้อมูล (ไม่ใช่ปฏิทินจริง เพื่อให้
    ข้อมูลตัวอย่างและข้อมูลที่อัปเดตไม่ทันใช้ได้เหมือนกัน)
    สินค้าที่ไม่ขายเลยในช่วงนั้นไม่ขึ้นเตือน เพราะของค้างไม่ใช่ของใกล้หมด
    """
    empty = pd.DataFrame(columns=LOW_STOCK_COLUMNS)
    if sales is None or sales.empty or stock is None or stock.empty:
        return empty

    last = sales["order_date"].max().normalize()
    window = sales[sales["order_date"] >= last - pd.Timedelta(days=days - 1)]
    if window.empty:
        return empty

    sold = (window.groupby("product_id")
                  .agg(qty=("qty", "sum"), product_name=("product_name", "last"))
                  .reset_index())
    sold["per_day"] = sold["qty"] / float(days)

    merged = stock.merge(sold[["product_id", "per_day", "product_name"]],
                         on="product_id", how="inner", suffixes=("", "_sales"))
    merged["product_name"] = merged["product_name"].where(
        merged["product_name"].astype(str).str.strip() != "",
        merged["product_name_sales"])
    merged = merged[merged["per_day"] > 0]
    if merged.empty:
        return empty

    merged["days_left"] = merged["qty_on_hand"] / merged["per_day"]
    merged["reorder_qty"] = (merged["per_day"] * cover_days - merged["qty_on_hand"]).clip(lower=0)
    out = (merged[merged["days_left"] < cover_days]
           .sort_values("days_left")[LOW_STOCK_COLUMNS]
           .reset_index(drop=True))
    return out.head(limit) if limit else out
