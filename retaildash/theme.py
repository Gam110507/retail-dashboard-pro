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

RADIUS_CARD = "18px"
RADIUS_CONTROL = "12px"
#: เงานุ่มสองชั้น: เส้นขอบฟุ้ง ๆ หนึ่งชั้น แล้วเงาตกกระทบอีกชั้น ใช้กับทุกกล่องในแอป
SHADOW = "0 1px 2px rgba(23,25,35,.05), 0 8px 20px -12px rgba(23,25,35,.18)"
SHADOW_HOVER = "0 2px 4px rgba(23,25,35,.06), 0 14px 26px -14px rgba(23,25,35,.26)"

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
.rd-title { font-size: 30px; font-weight: 800; color: %(primary)s; margin: 0 0 6px; letter-spacing: -.02em; }
.rd-sub { font-size: 14px; color: %(secondary)s; margin: 0 0 12px; }
/* ข้อสรุปของหน้า หนึ่งประโยค อยู่ใต้ชื่อหน้า แทนกล่องสรุปท้ายหน้า */
.rd-headline { font-size: 17px; font-weight: 500; color: %(primary)s; line-height: 1.55;
  margin: 0 0 26px; max-width: 720px; }
.rd-headline b { color: %(accent)s; font-weight: 600; }
.rd-section { font-size: 18px; font-weight: 700; color: %(primary)s; margin: 42px 0 16px;
  letter-spacing: -.01em; }
.rd-section + .rd-section-note { margin-top: -10px; }
.rd-section-note, .rd-caption { font-size: 12.5px; color: %(secondary)s; margin: 0 0 16px; }
.rd-caption { margin: -6px 0 0; }

/* ---------- การ์ดตัวเลข ---------- */
.rd-kpis {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 16px;
  align-items: stretch;      /* การ์ดในแถวเดียวกันสูงเท่ากันเสมอ */
}
.rd-kpi {
  background: %(surface)s; border: 1px solid %(border)s; border-radius: %(radius_card)s;
  box-shadow: %(shadow)s;
  padding: 20px 22px 18px; min-width: 0;
  container-type: inline-size;   /* ให้ตัวเลขย่อตามความกว้างของการ์ด ไม่ใช่ความกว้างจอ */
  display: flex; flex-direction: column;   /* ลูกศร/คำกำกับไปอยู่ล่างสุดเสมอ */
  transition: box-shadow .18s ease, transform .18s ease;
}
/* ชี้แล้วยกขึ้นนิดเดียว — เฉพาะเครื่องที่มีเมาส์ จอสัมผัสไม่ต้อง */
@media (hover: hover) {
  .rd-kpi:hover {
    transform: translateY(-2px);
    box-shadow: %(shadow_hover)s;
  }
}
/* ไม่มีการ์ดสีพิเศษ — ความสำคัญบอกด้วยลำดับและขนาด ไม่ใช่พื้นสี */
.rd-kpi-label {
  font-size: 12.5px; font-weight: 500; color: %(secondary)s; margin-bottom: 8px;
  letter-spacing: .01em;
}
.rd-kpi-value {
  font-size: 38px; font-weight: 800; color: %(primary)s; line-height: 1.1;
  white-space: nowrap;   /* ตัวเลขเงินห้ามขึ้นบรรทัดใหม่กลางจำนวน */
  font-variant-numeric: tabular-nums; letter-spacing: -.025em; overflow-wrap: anywhere;
}
.rd-kpi-value.is-text {
  font-size: 27px; font-weight: 700; line-height: 1.25; letter-spacing: -.01em;
  white-space: normal;   /* ชื่อสินค้าหรือช่วงตัวเลขขึ้นบรรทัดใหม่ได้ */
}
/* การ์ดแคบลง (จอแท็บเล็ต หรือเปิดเมนูข้างค้างไว้) ตัวเลขย่อตามการ์ด จะได้ไม่ตกบรรทัดกลางจำนวน */
@supports (font-size: 1cqi) {
  .rd-kpi-value { font-size: clamp(21px, 13cqi, 38px); }
  .rd-kpi-value.is-text { font-size: clamp(17px, 9cqi, 27px); }
}
.rd-kpi-meta {
  font-size: 12.5px; color: %(secondary)s; margin-top: auto; padding-top: 10px;
  font-variant-numeric: tabular-nums;
}
/* ลูกศรขึ้นลงอยู่ในป้ายกลม ๆ อ่านเป็นก้อนเดียว ไม่ใช่ตัวหนังสือลอย */
.rd-kpi-delta {
  font-size: 12.5px; font-weight: 700; margin-top: auto; padding-top: 12px;
  font-variant-numeric: tabular-nums; display: flex; align-items: center; gap: 8px;
}
.rd-kpi-delta b {
  display: inline-flex; align-items: center; gap: 3px; font-weight: 700;
  background: %(page)s; border-radius: 999px; padding: 3px 9px; white-space: nowrap;
}
/* ป้ายขึ้น/ลง พื้นสีอ่อน ๆ ให้เห็นทันทีว่าขึ้นหรือลง แต่ไม่จัดจ้านจนแย่งสายตา */
.rd-kpi-delta b.is-up { background: #E8F3EC; }
.rd-kpi-delta b.is-down { background: #FBECE8; }
.rd-kpi-delta span { font-weight: 400; color: %(secondary)s; }

/* ---------- แผ่นรองกราฟ ---------- */
/* กราฟอยู่บนแผ่นสีขาวมุมโค้งเหมือนการ์ด ทั้งหน้าจึงเป็นภาษาเดียวกัน */
/* ความสูงของแผ่นรองถูกกำหนดมาเท่ากราฟพอดี ถ้าใส่ขอบหรือ padding กราฟจะล้นจนมีแถบเลื่อน
   จึงวาดขอบด้วยเงาด้านใน (inset) ซึ่งไม่กินพื้นที่ และเผื่อระยะขอบในตัวกราฟเองแทน */
[data-testid="stPlotlyChart"], .stPlotlyChart {
  background: %(surface)s; border: 0; border-radius: %(radius_card)s;
  box-shadow: %(shadow)s, inset 0 0 0 1px %(border)s; padding: 0; overflow: hidden;
}
/* กราฟสูงเท่าที่ Plotly กำหนด ถ้าแผ่นรองตัดขอบ ป้ายแกนล่างจะหาย */
[data-testid="stPlotlyChart"] > div { width: 100%% !important; }
[data-testid="stPlotlyChart"] .js-plotly-plot .plotly .modebar { display: none !important; }
/* อยู่ในกล่องพับอยู่แล้ว ไม่ต้องมีแผ่นรองซ้อนอีกชั้น */
[data-testid="stExpander"] [data-testid="stPlotlyChart"] {
  background: transparent; box-shadow: none; border-radius: 0;
}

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
  margin-bottom: 10px; box-shadow: %(shadow)s;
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
  box-shadow: %(shadow)s;
}
[data-testid="stDataFrame"] * { font-family: %(font)s !important; }
[data-testid="stDataFrame"] { max-width: 100%% !important; }
/* แถบเครื่องมือมุมบนของตารางเป็นภาษาอังกฤษล้วนและแก้คำไม่ได้ — ซ่อนไว้
   ตารางไหนต้องโหลดออกไปใช้ต่อ มีปุ่มภาษาไทยของเราเองอยู่ใต้ตาราง */
[data-testid="stElementToolbar"] { display: none !important; }

/* ---------- ตารางที่วาดเอง ---------- */
/* ตัวเลขต้องชิดขวาและหลักตรงกัน ตารางสำเร็จรูปวาดด้วย canvas จึงสั่งไม่ได้ */
.rd-table-wrap {
  overflow: auto; border: 1px solid %(border)s; border-radius: %(radius_card)s;
  background: %(surface)s; margin-bottom: 12px; box-shadow: %(shadow)s;
}
.rd-table { width: 100%%; border-collapse: collapse; font-size: 14px; }
.rd-table th {
  position: sticky; top: 0; z-index: 1; background: %(page)s;
  text-align: left; font-weight: 600; font-size: 12.5px; color: %(secondary)s;
  padding: 10px 14px; border-bottom: 1px solid %(border)s;
  /* หัวตารางขึ้นสองบรรทัดได้ คอลัมน์จะได้ไม่กว้างตามความยาวของหัวข้อ */
  white-space: normal;
}
.rd-table td {
  padding: 10px 14px; border-bottom: 1px solid %(border)s; color: %(primary)s;
  white-space: nowrap;
}
.rd-table tbody tr:last-child td { border-bottom: none; }
.rd-table tbody tr:hover td { background: %(page)s; }
.rd-table .num { text-align: right; font-variant-numeric: tabular-nums; }
.rd-table td.up { color: %(up)s; font-weight: 600; }
.rd-table td.down { color: %(down)s; font-weight: 600; }
/* คอลัมน์ชื่อสินค้ายาว ๆ ให้ตัดบรรทัดได้ ไม่ดันตารางจนล้นจอ */
.rd-table td:first-child, .rd-table th:first-child { white-space: normal; min-width: 100px; }
.rd-table td.wrap { white-space: normal; }
/* คอลัมน์อันดับมีแค่เลขหนึ่งถึงสองหลัก บีบให้แคบ ชื่อสินค้ากับยอดขายจะได้เข้าจอมือถือ */
.rd-table td.tight, .rd-table th.tight,
.rd-table td.tight:first-child, .rd-table th.tight:first-child {
  min-width: 0; width: 44px; white-space: nowrap; padding-left: 10px; padding-right: 10px;
}

/* ---------- ส่วนขยาย ---------- */
/* เป็นการ์ดเหมือนส่วนอื่นของหน้า พับอยู่ก็เป็นแถบเดียวเตี้ย ๆ กางแล้วเนื้อหาอยู่ในกรอบเดียวกัน */
[data-testid="stExpander"] {
  border: 1px solid %(border)s !important; border-radius: %(radius_card)s !important;
  background: %(surface)s !important; box-shadow: %(shadow)s; margin: 10px 0 16px;
  overflow: hidden;
}
[data-testid="stExpander"] details { border: none !important; background: transparent !important; }
[data-testid="stExpander"] summary {
  font-size: 14px; font-weight: 600; color: %(primary)s; padding: 14px 18px !important;
}
[data-testid="stExpander"] summary:hover { color: %(accent)s; background: %(page)s; }
/* เนื้อในกล่องพับอยู่ในกรอบเดียวกับหัวข้อ มีเส้นคั่นบาง ๆ ใต้หัวข้อ */
[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
  padding: 16px 18px 20px !important;
  border-top: 1px solid %(border)s !important;
}

/* ---------- ปุ่มและอินพุต ---------- */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  border-radius: %(radius_control)s; font-weight: 600; font-size: 14px; padding: 10px 20px;
  border: 1px solid %(border)s; background: %(surface)s;
  box-shadow: 0 1px 2px rgba(23,25,35,.05);
  transition: filter .15s ease, box-shadow .15s ease, transform .15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
  box-shadow: 0 2px 6px rgba(23,25,35,.10); transform: translateY(-1px);
}
.stButton > button[kind^="primary"], .stFormSubmitButton > button[kind^="primary"] {
  background: %(accent)s; border-color: %(accent)s; color: #fff;
}
.stButton > button[kind^="primary"]:hover,
.stFormSubmitButton > button[kind^="primary"]:hover {
  filter: brightness(.95); background: %(accent)s; color: #fff;
}
.stButton > button[kind^="secondary"]:hover { border-color: %(accent)s; color: %(accent)s; }
.stDownloadButton > button { font-size: 13.5px; }

div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {
  border-radius: %(radius_control)s !important; border-color: %(border)s !important;
  background: %(surface)s !important; transition: box-shadow .15s ease, border-color .15s ease;
}
div[data-baseweb="select"] > div:focus-within, div[data-baseweb="input"] > div:focus-within {
  border-color: %(accent)s !important; box-shadow: 0 0 0 3px %(accent_soft)s !important;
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

/* ป้ายตัวกรองในเมนูข้าง — ตัวเล็กลงหน่อยจะได้เรียงต่อกันในบรรทัดเดียวกัน ไม่ใช่บรรทัดละป้าย */
[data-testid="stSidebar"] [data-testid="stMultiSelectTagsContainer"] [data-tag] {
  font-size: 11.5px; max-width: 100%%; margin: 2px 4px 2px 0; padding: 1px 4px 1px 8px;
}
[data-testid="stSidebar"] [data-testid="stMultiSelectTagsContainer"] [data-tag] > span {
  max-width: 100%%;
}

/* กล่องโลโก้และชื่อร้าน — เป็นเนื้อของกล่องพับตรง ๆ ขอบซ้ายตรงกับช่องอัปโหลดด้านบน */
.st-key-rd_logo_upload [data-testid="stFileUploader"] section { padding: 10px 14px; }
/* รูปโลโก้ชิดกับช่องเลือกไฟล์ ไม่ต้องเว้นคอลัมน์กว้าง ๆ คั่นไว้ */
.st-key-rd_shop_box .rd-logo { margin: 0; }
/* กฎ .stForm ด้านบนตั้งไว้สำหรับหน้าใส่รหัสผ่าน ฟอร์มในกล่องนี้ต้องเต็มความกว้าง */
.st-key-rd_shop_box .stForm { max-width: none !important; margin: 0 !important; }
/* กล่องโลโก้และชื่อร้านมีกรอบของตัวเอง เต็มความกว้างเท่ากล่องอื่นในหน้า
   แต่ช่องกรอกข้างในกว้างพอดีกับเนื้อหา ชื่อร้านสั้น ๆ ไม่ต้องมีช่องยาวจนสุดขอบ */
.st-key-rd_shop_box [data-testid="stTextInput"] { max-width: 440px; }
.st-key-rd_logo_upload { max-width: 100%%; }

/* ---------- หน้าใส่รหัสผ่าน ---------- */
.rd-login { max-width: 380px; margin: 8vh auto 18px; text-align: center; }
.rd-login-brand { font-size: 26px; font-weight: 700; color: %(primary)s; }
.rd-login-sub { font-size: 14px; color: %(secondary)s; margin-top: 6px; }
.stForm { max-width: 380px; margin: 0 auto; border: none !important; padding: 0 !important; }

/* ---------- เมนูข้าง ---------- */
section[data-testid="stSidebar"] { background: %(surface)s; border-right: 1px solid %(border)s; }
section[data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }
.rd-logo { max-width: 120px; max-height: 52px; margin-bottom: 10px; display: block; }
.rd-brand { font-size: 17px; font-weight: 700; color: %(primary)s; line-height: 1.3; }
.rd-brand-sub { font-size: 12.5px; color: %(secondary)s; margin: 2px 0 14px; }
.rd-side-label { font-size: 11.5px; font-weight: 600; color: %(secondary)s; letter-spacing: .06em;
  text-transform: uppercase; margin: 22px 0 6px; }
section[data-testid="stSidebar"] hr { margin: 18px 0; border-color: %(border)s; }
/* ช่วงข้อมูลท้ายเมนู เป็นการ์ดเล็ก ๆ เหมือนการ์ดอื่นในแอป ไม่ใช่ข้อความเทาลอย ๆ */
.rd-side-card {
  background: %(surface)s; border: 1px solid %(border)s; border-radius: %(radius_control)s;
  padding: 10px 12px; margin-top: 4px;
}
.rd-side-card .rd-side-card-label {
  font-size: 11px; font-weight: 600; color: %(secondary)s; letter-spacing: .06em;
  text-transform: uppercase; margin-bottom: 3px;
}
.rd-side-card .rd-side-card-value {
  font-size: 13px; font-weight: 600; color: %(primary)s; line-height: 1.35;
}

section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 2px; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {
  padding: 10px 12px; border-radius: %(radius_control)s; width: 100%%;
  transition: background .12s ease; cursor: pointer;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div { width: 100%%; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child { display: none; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover { background: %(page)s; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] p {
  font-size: 14.5px !important; color: %(primary)s !important; font-weight: 500;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] {
  background: %(accent_soft)s;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] p {
  color: %(accent_ink)s !important; font-weight: 600;
}

/* ---------- แท็บเล็ต ---------- */
/* แท็บเล็ตแนวตั้งที่เปิดเมนูข้างไว้ เนื้อที่เหลือราว 500px คอลัมน์รองในตารางซ่อนไว้ก่อน
   เหมือนบนมือถือ ตารางจะได้ไม่ต้องเลื่อนซ้ายขวา (ตัวเลขครบอยู่ในไฟล์ที่ดาวน์โหลดได้) */
@media (max-width: 900px) {
  .rd-table .hide-sm { display: none; }
}

/* จอแท็บเล็ต (หรือจอคอมที่เปิดเมนูข้างค้างไว้) เนื้อที่เหลือแคบ
   คอลัมน์ที่แคบกว่า 320px ให้เรียงบนล่างแทน ตารางจะได้ไม่ต้องเลื่อนซ้ายขวา
   แถวที่มีช่องเลือกไม่นับ ไม่งั้นช่องเลือกจะยืดเต็มจอ */
@media (max-width: 1100px) {
  [data-testid="stHorizontalBlock"]:not(:has([data-testid="stSelectbox"])) { flex-wrap: wrap; }
  [data-testid="stHorizontalBlock"]:not(:has([data-testid="stSelectbox"])) > [data-testid="stColumn"] {
    flex: 1 1 320px; min-width: min(100%%, 320px);
  }
  /* คอลัมน์ว่างที่ใส่ไว้กันช่องเลือกยืดบนจอคอม บนจอแคบกินที่เปล่า ๆ */
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:not(:has([data-testid="stElementContainer"])) { display: none; }
}
@media (min-width: 641px) and (max-width: 1100px) {
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has([data-testid="stSelectbox"]) { flex: 0 0 220px; min-width: 0; }
}

/* การ์ดตัวเลขจัดตามที่ว่างจริง ไม่ใช่ความกว้างจอ เพราะเมนูข้างเปิดหรือปิดก็ได้
   สามใบอยู่แถวเดียวเสมอ สี่ใบเป็น 2x2 ไม่มีใบไหนตกไปอยู่แถวล่างใบเดียว */
[data-testid="stMarkdownContainer"]:has(> .rd-kpis) { container: rd-kpi-row / inline-size; }
@media (min-width: 641px) {
  @container rd-kpi-row (max-width: 808px) {
    .rd-kpis:has(> :nth-child(4):last-child) { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  @container rd-kpi-row (max-width: 602px) {
    .rd-kpis:has(> :nth-child(3):last-child) { grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
    .rd-kpis:has(> :nth-child(3):last-child) > .rd-kpi { padding: 16px 12px 14px; }
    .rd-kpis:has(> :nth-child(3):last-child) .rd-kpi-value { font-size: 18px; }
    .rd-kpis:has(> :nth-child(3):last-child) .rd-kpi-value.is-text { font-size: 16px; }
    .rd-kpis:has(> :nth-child(3):last-child) .rd-kpi-delta { flex-direction: column; align-items: flex-start; gap: 5px; }
  }
}

/* กราฟรายเดือนมีสองแบบ ตัวเลขแนวนอนกับแนวตั้ง โชว์แบบที่พอดีกับที่ว่าง
   ซ่อนด้วย visibility ไม่ใช่ display กราฟจะได้รู้ความกว้างจริงตลอดและไม่เพี้ยนตอนสลับ */
.st-key-month_chart { container: rd-month / inline-size; position: relative; }
.st-key-month_chart_narrow { position: absolute !important; left: 0; right: 0; top: 0; visibility: hidden; }
@container rd-month (max-width: 660px) {
  .st-key-month_chart_narrow { position: static !important; visibility: visible; }
  .st-key-month_chart_wide { position: absolute !important; left: 0; right: 0; top: 0; visibility: hidden; }
}

/* ---------- มือถือ ---------- */
@media (max-width: 640px) {
  .block-container { padding: 3.25rem 1rem 3rem; }   /* เว้นที่ให้ปุ่มเมนูลอยด้านบน */
  .rd-title { font-size: 22px; }
  .rd-sub { font-size: 13px; margin-bottom: 18px; }
  .rd-kpi { padding: 16px; }
  .rd-kpi-value { font-size: 26px; }
  .rd-kpi-value.is-text { font-size: 19px; }
  @supports (font-size: 1cqi) {
    .rd-kpi-value { font-size: clamp(18px, 13cqi, 26px); }
    .rd-kpi-value.is-text { font-size: clamp(16px, 9cqi, 19px); }
  }
  .rd-kpi-label { font-size: 12px; }
  .rd-kpi-delta, .rd-kpi-meta { font-size: 11.5px; }
  /* การ์ดแคบ ป้ายกับคำกำกับวางซ้อนบรรทัด ไม่บีบจนตัวเลขตกบรรทัด */
  .rd-kpi-delta { flex-direction: column; align-items: flex-start; gap: 5px; padding-top: 10px; }
  /* 2x2 — เห็นการ์ดครบในจอเดียว ไม่ต้องเลื่อนผ่าน 6 ใบกว่าจะถึงกราฟ */
  .rd-kpis, .rd-kpis-narrow { gap: 10px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
  /* เหลือใบเดียวบรรทัดสุดท้าย ให้กินเต็มความกว้าง ไม่ใช่ลอยอยู่ครึ่งเดียว */
  .rd-kpis > :last-child:nth-child(odd) { grid-column: 1 / -1; }
  /* คอลัมน์ที่ตกบรรทัดบนมือถือ ไม่ต้องเว้นห่างเท่ากับตอนวางเรียงกันบนจอคอม */
  [data-testid="stHorizontalBlock"] { gap: 0.85rem !important; }
  .rd-section { font-size: 16px; margin: 28px 0 12px; }
  .rd-table { font-size: 12.5px; }
  .rd-table th, .rd-table td { padding: 8px 10px; }
  .rd-table:has(td.wrap) th, .rd-table:has(td.wrap) td { padding: 8px 6px; }
  .rd-table:has(td.wrap) td:first-child, .rd-table:has(td.wrap) th:first-child { min-width: 0; }
  /* จอแคบ เอาคอลัมน์รองออกก่อน เหลือตัวที่ต้องใช้ตัดสินใจ */
  .rd-table .hide-sm { display: none; }
  .rd-note { font-size: 13px; margin-bottom: 14px; }
  .rd-headline { font-size: 15.5px; margin-bottom: 20px; }
  div[data-testid="stVerticalBlockBorderWrapper"] > div > div[data-testid="stVerticalBlock"] {
    padding: 14px 12px 10px;
  }
}
/* มือถือจอเล็กมาก บีบระยะในช่องตาราง คอลัมน์ท้ายจะได้ไม่หลุดจอ */
@media (max-width: 380px) {
  .rd-table th, .rd-table td { padding: 8px 6px; }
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
    "shadow_hover": SHADOW_HOVER,
    "up": DIRECTION["up"],
    "down": DIRECTION["down"],
}


def plotly_layout(height: int = 300, legend: bool = False, **kwargs) -> dict:
    """เลย์เอาต์กลางของกราฟทุกใบ — พื้นโปร่ง เส้นกริดบาง แกนเป็นสีรอง"""
    layout = dict(
        height=height,
        # เผื่อระยะขอบในตัวกราฟเอง แผ่นรองจะได้ไม่ต้องมี padding
        # (ถ้าแผ่นรองมี padding ความสูงจะเกินกราฟ แล้วเกิดแถบเลื่อนในการ์ด)
        margin=dict(l=14, r=14, t=16, b=30),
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
