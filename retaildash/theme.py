"""สี ฟอนต์ และ CSS ของแดชบอร์ด — ทำตาม DESIGN.md

กฎย่อ: เขียวเข้มคือสิ่งที่ต้องดู เทาอุ่นคือบริบท เขียว/แดงใช้เฉพาะบอกยอดขึ้น/ลง
มุมโค้งมี 2 ค่า (การ์ด 14px · ปุ่ม 10px) และไม่มีเงา
"""

from __future__ import annotations

# ---------------------------------------------------------------- สี

INK = {
    "page": "#F7F6F3",       # ขาวนวลออกอุ่น ไม่ใช่ขาวจ้าหรือเทาฟ้าแบบเทมเพลต
    "surface": "#FFFFFF",    # การ์ดตัวเลข
    "primary": "#17171A",    # ตัวหนังสือหลัก
    "secondary": "#6B6A63",  # ตัวหนังสือรอง (เทาอุ่น เข้ากับพื้น)
    "accent": "#166D5B",     # เขียวเข้ม — สีเน้นหลักของแอป
    "accent_soft": "#E7F0EC",
    "accent_ink": "#0E4F42",
    "support": "#C2772A",    # ซีรีส์ที่สองเมื่อจำเป็น (เหลืองอำพันอุ่น)
    "border": "#E4E1D9",
    "grid": "#ECEAE3",
}

ACCENT = INK["accent"]

#: โทนเทาอุ่นสำหรับข้อมูลประกอบในกราฟ
NEUTRALS = ["#8A8880", "#B5B2A9", "#D6D3CA"]

#: ลำดับสีของซีรีส์: สีเน้น แล้วค่อยสีรอง แล้วจึงเป็นเทา
SERIES = [ACCENT, INK["support"]] + NEUTRALS

#: ทิศทางยอด — ใช้ได้เฉพาะลูกศร/เปอร์เซ็นต์ขึ้นลง ไม่ใช่สีซีรีส์
#: เขียวของทิศทางสว่างกว่าเขียวของแบรนด์ชัดเจน จึงไม่สับสนกับสีเน้น
DIRECTION = {"up": "#1A7F37", "down": "#C2341D"}

STATUS = {
    "good": "#1A7F37",
    "warning": "#A8600C",
    "critical": "#C2341D",
}

#: ไล่เฉดเขียวเฉดเดียวสำหรับค่าต่อเนื่อง (heatmap)
SEQUENTIAL = ["#F3F7F4", "#DCEAE3", "#B8D6CA", "#8ABCAA", "#56A088", "#166D5B", "#0B4538"]

#: สีประจำช่องทาง — ใช้สีที่คนจำได้จากแบรนด์จริง จะได้ไม่ต้องอ่าน legend
#: ผูกกับช่องทาง ไม่ใช่กับอันดับ สีจึงไม่สลับเมื่ออันดับเปลี่ยน
#: สีนุ่มลงจากสีแบรนด์จริงหนึ่งขั้น เพื่อให้อยู่ร่วมกับธีมเขียวได้โดยไม่ตีกัน
CHANNEL_COLORS = {
    "pos": "#166D5B",       # หน้าร้าน — เขียวเข้มของแอป (ช่องทางหลักของร้าน)
    "shopee": "#E8674A",    # ส้ม Shopee แบบนุ่มลง
    "lazada": "#4A55A2",    # น้ำเงิน Lazada แบบกลาง ๆ
    "excel": NEUTRALS[1],
}

RADIUS_CARD = "14px"
RADIUS_CONTROL = "10px"
SHADOW = "none"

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
.block-container { padding: 3.25rem 2.5rem 4rem; max-width: 1240px; width: 100%%; }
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
.rd-sub { font-size: 14px; color: %(secondary)s; margin: 0 0 10px; }
/* ข้อสรุปของหน้า หนึ่งประโยค อยู่ใต้ชื่อหน้า แทนกล่องสรุปท้ายหน้า */
.rd-headline { font-size: 17px; font-weight: 500; color: %(primary)s; line-height: 1.55;
  margin: 0 0 26px; max-width: 720px; }
.rd-headline b { color: %(accent)s; font-weight: 600; }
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
/* ไม่มีการ์ดสีพิเศษ — ความสำคัญบอกด้วยลำดับและขนาด ไม่ใช่พื้นสี */
.rd-kpi-label { font-size: 13px; font-weight: 500; color: %(secondary)s; margin-bottom: 6px; }
.rd-kpi-value {
  font-size: 34px; font-weight: 700; color: %(primary)s; line-height: 1.15;
  font-variant-numeric: tabular-nums; letter-spacing: -.02em; overflow-wrap: anywhere;
}
.rd-kpi-value.is-text { font-size: 22px; line-height: 1.3; letter-spacing: 0; }
.rd-kpi-meta { font-size: 12.5px; color: %(secondary)s; margin-top: 8px; font-variant-numeric: tabular-nums; }
.rd-kpi-delta { font-size: 13px; font-weight: 600; margin-top: 8px; font-variant-numeric: tabular-nums; }
.rd-kpi-delta span { font-weight: 400; color: %(secondary)s; }

/* ---------- กล่องเนื้อหา ---------- */
/* กราฟไม่มีกรอบ วางบนพื้นหน้าโดยตรง การ์ดมีเฉพาะแถวตัวเลขบนสุดเท่านั้น */
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: transparent; border: none !important; box-shadow: none;
}

/* ---------- กล่องสรุป ---------- */
.rd-note {
  border-left: 3px solid %(accent)s; padding: 2px 0 2px 14px;
  font-size: 13.5px; line-height: 1.6; color: %(secondary)s; margin-top: 16px;
}
.rd-note b { color: %(primary)s; }
.rd-note b { font-weight: 600; }

/* ---------- รายการอันดับ ---------- */
.rd-rank {
  display: flex; align-items: center; gap: 14px; padding: 13px 16px;
  background: %(surface)s; border: 1px solid %(border)s; border-radius: %(radius_card)s;
  margin-bottom: 8px;
}
.rd-rank-no {
  flex: none; width: 26px; height: 26px; border-radius: 50%%; background: %(accent_soft)s;
  color: %(accent_ink)s; font-size: 13px; font-weight: 700; display: flex;
  align-items: center; justify-content: center;
}
.rd-rank-label { flex: 1; font-size: 15px; font-weight: 500; color: %(primary)s; }
.rd-rank-value { font-size: 15px; font-weight: 600; color: %(primary)s;
  font-variant-numeric: tabular-nums; }

/* ---------- ป้ายสถานะ ---------- */
.rd-pill {
  display: inline-flex; align-items: center; gap: 6px; font-size: 12.5px; font-weight: 500;
  padding: 5px 11px; border-radius: 999px; background: %(surface)s; border: 1px solid %(border)s;
  color: %(primary)s;
}
.rd-dot { width: 7px; height: 7px; border-radius: 50%%; display: inline-block; }

/* ---------- ตาราง ---------- */
[data-testid="stDataFrame"] {
  border: 1px solid %(border)s; border-radius: %(radius_card)s; overflow: hidden;
}
[data-testid="stDataFrame"] * { font-family: %(font)s !important; }

/* ---------- ส่วนขยาย ---------- */
/* ไม่มีกรอบ เหลือเส้นคั่นบาง ๆ กับลูกศร — กล่องสี่เหลี่ยมซ้อนกันหลายใบคือสิ่งที่ทำให้ดูเป็นเทมเพลต */
[data-testid="stExpander"] {
  border: none !important; border-top: 1px solid %(border)s !important;
  border-radius: 0 !important; background: transparent !important; margin-top: 0;
}
[data-testid="stExpander"] details { border: none !important; background: transparent !important; }
[data-testid="stExpander"] summary {
  font-size: 14px; font-weight: 500; color: %(secondary)s; padding: 12px 0 !important;
}
[data-testid="stExpander"] summary:hover { color: %(accent)s; }
/* เนื้อในกล่องพับ — ต้องมีระยะหายใจใต้เส้นหัวข้อ ไม่ใช่ชิดขอบบน */
[data-testid="stExpander"] [data-testid="stExpanderDetails"] { padding: 16px 0 18px !important; }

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
/* ป้ายช่องทางในเมนูข้าง — พื้นอ่อนตัวหนังสือเขียว พื้นเขียวเข้ม 3 แถวดูหนักเกินไป */
[data-testid="stMultiSelectTagsContainer"] span,
.stMultiSelect span[data-baseweb="tag"], span[data-baseweb="tag"] {
  background: #E6F0ED !important; color: %(accent_ink)s !important; border-radius: 8px !important;
  border: none !important; font-weight: 500;
}
[data-testid="stMultiSelectTagsContainer"] span,
span[data-baseweb="tag"] span { color: %(accent_ink)s !important; }
[data-testid="stMultiSelectTagsContainer"] svg,
[data-testid="stMultiSelectTagsContainer"] path,
span[data-baseweb="tag"] svg, span[data-baseweb="tag"] path { fill: %(accent_ink)s !important; }
[data-testid="stFileUploader"] section {
  border-radius: %(radius_card)s; border: 1px dashed %(border)s; background: %(surface)s;
}
/* เปลี่ยนข้อความอังกฤษของช่องอัปโหลดให้เป็นภาษาไทย */
[data-testid="stFileUploaderDropzoneInstructions"] span,
[data-testid="stFileUploaderDropzoneInstructions"] small { display: none !important; }
[data-testid="stFileUploaderDropzoneInstructions"] > div::after {
  content: "ลากไฟล์มาวางตรงนี้";
}
/* ช่องอัปโหลดโลโก้บอกเงื่อนไขของตัวเอง */
.st-key-rd_logo_upload [data-testid="stFileUploaderDropzoneInstructions"] > div::after {
  content: "รูป .png หรือ .jpg ไม่เกิน 2MB";
  font-size: 13px; color: %(secondary)s;
}
[data-testid="stFileUploader"] section button [data-testid="stMarkdownContainer"] { display: none !important; }
[data-testid="stFileUploader"] section button [data-has-shortcut]::after {
  content: "เลือกไฟล์"; font-size: 14px; font-weight: 600;
}
label, .stRadio label p, .stSelectbox label p { font-size: 13px !important; color: %(secondary)s !important; }
.stRadio div[role="radiogroup"] label p { color: %(primary)s !important; }

.rd-kpis-narrow { grid-template-columns: repeat(2, minmax(0, 1fr)); max-width: 620px; }

/* กล่องโลโก้และชื่อร้าน — ให้มีกรอบจริง จะได้เห็นว่าของทั้งหมดอยู่ในกล่องเดียวกัน */
.st-key-rd_shop_box {
  background: %(surface)s !important; border: 1px solid %(border)s !important;
  border-radius: %(radius_card)s !important; padding: 20px 22px 16px !important;
  max-width: 720px;
}
.st-key-rd_logo_upload [data-testid="stFileUploader"] section { padding: 10px 14px; }
/* กฎ .stForm ด้านบนตั้งไว้สำหรับหน้าใส่รหัสผ่าน ฟอร์มในกล่องนี้ต้องเต็มความกว้าง */
.st-key-rd_shop_box .stForm { max-width: none !important; margin: 0 !important; }

/* ---------- หน้าใส่รหัสผ่าน ---------- */
.rd-login { max-width: 380px; margin: 8vh auto 18px; text-align: center; }
.rd-login-brand { font-size: 26px; font-weight: 700; color: %(primary)s; }
.rd-login-sub { font-size: 14px; color: %(secondary)s; margin-top: 6px; }
.stForm { max-width: 380px; margin: 0 auto; border: none !important; padding: 0 !important; }

/* ---------- เมนูข้าง ---------- */
section[data-testid="stSidebar"] { background: %(page)s; border-right: 1px solid %(border)s; }
section[data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }
.rd-logo { max-width: 120px; max-height: 52px; margin-bottom: 10px; display: block; }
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
  .rd-kpi { padding: 16px; }
  .rd-kpi-value { font-size: 26px; }
  .rd-kpi-value.is-text { font-size: 16px; }
  .rd-kpi-label { font-size: 12px; }
  .rd-kpi-delta, .rd-kpi-meta { font-size: 11.5px; }
  /* 2x2 — เห็นการ์ดครบในจอเดียว ไม่ต้องเลื่อนผ่าน 6 ใบกว่าจะถึงกราฟ */
  .rd-kpis, .rd-kpis-narrow { gap: 10px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
  /* คอลัมน์ที่ตกบรรทัดบนมือถือ ไม่ต้องเว้นห่างเท่ากับตอนวางเรียงกันบนจอคอม */
  [data-testid="stHorizontalBlock"] { gap: 0.85rem !important; }
  .rd-section { font-size: 16px; margin: 28px 0 12px; }
  .rd-note { font-size: 13px; margin-bottom: 14px; }
  .rd-headline { font-size: 15.5px; margin-bottom: 20px; }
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
