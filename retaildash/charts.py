"""กราฟทุกใบของแดชบอร์ด — ใช้จานสีและเลย์เอาต์กลางจาก theme.py

หลักที่ยึดทุกใบ
  * แกน y แกนเดียวเสมอ (ไม่ใช้สองแกนซ้าย-ขวา ซึ่งอ่านผิดได้ง่าย)
  * เส้นกริดบาง สีแกนเป็นสีรอง ตัวเลขไม่แปะทุกจุด
  * มี tooltip ภาษาไทยทุกใบ และมีคำอธิบายซีรีส์เมื่อมีมากกว่า 1 เส้น
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from . import fmt
from .theme import ACCENT, CHANNEL_COLORS, INK, NEUTRALS, PLOTLY_CONFIG, SEQUENTIAL, SERIES, plotly_layout

__all__ = ["PLOTLY_CONFIG", "revenue_line", "channel_bars", "month_bars", "weekday_bars",
           "top_product_bars", "pareto_line", "heatmap", "forecast_chart", "backtest_chart",
           "factor_bars", "category_bars", "error_bars", "weekday_by_channel"]

_HOVER_BAHT = "%{customdata}<extra></extra>"

#: กราฟแท่งแนวนอนทุกใบใช้คอลัมน์ชื่อกว้างเท่ากัน แท่งจึงเริ่มตรงแนวเดียวกันทุกหน้า
LABEL_COL_PX = 168
_LABEL_MAX_CHARS = 26


def _money_axis(fig: go.Figure, axis: str = "y") -> None:
    """แกนเงินหน้าตาเดียวกันทุกกราฟ — เขียนเต็มจำนวน ไม่ใช้ 15k"""
    opts = dict(tickprefix="฿", tickformat=",.0f", separatethousands=True)
    (fig.update_yaxes if axis == "y" else fig.update_xaxes)(**opts)


def _short(labels) -> list[str]:
    """ชื่อยาวเกินคอลัมน์ป้ายให้ตัดท้ายเป็น … ไม่งั้นป้ายกินที่จนแท่งเหลือนิดเดียว"""
    out = []
    for lab in labels:
        text = str(lab)
        out.append(text if len(text) <= _LABEL_MAX_CHARS else text[:_LABEL_MAX_CHARS - 1] + "…")
    return out


def _h_bar_layout(fig: go.Figure, height: int) -> None:
    """เลย์เอาต์ร่วมของกราฟแท่งแนวนอน — ขอบซ้ายคงที่ ป้ายท้ายแท่งไม่โดนตัด"""
    fig.update_layout(**plotly_layout(height=height))
    fig.update_layout(margin=dict(l=LABEL_COL_PX, r=16, t=14, b=14))
    fig.update_yaxes(automargin=False, autorange="reversed",
                     tickfont=dict(color=INK["primary"], size=12))
    fig.update_traces(cliponaxis=False, textposition="auto",
                      insidetextfont=dict(color="#FFFFFF", size=12),
                      outsidetextfont=dict(color=INK["primary"], size=12))



def _thai_dates(index) -> list[str]:
    return [fmt.thai_date(d) for d in pd.DatetimeIndex(index)]


def _thai_time_axis(fig: go.Figure, index, ticks: int = 7) -> None:
    """เปลี่ยนป้ายแกนวันที่เป็นภาษาไทย (ค่าเริ่มต้นของ Plotly เป็นอังกฤษ)"""
    idx = pd.DatetimeIndex(index)
    if len(idx) == 0:
        return
    step = max(1, len(idx) // max(ticks - 1, 1))
    vals = list(idx[::step])
    if idx[-1] not in vals:
        vals.append(idx[-1])
    fig.update_xaxes(tickmode="array", tickvals=vals,
                     ticktext=[fmt.thai_date(v) for v in vals])


def revenue_line(daily: pd.Series, ma_window: int = 7) -> go.Figure:
    """ยอดขายรายวัน + เส้นค่าเฉลี่ยเคลื่อนที่ ให้เห็นแนวโน้มโดยไม่ต้องเพ่งจุดรายวัน"""
    ma = daily.rolling(ma_window, min_periods=1).mean()
    dates = _thai_dates(daily.index)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=daily.index, y=daily.to_numpy(), name="ยอดรายวัน", mode="lines",
        line=dict(color=NEUTRALS[2], width=1.6), fill="tozeroy",
        fillcolor="rgba(142,147,166,0.22)",
        customdata=[f"{d}<br>ยอดขาย {fmt.baht(v)}" for d, v in zip(dates, daily)],
        hovertemplate=_HOVER_BAHT,
    ))
    fig.add_trace(go.Scatter(
        x=ma.index, y=ma.to_numpy(), name=f"เฉลี่ย {ma_window} วัน", mode="lines",
        line=dict(color=ACCENT, width=2.8, shape="spline", smoothing=0.5),
        customdata=[f"{d}<br>เฉลี่ย {ma_window} วัน {fmt.baht(v)}" for d, v in zip(dates, ma)],
        hovertemplate=_HOVER_BAHT,
    ))
    fig.update_layout(**plotly_layout(height=330, legend=True, hovermode="closest"))
    _money_axis(fig)
    _thai_time_axis(fig, daily.index, ticks=5)
    return fig


def channel_bars(split: pd.DataFrame, labels: dict[str, str]) -> go.Figure:
    """สัดส่วนยอดขายแต่ละช่องทาง — แท่งแนวนอน เรียงจากมากไปน้อย"""
    names = [labels.get(c, c) for c in split["channel"]]
    fig = go.Figure(go.Bar(
        x=split["revenue"], y=_short(names), orientation="h",
        marker=dict(color=[CHANNEL_COLORS.get(c, NEUTRALS[-1]) for c in split["channel"]],
                    line=dict(color=INK["surface"], width=2)),
        text=[fmt.baht(v) for v in split["revenue"]],
        textposition="outside", textfont=dict(color=INK["primary"], size=12),
        customdata=[f"{n}<br>ยอดขาย {fmt.baht(v)}<br>บิล {fmt.num(o)} ใบ"
                    for n, v, o in zip(names, split["revenue"], split["orders"])],
        hovertemplate=_HOVER_BAHT,
    ))
    _h_bar_layout(fig, height=58 * max(len(split), 2) + 40)
    fig.update_xaxes(visible=False, range=[0, split["revenue"].max() * 1.12 if len(split) else 1])
    return fig


def month_bars(monthly: pd.DataFrame, narrow: bool = False) -> go.Figure:
    """ยอดรายเดือน พร้อมเปอร์เซ็นต์เทียบเดือนก่อนบนแท่ง

    narrow=True สำหรับจอแคบ แท่งแคบกว่าตัวเลข จึงตั้งตัวเลขขึ้นแทนการย่อจนอ่านไม่ออก

    เดือนที่ยังไม่จบจะถูกทำให้จาง และเปอร์เซ็นต์ของเดือนนั้นคือการเทียบ "วันเท่ากัน"
    ไม่ใช่ครึ่งเดือนเทียบเดือนเต็ม ซึ่งจะขึ้นว่ายอดตกฮวบทั้งที่ยอดกำลังขึ้น
    """
    labels = [fmt.thai_month(p) for p in monthly["month"]]
    # จางไว้ทั้งเดือนที่ยังไม่จบ และเดือนแรกที่ข้อมูลไม่ครบเดือน — ทั้งสองแบบเทียบตรง ๆ ไม่ได้
    col = "incomplete" if "incomplete" in monthly else "partial"
    partial = list(monthly[col]) if col in monthly else [False] * len(monthly)
    colors = ["#BFD8CE" if part else ACCENT for part in partial]

    texts, hover = [], []
    for lab, rev, mom, part in zip(labels, monthly["revenue"], monthly["mom"], partial):
        texts.append(fmt.pct(mom, sign=True) if pd.notna(mom) else "")
        line = f"{lab}<br>ยอดขาย {fmt.baht(rev)}"
        if pd.notna(mom):
            line += f"<br>เทียบเดือนก่อน {fmt.pct(mom, sign=True)}"
        if part:
            line += "<br><i>เดือนนี้ยังไม่ครบเดือน</i>"
        hover.append(line)

    fig = go.Figure(go.Bar(
        x=labels, y=monthly["revenue"],
        marker=dict(color=colors, line=dict(color=INK["page"], width=2)),
        text=texts, textposition="outside", textfont=dict(color=INK["secondary"], size=12),
        cliponaxis=False, customdata=hover, hovertemplate=_HOVER_BAHT,
    ))
    fig.update_layout(**plotly_layout(height=320))
    _money_axis(fig)
    headroom = 1.36 if narrow else 1.22      # ตัวเลขแนวตั้งต้องการที่เหนือแท่งมากกว่า
    fig.update_yaxes(range=[0, float(monthly["revenue"].max()) * headroom if len(monthly) else 1])
    if narrow:
        fig.update_traces(textangle=-90, constraintext="none")
    # ไม่ล็อกมุมป้าย จอแคบ Plotly จะเอียงให้เอง ป้ายเดือนจึงไม่ทับกันบนมือถือ
    fig.update_xaxes(tickfont=dict(size=12, color=INK["primary"]),
                     range=[-0.7, len(labels) - 0.3] if len(labels) else None)
    return fig


#: ชื่อวันแบบสั้น ใช้ตอนกราฟแคบ เพื่อไม่ต้องเอียงป้าย
_DOW_SHORT = {"จันทร์": "จ", "อังคาร": "อ", "พุธ": "พ", "พฤหัสบดี": "พฤ",
              "ศุกร์": "ศ", "เสาร์": "ส", "อาทิตย์": "อา"}


def _clear_winner(values: pd.Series, margin: float = 0.01) -> int | None:
    """คืนดัชนีของค่าที่ชนะจริง — ถ้าชนะที่สองไม่ถึง 1% ถือว่าพอ ๆ กัน จึงไม่เน้นสีใคร

    เน้นสีทั้งที่ต่างกันไม่ถึง 1% ทำให้คนอ่านเชื่อว่าวันนั้นดีกว่าชัดเจน ซึ่งไม่จริง
    """
    if len(values) < 2:
        return int(values.idxmax()) if len(values) else None
    ordered = values.sort_values(ascending=False)
    top, second = float(ordered.iloc[0]), float(ordered.iloc[1])
    if second <= 0 or (top - second) / second < margin:
        return None
    return int(ordered.index[0])


def weekday_bars(wd: pd.DataFrame, show_values: bool = True,
                 y_max: float | None = None, short_labels: bool = False) -> go.Figure:
    """ยอดเฉลี่ยต่อวันของแต่ละวันในสัปดาห์ — วันที่ดีที่สุดถูกเน้นสี"""
    full_labels = [fmt.thai_dow(d) for d in wd["dow"]]
    labels = [_DOW_SHORT.get(l, l) for l in full_labels] if short_labels else full_labels
    colors = [ACCENT if i == _clear_winner(wd["revenue_avg"]) else NEUTRALS[1] for i in wd.index]
    fig = go.Figure(go.Bar(
        x=labels, y=wd["revenue_avg"],
        marker=dict(color=colors, line=dict(color=INK["surface"], width=2)),
        text=[fmt.baht(v) for v in wd["revenue_avg"]] if show_values else None,
        textposition="outside", textfont=dict(color=INK["secondary"], size=11),
        customdata=[f"วัน{l}<br>เฉลี่ย {fmt.baht(v)} ต่อวัน<br>บิลเฉลี่ย {fmt.num(o,1)} ใบ"
                    for l, v, o in zip(full_labels, wd["revenue_avg"], wd["orders_avg"])],
        hovertemplate=_HOVER_BAHT,
    ))
    fig.update_layout(**plotly_layout(height=320 if show_values else 260))
    top = float(y_max if y_max is not None else wd["revenue_avg"].max())
    _money_axis(fig)
    fig.update_yaxes(range=[0, top * 1.2])
    fig.update_xaxes(tickangle=0, tickfont=dict(size=11 if short_labels else 12,
                                                color=INK["primary"]))
    return fig


def weekday_by_channel(per_channel: dict, labels: dict[str, str]) -> go.Figure:
    """วันในสัปดาห์ของทุกช่องทางในกราฟเดียว — แท่งเรียงข้างกัน แกน y ร่วมกันโดยปริยาย

    ดีกว่ากราฟย่อยหลายใบ เพราะเทียบข้ามช่องทางได้ในสายตาเดียว และบนมือถือไม่ต้องเลื่อนสามจอ
    """
    fig = go.Figure()
    for ch, wd in per_channel.items():
        names = [fmt.thai_dow(d) for d in wd["dow"]]
        fig.add_trace(go.Bar(
            x=names, y=wd["revenue_avg"], name=labels.get(ch, ch),
            marker=dict(color=CHANNEL_COLORS.get(ch, NEUTRALS[-1]),
                        line=dict(color=INK["surface"], width=2)),
            customdata=[f"{labels.get(ch, ch)} · วัน{n}<br>เฉลี่ย {fmt.baht(v)} ต่อวัน"
                        for n, v in zip(names, wd["revenue_avg"])],
            hovertemplate=_HOVER_BAHT,
        ))
    fig.update_layout(**plotly_layout(height=340, legend=True, barmode="group", bargap=0.28,
                                      bargroupgap=0.08))
    _money_axis(fig)
    fig.update_xaxes(tickangle=0, tickfont=dict(color=INK["primary"]))
    return fig


def top_product_bars(top: pd.DataFrame) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=top["revenue"], y=_short(top["product_name"]), orientation="h",
        marker=dict(color=ACCENT, line=dict(color=INK["surface"], width=2)),
        text=[fmt.baht(v) for v in top["revenue"]],
        textposition="outside", textfont=dict(color=INK["primary"], size=12),
        customdata=[f"{n}<br>ยอดขาย {fmt.baht(v)}<br>ขายได้ {fmt.num(q)} ชิ้น<br>{fmt.num(o)} บิล"
                    for n, v, q, o in zip(top["product_name"], top["revenue"], top["qty"], top["orders"])],
        hovertemplate=_HOVER_BAHT,
    ))
    _h_bar_layout(fig, height=46 * max(len(top), 3) + 40)
    fig.update_xaxes(visible=False, range=[0, top["revenue"].max() * 1.12 if len(top) else 1])
    return fig


def pareto_line(cum: pd.DataFrame, n80: int | None = None) -> go.Figure:
    """ส่วนแบ่งสะสมของสินค้าทั้งร้าน — ตอบว่า "สินค้ากี่ตัวแรกทำยอดได้ 80%" เป็นกราฟของตัวเอง"""
    x = list(range(1, len(cum) + 1))
    fig = go.Figure(go.Scatter(
        x=x, y=cum["cum_share"] * 100, mode="lines+markers" if len(cum) <= 20 else "lines",
        line=dict(color=ACCENT, width=2.4),
        marker=dict(size=7, color=ACCENT, line=dict(color=INK["surface"], width=1.5)),
        customdata=[f"{n}<br>สินค้า {i} ตัวแรกรวมกัน {fmt.pct(c)} ของยอดขาย"
                    for i, n, c in zip(x, cum["product_name"], cum["cum_share"])],
        hovertemplate=_HOVER_BAHT, name="ส่วนแบ่งสะสม",
    ))
    fig.add_hline(y=80, line=dict(color=INK["secondary"], width=1, dash="dot"),
                  annotation_text="80% ของยอดขาย", annotation_position="bottom left",
                  annotation_font=dict(size=11, color=INK["secondary"]))
    if n80 and n80 <= len(cum):
        fig.add_vline(x=n80, line=dict(color=INK["secondary"], width=1.5, dash="dash"),
                      annotation_text=f"สินค้า {n80} ตัวแรก", annotation_position="top right",
                      annotation_font=dict(size=11, color=INK["secondary"]))
    fig.update_layout(**plotly_layout(height=300))
    fig.update_yaxes(ticksuffix="%", range=[0, 105])
    fig.update_xaxes(title_text="จำนวนสินค้า (เรียงจากขายดีที่สุด)",
                     title_font=dict(size=12, color=INK["secondary"]),
                     dtick=max(1, len(cum) // 9))
    return fig


def category_bars(mix: pd.DataFrame) -> go.Figure:
    """ยอดขายตามหมวด — แท่งแนวนอนเรียงมากไปน้อย ชื่อหมวดภาษาไทยจึงอ่านได้ตรง ๆ ไม่ต้องเอียงป้าย"""
    d = mix.sort_values("revenue", ascending=False)
    fig = go.Figure(go.Bar(
        x=d["revenue"], y=_short(d["category"]), orientation="h",
        marker=dict(color=ACCENT, line=dict(color=INK["surface"], width=2)),
        text=[fmt.baht(v) for v in d["revenue"]],
        textposition="outside", textfont=dict(color=INK["primary"], size=12),
        customdata=[f"{c}<br>ยอดขาย {fmt.baht(v)}<br>ส่วนแบ่ง {fmt.pct(s)}"
                    for c, v, s in zip(d["category"], d["revenue"], d["share"])],
        hovertemplate=_HOVER_BAHT,
    ))
    _h_bar_layout(fig, height=38 * max(len(d), 3) + 40)
    fig.update_xaxes(visible=False, range=[0, d["revenue"].max() * 1.12 if len(d) else 1])
    return fig


def error_bars(summary: pd.DataFrame, value_col: str, highlight: str) -> go.Figure:
    """เทียบความคลาดเคลื่อนของแต่ละวิธี — แท่งแนวนอน เรียงจากดีที่สุดลงมา

    ใช้ตัวเลขชุดเดียวกับตารางด้านล่าง ไม่ได้คำนวณใหม่
    """
    d = summary.sort_values(value_col)
    colors = [ACCENT if m == highlight else NEUTRALS[1] for m in d["โมเดล"]]
    fig = go.Figure(go.Bar(
        x=d[value_col] * 100, y=_short(d["โมเดล"]), orientation="h",
        marker=dict(color=colors, line=dict(color=INK["surface"], width=2)),
        text=[fmt.pct(v) for v in d[value_col]], textposition="outside",
        textfont=dict(color=INK["primary"], size=12),
        customdata=[f"{m}<br>คลาดเคลื่อน {fmt.pct(v)}" for m, v in zip(d["โมเดล"], d[value_col])],
        hovertemplate=_HOVER_BAHT,
    ))
    _h_bar_layout(fig, height=44 * max(len(d), 2) + 30)
    fig.update_xaxes(visible=False, range=[0, float(d[value_col].max()) * 142])
    return fig


def heatmap(pivot: pd.DataFrame) -> go.Figure:
    """ชั่วโมง x วันในสัปดาห์ — ไล่เฉดสีเดียว (เข้ม = ขายดี) ไม่ใช้สีรุ้ง"""
    pivot = pivot.loc[:, pivot.sum(axis=0) > 0]    # ชั่วโมงที่ไม่เคยขายได้เลย ไม่ต้องโชว์ช่องว่าง
    hours = [f"{h:02d}:00" for h in pivot.columns]
    rows = [fmt.thai_dow(d) for d in pivot.index]
    text = [[f"วัน{r} {h}<br>ยอดขายรวม {fmt.baht(v)}" for h, v in zip(hours, row)]
            for r, row in zip(rows, pivot.to_numpy())]
    fig = go.Figure(go.Heatmap(
        z=pivot.to_numpy(), x=hours, y=rows,
        colorscale=[[i / (len(SEQUENTIAL) - 1), c] for i, c in enumerate(SEQUENTIAL)],
        customdata=text, hovertemplate=_HOVER_BAHT,
        colorbar=dict(title=dict(text="ยอดขาย", font=dict(size=11, color=INK["secondary"])),
                      tickprefix="฿", tickformat=",.0f", thickness=10, len=0.75, outlinewidth=0,
                      tickfont=dict(size=10, color=INK["secondary"])),
        xgap=2, ygap=2,
    ))
    fig.update_layout(**plotly_layout(height=320))
    fig.update_layout(margin=dict(l=14, r=86, t=16, b=30))   # เผื่อที่ให้ตัวเลขข้างแถบสี
    fig.update_yaxes(autorange="reversed", tickfont=dict(color=INK["primary"]))
    fig.update_xaxes(tickmode="array", tickvals=hours[::2], ticktext=hours[::2])
    return fig


def forecast_chart(history: pd.Series, fc: pd.DataFrame, history_days: int = 90) -> go.Figure:
    """ยอดจริงย้อนหลัง + เส้นพยากรณ์ + แถบช่วงที่เป็นไปได้ (ช่วง 80%)"""
    hist = history.tail(history_days)
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=list(fc["วันที่"]) + list(fc["วันที่"])[::-1],
        y=list(fc["สูงสุด"]) + list(fc["ต่ำสุด"])[::-1],
        fill="toself", fillcolor="rgba(22,109,91,0.12)", line=dict(width=0),
        hoverinfo="skip", name="ช่วงที่ยอดน่าจะอยู่",
    ))
    fig.add_trace(go.Scatter(
        x=hist.index, y=hist.to_numpy(), mode="lines", name="ยอดขายจริง",
        line=dict(color=NEUTRALS[0], width=2),
        customdata=[f"{fmt.thai_date(d)}<br>ยอดจริง {fmt.baht(v)}" for d, v in zip(hist.index, hist)],
        hovertemplate=_HOVER_BAHT,
    ))
    fig.add_trace(go.Scatter(
        x=fc["วันที่"], y=fc["พยากรณ์"], mode="lines", name="พยากรณ์",
        line=dict(color=ACCENT, width=2.8),
        customdata=[f"{fmt.thai_date(d)}<br>พยากรณ์ {fmt.baht(v)}<br>ช่วง {fmt.baht(lo)} – {fmt.baht(hi)}"
                    for d, v, lo, hi in zip(fc["วันที่"], fc["พยากรณ์"], fc["ต่ำสุด"], fc["สูงสุด"])],
        hovertemplate=_HOVER_BAHT,
    ))
    fig.add_vline(x=hist.index[-1], line=dict(color=INK["grid"], width=1, dash="dash"))
    fig.update_layout(**plotly_layout(height=360, legend=True))
    _money_axis(fig)
    _thai_time_axis(fig, list(hist.index) + list(fc["วันที่"]), ticks=6)
    return fig


def backtest_chart(detail: pd.DataFrame) -> go.Figure:
    """ของจริง vs ที่ทาย ในงวดทดสอบย้อนหลัง — หลักฐานว่าความแม่นมาจากไหน"""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=detail["วันที่"], y=detail["ของจริง"], mode="lines", name="ของจริง",
        line=dict(color=NEUTRALS[0], width=2),
        customdata=[f"{fmt.thai_date(d)}<br>ของจริง {fmt.baht(v)}"
                    for d, v in zip(detail["วันที่"], detail["ของจริง"])],
        hovertemplate=_HOVER_BAHT,
    ))
    fig.add_trace(go.Scatter(
        x=detail["วันที่"], y=detail["ที่ทาย"], mode="lines", name="ที่แอปทายไว้",
        line=dict(color=ACCENT, width=2.4, dash="dot"),
        customdata=[f"{fmt.thai_date(d)}<br>ที่ทาย {fmt.baht(v)}"
                    for d, v in zip(detail["วันที่"], detail["ที่ทาย"])],
        hovertemplate=_HOVER_BAHT,
    ))
    fig.update_layout(**plotly_layout(height=320, legend=True, hovermode="closest"))
    _money_axis(fig)
    _thai_time_axis(fig, detail["วันที่"], ticks=5)
    return fig


#: ปัจจัยที่มีผลน้อยกว่านี้ไม่แสดง แท่งสั้นจนมองไม่เห็น ดูเหมือนข้อมูลหาย
MIN_FACTOR_EFFECT = 0.02
#: แท่งยาวอย่างน้อยเท่านี้ของแกน ตัวเลขถึงวางในแท่งได้พอดีแม้บนมือถือ
_INSIDE_LABEL_SHARE = 0.3


def factor_bars(coefs: pd.DataFrame, top_n: int = 9) -> go.Figure:
    """ปัจจัยที่ดันยอดขึ้น/ลงกี่เปอร์เซ็นต์ — แท่งเริ่มที่ 0 ชิดป้ายชื่อ เว้นฝั่งซ้ายเท่าที่ค่าลบใช้จริง"""
    d = coefs.head(top_n)
    d = d[d["ผลต่อยอดขาย"].abs() >= MIN_FACTOR_EFFECT].iloc[::-1]
    colors = [ACCENT if v >= 0 else NEUTRALS[0] for v in d["ผลต่อยอดขาย"]]
    fig = go.Figure(go.Bar(
        x=d["ผลต่อยอดขาย"] * 100, y=_short(d["ปัจจัย"]), orientation="h",
        marker=dict(color=colors, line=dict(color=INK["surface"], width=2)),
        text=[fmt.pct(v, sign=True) if v >= 0 else "" for v in d["ผลต่อยอดขาย"]],
        textposition="outside", textfont=dict(color=INK["primary"], size=12),
        customdata=[f"{n}<br>ทำให้ยอดขายวันนั้นเปลี่ยน {fmt.pct(v, sign=True)}"
                    for n, v in zip(d["ปัจจัย"], d["ผลต่อยอดขาย"])],
        hovertemplate=_HOVER_BAHT,
    ))
    _h_bar_layout(fig, height=46 * len(d) + 40)
    fig.update_yaxes(autorange=True)   # เรียงจากน้อยไปมากไว้แล้ว ไม่ต้องกลับด้าน
    # ตัวเลขของค่าลบวางขวาเส้น 0 ฝั่งซ้ายจะได้ไม่ต้องเว้นที่ไว้ให้ตัวเลข
    for name, v in zip(_short(d["ปัจจัย"]), d["ผลต่อยอดขาย"]):
        if v < 0:
            fig.add_annotation(x=0, y=name, text=fmt.pct(v, sign=True), showarrow=False,
                               xanchor="left", xshift=4,
                               font=dict(color=INK["primary"], size=12))
    values = d["ผลต่อยอดขาย"] * 100
    low = min(0.0, float(values.min())) if len(d) else 0.0
    high = max(0.0, float(values.max())) if len(d) else 1.0
    # ค่าลบยาวกว่าค่าบวกมาก ต้องเหลือที่ฝั่งขวาไว้ให้ตัวเลข
    right = max(high * 1.05, -low * 0.5) or 1
    fig.update_xaxes(visible=False, range=[low * 1.05, right])
    # กำหนดเองทีละแท่ง ถ้าปล่อย auto Plotly จะหมุนตัวเลขตั้งขึ้นเพื่อยัดลงแท่งสั้น
    span = right - low * 1.05
    fig.update_traces(textangle=0, textposition=[
        "inside" if v / span >= _INSIDE_LABEL_SHARE else "outside" for v in values])
    return fig
