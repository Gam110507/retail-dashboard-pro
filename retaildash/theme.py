"""สี ฟอนต์ และ CSS ของแดชบอร์ด

จานสีผ่านการตรวจ contrast และ colour-vision-deficiency (CVD) แล้ว
ใช้ช่อง 1-3 (น้ำเงิน / ส้ม / เขียวน้ำทะเล) เป็นสีหลักของซีรีส์ และสีสถานะแยกต่างหาก
"""

from __future__ import annotations

# --- จานสีซีรีส์ (เรียงตายตัว ห้ามวนซ้ำ) ---
SERIES = [
    "#257de0",  # 1 น้ำเงิน
    "#f47230",  # 2 ส้ม
    "#00b894",  # 3 เขียวน้ำทะเล
    "#f2a600",  # 4 เหลือง
    "#ee7fac",  # 5 ชมพู
    "#008a17",  # 6 เขียว
    "#6a4ce2",  # 7 ม่วง
    "#ec4647",  # 8 แดง
]

# ไล่เฉดน้ำเงินสำหรับค่าต่อเนื่อง (heatmap)
SEQUENTIAL_BLUE = [
    "#eaf3fe", "#cce3fd", "#9dc8f7", "#6aabf1",
    "#338ced", "#2370cd", "#1b64be", "#0f4a96",
]

#: สีประจำช่องทางการขาย — ผูกกับช่องทาง ไม่ใช่กับอันดับ สีจึงไม่สลับเมื่ออันดับเปลี่ยน
CHANNEL_COLORS = {
    "pos": SERIES[0],
    "shopee": SERIES[1],
    "lazada": SERIES[2],
    "excel": SERIES[6],
}

STATUS = {
    "good": "#0aac23",
    "warning": "#fbb315",
    "serious": "#f18a59",
    "critical": "#dc3c3d",
}

INK = {
    "surface": "#ffffff",
    "plane": "#f9f9f9",
    "primary": "#191919",
    "secondary": "#666666",
    "grid": "#e7e7e7",
    "border": "#e7e7e7",
}

FONT_STACK = (
    '"IBM Plex Sans Thai", "Noto Sans Thai", "Sarabun", -apple-system, '
    "Segoe UI, Roboto, sans-serif"
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai:wght@400;500;600;700&display=swap');

html, body, [class*="st-"], button, input, textarea, select {
  font-family: %(font)s;
}
.block-container { padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1280px; }
#MainMenu, footer { visibility: hidden; }

/* ---- หัวเรื่อง ---- */
.rd-title { font-size: 1.85rem; font-weight: 700; color: %(primary)s; margin: 0 0 .15rem 0; letter-spacing: -.01em; }
.rd-sub   { font-size: .95rem; color: %(secondary)s; margin: 0 0 1.4rem 0; }
.rd-section { font-size: 1.12rem; font-weight: 600; color: %(primary)s; margin: 1.9rem 0 .2rem 0; }
.rd-section-note { font-size: .86rem; color: %(secondary)s; margin: 0 0 .7rem 0; }

/* ---- การ์ดตัวเลขหลัก ---- */
.rd-kpi {
  background: %(surface)s; border: 1px solid %(border)s; border-radius: 14px;
  padding: 1.05rem 1.15rem; height: 100%%;
}
.rd-kpi-label { font-size: .82rem; color: %(secondary)s; font-weight: 500; letter-spacing: .01em; }
.rd-kpi-value { font-size: 1.72rem; font-weight: 700; color: %(primary)s; line-height: 1.25; font-variant-numeric: tabular-nums; }
.rd-kpi-delta { font-size: .84rem; font-weight: 600; display: flex; align-items: center; gap: .3rem; }
.rd-kpi-foot  { font-size: .78rem; color: %(secondary)s; }

/* ---- ป้ายสถานะ ---- */
.rd-pill { display: inline-flex; align-items: center; gap: .35rem; font-size: .78rem;
  font-weight: 600; padding: .2rem .6rem; border-radius: 999px; border: 1px solid; }

/* ---- กล่องข้อความ ---- */
.rd-note { background: %(plane)s; border: 1px solid %(border)s; border-left: 3px solid %(blue)s;
  border-radius: 10px; padding: .85rem 1rem; font-size: .9rem; color: %(primary)s; }
.rd-note b { font-weight: 600; }

/* ---- ตาราง ---- */
[data-testid="stDataFrame"] { border: 1px solid %(border)s; border-radius: 12px; }

/* ---- เมนูข้าง ---- */
section[data-testid="stSidebar"] { background: %(plane)s; border-right: 1px solid %(border)s; }
.rd-side-brand { font-weight: 700; font-size: 1.05rem; color: %(primary)s; margin-bottom: .1rem; }
.rd-side-meta  { font-size: .78rem; color: %(secondary)s; }
div[data-testid="stSidebarUserContent"] hr { margin: .9rem 0; }
</style>
""" % {
    "font": FONT_STACK,
    "primary": INK["primary"],
    "secondary": INK["secondary"],
    "surface": INK["surface"],
    "plane": INK["plane"],
    "border": INK["border"],
    "blue": SERIES[0],
}


def plotly_layout(height: int = 320, legend: bool = False, **kwargs) -> dict:
    """เลย์เอาต์กลางของกราฟทุกใบ — เส้นกริดบาง แกนสีรอง ไม่มีกรอบ"""
    layout = dict(
        height=height,
        margin=dict(l=8, r=8, t=16, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT_STACK, size=13, color=INK["secondary"]),
        hoverlabel=dict(
            bgcolor=INK["surface"],
            bordercolor=INK["border"],
            font=dict(family=FONT_STACK, size=13, color=INK["primary"]),
        ),
        xaxis=dict(showgrid=False, zeroline=False, linecolor=INK["grid"], ticks="outside",
                   tickcolor=INK["grid"], ticklen=4),
        yaxis=dict(showgrid=True, gridcolor=INK["grid"], gridwidth=1, zeroline=False,
                   linecolor="rgba(0,0,0,0)"),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    title_text="", font=dict(size=12, color=INK["secondary"])),
        dragmode=False,
    )
    layout.update(kwargs)
    return layout


PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}
