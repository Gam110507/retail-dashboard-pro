"""สี ฟอนต์ และ CSS ของแดชบอร์ด — ทำตาม DESIGN.md

กฎย่อ: อินดิโกคือสิ่งที่ต้องดู เทาอมฟ้าคือบริบท เขียว/แดงใช้เฉพาะบอกยอดขึ้น/ลง
มุมโค้งมี 2 ค่า (การ์ด 18px · ปุ่ม 12px) และเงาค่าเดียวทั้งแอป
"""

from __future__ import annotations

# ---------------------------------------------------------------- สี

INK = {
    "page": "#F5F6FA",       # พื้นหลังหน้า
    "surface": "#FFFFFF",    # การ์ด
    "primary": "#11131A",    # ตัวหนังสือหลัก
    "secondary": "#656B7E",  # ตัวหนังสือรอง
    "accent": "#4F46E5",     # สีเน้น (อินดิโก)
    "accent_soft": "#EEF0FF",
    "accent_ink": "#312AA8",  # ตัวหนังสือบนพื้นสีเน้นอ่อน
    "support": "#0EA5A4",    # ซีรีส์ที่สองเท่านั้น
    "border": "#E6E8F0",
    "grid": "#EDEFF5",
}

ACCENT = INK["accent"]

#: โทนเทาอมฟ้าสำหรับข้อมูลประกอบในกราฟ
NEUTRALS = ["#8E93A6", "#B4B9CA", "#D5D8E4"]

#: ลำดับสีของซีรีส์: สีเน้น แล้วค่อยสีรอง แล้วจึงเป็นเทา
SERIES = [ACCENT, INK["support"]] + NEUTRALS

#: ทิศทางยอด — ใช้ได้เฉพาะลูกศร/เปอร์เซ็นต์ขึ้นลง ไม่ใช่สีซีรีส์
DIRECTION = {"up": "#15803D", "down": "#DC2626"}

STATUS = {
    "good": "#15803D",
    "warning": "#B45309",
    "critical": "#DC2626",
}

#: ไล่เฉดอินดิโกเฉดเดียวสำหรับค่าต่อเนื่อง (heatmap)
SEQUENTIAL = ["#F2F3FF", "#E0E3FF", "#C3C7FA", "#9A9DF2", "#6E69EA", "#4F46E5", "#342CB0"]

#: สีประจำช่องทาง — ผูกกับช่องทาง ไม่ใช่กับอันดับ สีจึงไม่สลับเมื่ออันดับเปลี่ยน
CHANNEL_COLORS = {
    "pos": ACCENT,
    "shopee": INK["support"],
    "lazada": NEUTRALS[0],
    "excel": NEUTRALS[1],
}

RADIUS_CARD = "18px"
RADIUS_CONTROL = "12px"
SHADOW = "0 1px 2px rgba(17,19,26,.06)"

FONT_STACK = '"Prompt", "Noto Sans Thai", -apple-system, "Segoe UI", Roboto, sans-serif'

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Prompt:wght@400;500;600;700&display=swap');

html, body, [class*="st-"], button, input, textarea, select, .stMarkdown {
  font-family: %(font)s;
  -webkit-font-smoothing: antialiased;
}
/* ไอคอนของ Streamlit ใช้ฟอนต์ ligature ของตัวเอง ถ้าโดนฟอนต์หลักทับจะกลายเป็นข้อความดิบ */
[data-testid="stIconMaterial"], span.material-icons, span.material-icons-outlined,
span[class*="material-symbols"], .stMarkdown [data-testid="stIconMaterial"] {
  font-family: "Material Symbols Rounded", "Material Icons" !important;
}
.stApp { background: %(page)s; }
.block-container { padding: 3.25rem 2.5rem 4rem; max-width: 1240px; }
/* ซ่อนเฉพาะของที่ร้านไม่ได้ใช้ — ห้ามซ่อน toolbar ทั้งก้อน เพราะปุ่มเปิดเมนูอยู่ในนั้น */
#MainMenu, footer, [data-testid="stAppDeployButton"],
[data-testid="stToolbarActions"], [data-testid="stStatusWidget"] { visibility: hidden; }

/* ปุ่มเปิด/ปิดเมนูข้าง — ต้องเห็นตลอดเวลา ไม่ใช่โผล่ตอนเอาเมาส์ไปชี้
   ถ้าปุ่มนี้หาย คนที่กดปิดเมนูไปแล้วจะเปิดกลับไม่ได้เลย โดยเฉพาะบนมือถือ */
[data-testid="stExpandSidebarButton"],
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] {
  visibility: visible !important; opacity: 1 !important;
}
[data-testid="stExpandSidebarButton"] button,
[data-testid="stExpandSidebarButton"] {
  background: %(surface)s !important; border: 1px solid %(border)s !important;
  border-radius: %(radius_control)s !important; box-shadow: %(shadow)s;
  width: 40px; height: 40px;
}
[data-testid="stExpandSidebarButton"] span[data-testid="stIconMaterial"] {
  color: %(accent)s !important; font-size: 22px !important;
}
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] span {
  color: %(secondary)s !important;
}

/* ---------- หัวเรื่อง ---------- */
.rd-title { font-size: 28px; font-weight: 700; color: %(primary)s; margin: 0 0 4px; letter-spacing: -.015em; }
.rd-sub { font-size: 14px; color: %(secondary)s; margin: 0 0 24px; }
.rd-section { font-size: 17px; font-weight: 600; color: %(primary)s; margin: 40px 0 16px; }
.rd-section + .rd-section-note { margin-top: -10px; }
.rd-section-note, .rd-caption { font-size: 12.5px; color: %(secondary)s; margin: 0 0 16px; }
.rd-caption { margin: -6px 0 0; }

/* ---------- การ์ดตัวเลข ---------- */
.rd-kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 16px; }
.rd-kpi {
  background: %(surface)s; border: 1px solid %(border)s; border-radius: %(radius_card)s;
  box-shadow: %(shadow)s; padding: 20px 22px; min-width: 0;
}
.rd-kpi.is-accent { background: %(accent_soft)s; border-color: #DADDFB; }
.rd-kpi-label { font-size: 13px; font-weight: 500; color: %(secondary)s; margin-bottom: 6px; }
.rd-kpi-value {
  font-size: 34px; font-weight: 700; color: %(primary)s; line-height: 1.15;
  font-variant-numeric: tabular-nums; letter-spacing: -.02em; overflow-wrap: anywhere;
}
.rd-kpi-value.is-text { font-size: 22px; line-height: 1.3; letter-spacing: 0; }
.rd-kpi-meta { font-size: 12.5px; color: %(secondary)s; margin-top: 8px; font-variant-numeric: tabular-nums; }
.rd-kpi-delta { font-size: 13px; font-weight: 600; margin-top: 8px; font-variant-numeric: tabular-nums; }
.rd-kpi-delta span { font-weight: 400; color: %(secondary)s; }

/* ---------- การ์ดครอบกราฟ ---------- */
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: %(surface)s; border: 1px solid %(border)s !important;
  border-radius: %(radius_card)s; box-shadow: %(shadow)s;
}
div[data-testid="stVerticalBlockBorderWrapper"] > div > div[data-testid="stVerticalBlock"] {
  padding: 18px 20px 14px;
}
div[data-testid="stVerticalBlockBorderWrapper"] .rd-caption { margin-bottom: 0; }
div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stDataFrame"] {
  border: none; box-shadow: none; border-radius: 0;
}

/* ---------- กล่องสรุป ---------- */
.rd-note {
  background: %(accent_soft)s; border-radius: %(radius_card)s; padding: 14px 18px;
  font-size: 14px; line-height: 1.6; color: %(primary)s; margin-top: 16px;
}
.rd-note b { font-weight: 600; }

/* ---------- ป้ายสถานะ ---------- */
.rd-pill {
  display: inline-flex; align-items: center; gap: 6px; font-size: 12.5px; font-weight: 500;
  padding: 5px 11px; border-radius: 999px; background: %(surface)s; border: 1px solid %(border)s;
  color: %(primary)s;
}
.rd-dot { width: 7px; height: 7px; border-radius: 50%%; display: inline-block; }

/* ---------- ตาราง ---------- */
[data-testid="stDataFrame"] {
  border: 1px solid %(border)s; border-radius: %(radius_card)s; overflow: hidden; box-shadow: %(shadow)s;
}
[data-testid="stDataFrame"] * { font-family: %(font)s !important; }

/* ---------- ส่วนขยาย ---------- */
[data-testid="stExpander"] {
  border: 1px solid %(border)s !important; border-radius: %(radius_card)s !important;
  background: %(surface)s; box-shadow: %(shadow)s; margin-top: 16px;
}
[data-testid="stExpander"] summary { font-size: 14px; font-weight: 500; color: %(primary)s; }

/* ---------- ปุ่มและอินพุต ---------- */
.stButton > button {
  border-radius: %(radius_control)s; font-weight: 600; font-size: 14px; padding: 10px 20px;
  border: 1px solid %(border)s; box-shadow: none; transition: filter .15s ease;
}
.stButton > button[kind="primary"] { background: %(accent)s; border-color: %(accent)s; color: #fff; }
.stButton > button[kind="primary"]:hover { filter: brightness(.93); background: %(accent)s; color: #fff; }
.stButton > button[kind="secondary"]:hover { border-color: %(accent)s; color: %(accent)s; }
.stDownloadButton > button { border-radius: %(radius_control)s; font-size: 13.5px; }

div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {
  border-radius: %(radius_control)s !important; border-color: %(border)s !important;
  background: %(surface)s !important;
}
.stMultiSelect span[data-baseweb="tag"] {
  background: %(accent_soft)s !important; color: %(accent_ink)s !important; border-radius: 8px !important;
}
.stMultiSelect span[data-baseweb="tag"] svg { fill: %(accent_ink)s !important; }
[data-testid="stFileUploader"] section {
  border-radius: %(radius_card)s; border: 1px dashed %(border)s; background: %(surface)s;
}
label, .stRadio label p, .stSelectbox label p { font-size: 13px !important; color: %(secondary)s !important; }
.stRadio div[role="radiogroup"] label p { color: %(primary)s !important; }

/* ---------- เมนูข้าง ---------- */
section[data-testid="stSidebar"] { background: %(page)s; border-right: 1px solid %(border)s; }
section[data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }
.rd-brand { font-size: 17px; font-weight: 700; color: %(primary)s; line-height: 1.3; }
.rd-brand-sub { font-size: 12.5px; color: %(secondary)s; margin: 2px 0 14px; }
.rd-side-label { font-size: 11.5px; font-weight: 600; color: %(secondary)s; letter-spacing: .06em;
  text-transform: uppercase; margin: 22px 0 6px; }
section[data-testid="stSidebar"] hr { margin: 18px 0; border-color: %(border)s; }

section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 2px; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {
  padding: 10px 12px; border-radius: %(radius_control)s; width: 100%%;
  transition: background .12s ease; cursor: pointer;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div { width: 100%%; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child { display: none; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover { background: #ECEEF6; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] p {
  font-size: 14.5px !important; color: %(primary)s !important; font-weight: 500;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] {
  background: %(accent_soft)s;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] p {
  color: %(accent_ink)s !important; font-weight: 600;
}

/* ---------- มือถือ ---------- */
@media (max-width: 640px) {
  .block-container { padding: 3.25rem 1rem 3rem; }   /* เว้นที่ให้ปุ่มเมนูลอยด้านบน */
  .rd-title { font-size: 22px; }
  .rd-sub { font-size: 13px; margin-bottom: 18px; }
  .rd-kpi { padding: 15px 16px; }
  .rd-kpi-value { font-size: 26px; }
  .rd-kpi-value.is-text { font-size: 18px; }
  .rd-kpis { gap: 12px; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); }
  .rd-section { font-size: 16px; margin: 28px 0 12px; }
  .rd-note { font-size: 13.5px; padding: 12px 14px; }
  div[data-testid="stVerticalBlockBorderWrapper"] > div > div[data-testid="stVerticalBlock"] {
    padding: 14px 12px 10px;
  }
}
</style>
""" % {
    "font": FONT_STACK,
    "page": INK["page"],
    "surface": INK["surface"],
    "primary": INK["primary"],
    "secondary": INK["secondary"],
    "accent": ACCENT,
    "accent_soft": INK["accent_soft"],
    "accent_ink": INK["accent_ink"],
    "border": INK["border"],
    "radius_card": RADIUS_CARD,
    "radius_control": RADIUS_CONTROL,
    "shadow": SHADOW,
}


def plotly_layout(height: int = 300, legend: bool = False, **kwargs) -> dict:
    """เลย์เอาต์กลางของกราฟทุกใบ — พื้นโปร่ง เส้นกริดบาง แกนเป็นสีรอง"""
    layout = dict(
        height=height,
        margin=dict(l=8, r=8, t=12, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT_STACK, size=13, color=INK["secondary"]),
        hoverlabel=dict(
            bgcolor=INK["surface"],
            bordercolor=INK["border"],
            font=dict(family=FONT_STACK, size=13, color=INK["primary"]),
        ),
        xaxis=dict(showgrid=False, zeroline=False, linecolor=INK["grid"],
                   ticks="outside", tickcolor=INK["grid"], ticklen=4,
                   tickfont=dict(size=12)),
        yaxis=dict(showgrid=True, gridcolor=INK["grid"], gridwidth=1, zeroline=False,
                   linecolor="rgba(0,0,0,0)", tickfont=dict(size=12)),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    title_text="", font=dict(size=12, color=INK["secondary"])),
        dragmode=False,
    )
    layout.update(kwargs)
    return layout


PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}
