import streamlit as st
import os
import datetime
import uuid
import json
import urllib.request
import urllib.parse
import qrcode
import pandas as pd
from fpdf import FPDF
from supabase import create_client, Client

# ==========================================
# 1. Configuration (secrets.toml se)
# ==========================================
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
ADMIN_PASSWORD = st.secrets["ADMIN_PASSWORD"]
PORTAL_URL = "https://gp-beekamsara.streamlit.app/"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
BUCKET_NAME = "nac-files"
TEMP_DIR = "temp_files"
os.makedirs(TEMP_DIR, exist_ok=True)

st.set_page_config(
    page_title="ग्राम पंचायत बीकमसरा - ऑनलाइन सेवा पोर्टल",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# 2. Hindi Font Setup (Auto-Download)
# ==========================================
FONT_REG = "NotoSansDevanagari.ttf"
if not os.path.exists(FONT_REG):
    with st.spinner("पहली बार हिंदी फॉन्ट डाउनलोड हो रहा है..."):
        urllib.request.urlretrieve(
            "https://github.com/google/fonts/raw/main/ofl/notosansdevanagari/NotoSansDevanagari%5Bwdth%2Cwght%5D.ttf",
            FONT_REG
        )
FONT_BOLD = FONT_REG

# ==========================================
# 3. Services List
# ==========================================
SERVICES = [
    "जन्म अनुपलब्धता प्रमाण पत्र (Birth NAC)",
    "मृत्यु अनुपलब्धता प्रमाण पत्र (Death NAC)",
    "पट्टा आवेदन (पुराने गृहों का विनियमितिकरण / पैतृक मकान)",
    "राशन कार्ड NOC (यूनिट समर्पण / निरस्तीकरण)",
    "विवाह पंजीयन अनापत्ति प्रमाण पत्र (Vivah NOC)",
    "अन्य ग्राम पंचायत आवेदन / शिकायत"
]

# Har seva ka chhota card (icon, naam, vivaran) - sirf dikhane ke liye
SERVICE_CARDS = [
    ("👶", "जन्म NAC", "जन्म अनुपलब्धता प्रमाण पत्र (प्रपत्र-10)"),
    ("🕊️", "मृत्यु NAC", "मृत्यु अनुपलब्धता प्रमाण पत्र (प्रपत्र-10)"),
    ("🏠", "पट्टा आवेदन", "पैतृक / पुराने मकान का विनियमितिकरण"),
    ("🧾", "राशन कार्ड NOC", "यूनिट समर्पण / निरस्तीकरण प्रमाण पत्र"),
    ("💍", "विवाह NOC", "विवाह पंजीयन अनापत्ति प्रमाण पत्र"),
    ("✍️", "अन्य आवेदन", "शिकायत, मांग या अन्य प्रार्थना पत्र"),
]

STATUS_HI = {"Pending": "लंबित", "Approved": "स्वीकृत", "Rejected": "निरस्त"}


def get_details(row):
    d = row.get("details_json")
    if isinstance(d, dict):
        return d
    if isinstance(d, str) and d.strip():
        try:
            return json.loads(d)
        except Exception:
            return {}
    return {}


# ==========================================
# 3A. Design / Graphics (CSS + HTML helpers)
# ==========================================
SAFFRON = "#E8730C"
GREEN = "#0B6B3A"
NAVY = "#1B2A4A"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;500;600;700&family=Tiro+Devanagari+Hindi&display=swap');

html, body, [class*="css"], .stApp, .stMarkdown, input, textarea, select, button, label {
  font-family: 'Noto Sans Devanagari', 'Segoe UI', sans-serif !important;
}
.stApp {
  background:
    radial-gradient(1100px 500px at 100% -10%, rgba(232,115,12,.10), transparent 60%),
    radial-gradient(900px 500px at -10% 110%, rgba(11,107,58,.10), transparent 60%),
    #FBF7EF;
}
.block-container { padding-top: 4.2rem; padding-bottom: 3rem; max-width: 1180px; }
#MainMenu, footer { visibility: hidden; }

/* ---------- Hero ---------- */
.gp-hero {
  position: relative; overflow: hidden;
  display: flex; align-items: center; gap: 22px;
  padding: 26px 30px; border-radius: 20px; color: #fff;
  background: linear-gradient(120deg, #7A2E05 0%, #C2570A 38%, #E8730C 62%, #0B6B3A 130%);
  box-shadow: 0 14px 34px rgba(122,46,5,.25);
}
.gp-hero:after {
  content: ""; position: absolute; right: -70px; top: -70px; width: 300px; height: 300px;
  border-radius: 50%; border: 34px solid rgba(255,255,255,.08);
}
.gp-hero:before {
  content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 6px;
  background: linear-gradient(90deg, #FF9933 0 33.3%, #ffffff 33.3% 66.6%, #138808 66.6% 100%);
}
.gp-emblem {
  flex: 0 0 auto; width: 84px; height: 84px; border-radius: 50%;
  background: #FFF8EC; display: flex; align-items: center; justify-content: center;
  box-shadow: 0 0 0 5px rgba(255,255,255,.25);
}
.gp-hero h1 {
  font-family: 'Tiro Devanagari Hindi', 'Noto Sans Devanagari', serif !important;
  font-size: 2.05rem; line-height: 1.25; margin: 0 0 4px 0; padding: 0; color: #fff;
}
.gp-hero p { margin: 0; font-size: 1.02rem; opacity: .95; }
.gp-chips { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 8px; }
.gp-chip {
  font-size: .8rem; padding: 4px 12px; border-radius: 999px;
  background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.3);
}

/* ---------- Section title ---------- */
.gp-sec { display: flex; align-items: center; gap: 12px; margin: 26px 0 12px 0; }
.gp-sec .bar { width: 6px; height: 30px; border-radius: 4px; background: linear-gradient(#E8730C, #0B6B3A); }
.gp-sec .t { font-size: 1.35rem; font-weight: 700; color: #1B2A4A; line-height: 1.3; }
.gp-sec .s { color: #6B6257; font-size: .9rem; }

/* ---------- Service cards ---------- */
.gp-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
.gp-card {
  background: #fff; border: 1px solid #EADFCB; border-radius: 16px; padding: 14px 14px 12px;
  box-shadow: 0 2px 8px rgba(27,42,74,.05);
}
.gp-card.on { border: 2px solid #E8730C; background: #FFF6EA; box-shadow: 0 8px 20px rgba(232,115,12,.18); }
.gp-card .ic {
  width: 42px; height: 42px; border-radius: 12px; font-size: 1.35rem;
  display: flex; align-items: center; justify-content: center; background: #FDEBD6; margin-bottom: 8px;
}
.gp-card b { display: block; color: #1B2A4A; font-size: 1rem; }
.gp-card small { color: #6B6257; font-size: .78rem; line-height: 1.35; display: block; margin-top: 2px; }

/* ---------- Steps ---------- */
.gp-steps { display: flex; gap: 10px; flex-wrap: wrap; margin: 14px 0 4px; }
.gp-step {
  flex: 1 1 150px; display: flex; gap: 10px; align-items: center;
  background: #fff; border: 1px dashed #D9C7A6; border-radius: 14px; padding: 10px 14px;
}
.gp-step i {
  font-style: normal; flex: 0 0 auto; width: 30px; height: 30px; border-radius: 50%;
  background: #0B6B3A; color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 700;
}
.gp-step div { font-size: .88rem; color: #3B352D; line-height: 1.35; }

/* ---------- Stat cards ---------- */
.gp-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 6px 0 16px; }
.gp-stat { background: #fff; border-radius: 16px; padding: 14px 18px; border: 1px solid #EADFCB; border-left: 6px solid #1B2A4A; }
.gp-stat .n { font-size: 2rem; font-weight: 700; color: #1B2A4A; line-height: 1.1; }
.gp-stat .l { color: #6B6257; font-size: .88rem; }
.gp-stat.p { border-left-color: #D99A00; } .gp-stat.p .n { color: #A87400; }
.gp-stat.a { border-left-color: #0B6B3A; } .gp-stat.a .n { color: #0B6B3A; }
.gp-stat.r { border-left-color: #B3261E; } .gp-stat.r .n { color: #B3261E; }

/* ---------- Result card + badge + tracker ---------- */
.gp-res { background: #fff; border: 1px solid #EADFCB; border-radius: 18px; padding: 18px 20px; margin-top: 16px; box-shadow: 0 4px 14px rgba(27,42,74,.06); }
.gp-res .top { display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap; align-items: center; }
.gp-res .id { font-family: monospace !important; font-size: 1.05rem; font-weight: 700; color: #1B2A4A; background: #F3EEE3; padding: 3px 10px; border-radius: 8px; }
.gp-res .meta { color: #3B352D; font-size: .93rem; margin-top: 8px; line-height: 1.7; }
.gp-badge { font-size: .82rem; font-weight: 600; padding: 4px 12px; border-radius: 999px; }
.gp-badge.Pending { background: #FFF1CC; color: #7A5600; }
.gp-badge.Approved { background: #D9F2E3; color: #0B6B3A; }
.gp-badge.Rejected { background: #FBDDDA; color: #B3261E; }
.gp-track { display: flex; align-items: center; margin-top: 14px; }
.gp-track .dot { width: 26px; height: 26px; border-radius: 50%; background: #E5DCCB; color: #fff; font-size: .8rem; font-weight: 700; display: flex; align-items: center; justify-content: center; flex: 0 0 auto; }
.gp-track .ln { height: 4px; flex: 1; background: #E5DCCB; }
.gp-track .dot.ok, .gp-track .ln.ok { background: #0B6B3A; }
.gp-track .dot.no { background: #B3261E; }
.gp-track .dot.wait { background: #D99A00; }
.gp-tlabels { display: flex; justify-content: space-between; font-size: .78rem; color: #6B6257; margin-top: 4px; }

/* ---------- Streamlit widgets ---------- */
[data-testid="stForm"] { background: #fff; border: 1px solid #EADFCB; border-radius: 18px; padding: 22px 24px; box-shadow: 0 4px 14px rgba(27,42,74,.05); }
.stTextInput input, .stTextArea textarea, .stDateInput input, [data-baseweb="select"] > div { border-radius: 10px !important; }
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button, .stLinkButton > a {
  border-radius: 12px !important; font-weight: 600 !important; padding: .55rem 1.1rem !important; border: 1px solid #D9C7A6 !important;
}
[data-testid="stFormSubmitButton"] > button {
  background: linear-gradient(90deg, #0B6B3A, #128A4C) !important; color: #fff !important; border: 0 !important;
  box-shadow: 0 8px 18px rgba(11,107,58,.28);
}
.stDownloadButton > button { background: #1B2A4A !important; color: #fff !important; border: 0 !important; }
.stDownloadButton > button p, [data-testid="stFormSubmitButton"] > button p { color: #fff !important; }
[data-testid="stExpander"] { background: #fff; border: 1px solid #EADFCB !important; border-radius: 14px !important; margin-bottom: 8px; }
[data-testid="stExpander"] summary { font-weight: 600; }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1B2A4A 0%, #13203A 100%); }
[data-testid="stSidebar"] * { color: #F5EFE3 !important; }
[data-testid="stSidebar"] input { color: #1B2A4A !important; background: #fff !important; }
[data-testid="stSidebar"] [role="radiogroup"] label {
  background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.12);
  border-radius: 12px; padding: 10px 12px; margin-bottom: 8px; width: 100%;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: #E8730C; border-color: #E8730C; }
.gp-side { text-align: center; padding: 4px 0 14px; border-bottom: 1px solid rgba(255,255,255,.15); margin-bottom: 14px; }
.gp-side b { display: block; font-size: 1.1rem; margin-top: 6px; }
.gp-side small { opacity: .75; }
.gp-help { margin-top: 18px; padding: 12px; border-radius: 12px; background: rgba(255,255,255,.07); font-size: .84rem; line-height: 1.6; }
.gp-foot { text-align: center; color: #8A7F70; font-size: .82rem; margin-top: 40px; padding-top: 14px; border-top: 1px solid #EADFCB; }
</style>
""", unsafe_allow_html=True)

EMBLEM_SVG = (
    '<svg width="54" height="54" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M32 6 L58 22 H6 Z" fill="#E8730C"/>'
    '<rect x="8" y="24" width="48" height="4" rx="1" fill="#1B2A4A"/>'
    '<rect x="12" y="30" width="6" height="20" fill="#0B6B3A"/>'
    '<rect x="23" y="30" width="6" height="20" fill="#0B6B3A"/>'
    '<rect x="35" y="30" width="6" height="20" fill="#0B6B3A"/>'
    '<rect x="46" y="30" width="6" height="20" fill="#0B6B3A"/>'
    '<rect x="6" y="52" width="52" height="5" rx="1" fill="#1B2A4A"/>'
    '<circle cx="32" cy="16" r="3" fill="#FFF8EC"/>'
    '</svg>'
)


def section(title, sub=""):
    st.markdown(
        f'<div class="gp-sec"><div class="bar"></div><div><div class="t">{title}</div><div class="s">{sub}</div></div></div>',
        unsafe_allow_html=True,
    )


def status_card_html(row):
    status = row["status"]
    if status == "Approved":
        d2, l2, d3 = "ok", "ok", "ok"
        t3 = "✓"
    elif status == "Rejected":
        d2, l2, d3 = "ok", "ok", "no"
        t3 = "✕"
    else:
        d2, l2, d3 = "wait", "", ""
        t3 = "3"
    last = "निरस्त" if status == "Rejected" else "प्रमाण पत्र जारी"
    return (
        '<div class="gp-res">'
        f'<div class="top"><span class="id">{row["app_id"]}</span>'
        f'<span class="gp-badge {status}">{STATUS_HI.get(status, status)} ({status})</span></div>'
        f'<div class="meta"><b>सेवा:</b> {row.get("service_category", row["event_type"])}<br>'
        f'<b>आवेदक:</b> {row["applicant_name"]} &nbsp;|&nbsp; <b>विषय / नाम:</b> {row["person_name"]} '
        f'&nbsp;|&nbsp; <b>दिनांक:</b> {row["event_date"]}</div>'
        '<div class="gp-track">'
        '<div class="dot ok">✓</div><div class="ln ok"></div>'
        f'<div class="dot {d2}">2</div><div class="ln {l2 if d3 else ""}"></div>'
        f'<div class="dot {d3}">{t3}</div></div>'
        f'<div class="gp-tlabels"><span>आवेदन प्राप्त</span><span>सत्यापन</span><span>{last}</span></div>'
        '</div>'
    )


# ==========================================
# 4. PDF Generators (Har Seva ke Exact Format me)
# ==========================================
def new_pdf(orientation="P"):
    pdf = FPDF(orientation=orientation, unit="mm", format="A4")
    pdf.add_page()
    pdf.set_auto_page_break(auto=False)
    pdf.set_text_shaping(True)
    pdf.add_font("Hindi", "", FONT_REG)
    pdf.add_font("Hindi", "B", FONT_BOLD)
    return pdf


def draw_frame(pdf, x, y, w, h):
    """Tiranga patti ke saath double border."""
    pdf.set_fill_color(232, 115, 12)
    pdf.rect(x, y, w, 2.5, style="F")
    pdf.set_fill_color(11, 107, 58)
    pdf.rect(x, y + h - 2.5, w, 2.5, style="F")
    pdf.set_draw_color(27, 42, 74)
    pdf.set_line_width(0.7)
    pdf.rect(x, y, w, h)
    pdf.set_line_width(0.2)
    pdf.rect(x + 1.6, y + 3.6, w - 3.2, h - 7.2)
    pdf.set_draw_color(0, 0, 0)
    pdf.set_line_width(0.3)


def table_row(pdf, label, val, lw, vw, h=9, size=11, x=18):
    pdf.set_x(x)
    pdf.set_fill_color(253, 240, 222)
    pdf.set_draw_color(150, 130, 100)
    pdf.set_font("Hindi", "B", size)
    pdf.cell(lw, h, f"  {label}", border=1, fill=True)
    pdf.set_font("Hindi", "", size)
    pdf.cell(vw, h, f"  {val}", border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(0, 0, 0)


def generate_receipt_pdf(data, output_pdf_path):
    pdf = new_pdf()
    draw_frame(pdf, 12, 12, 186, 128)

    pdf.set_text_color(27, 42, 74)
    pdf.set_font("Hindi", "B", 16)
    pdf.set_xy(15, 20)
    pdf.cell(180, 8, "कार्यालय ग्राम पंचायत बीकमसरा (प.स. सरदारशहर)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(194, 87, 10)
    pdf.set_font("Hindi", "B", 13)
    pdf.set_x(15)
    pdf.cell(180, 7, "ऑनलाइन आवेदन पावती रसीद (Acknowledgement Slip)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.line(18, pdf.get_y() + 2, 192, pdf.get_y() + 2)

    pdf.ln(6)
    rows = [
        ("आवेदन संख्या (ID)", data['app_id']),
        ("दिनांक", datetime.date.today().strftime('%d-%m-%Y')),
        ("सेवा का प्रकार", data.get('service_category', data['event_type'])),
        ("आवेदक का नाम", f"{data['applicant_name']} ({data['applicant_relation']} {data['applicant_father_husband']})"),
        ("मोबाइल नंबर", data['mobile']),
        ("संबंधित व्यक्ति / विषय", data['person_name']),
        ("पता / वार्ड", data['applicant_address']),
        ("वर्तमान स्थिति", "लंबित (Pending)"),
    ]
    for label, val in rows:
        table_row(pdf, label, val, 55, 119, h=8, size=10)

    pdf.ln(6)
    pdf.set_x(18)
    pdf.set_font("Hindi", "", 10)
    pdf.multi_cell(174, 6, align="L", text=f"नोट: कृपया इस आवेदन संख्या को सुरक्षित रखें। स्थिति जांचने व प्रमाण पत्र डाउनलोड करने के लिए {PORTAL_URL} पर जाएं।")
    pdf.output(output_pdf_path)
    return output_pdf_path


def generate_nac_pdf(data, output_pdf_path):
    pdf = new_pdf()
    draw_frame(pdf, 12, 12, 186, 273)

    pdf.set_text_color(27, 42, 74)
    pdf.set_font("Hindi", "B", 18)
    pdf.set_xy(15, 20)
    pdf.cell(180, 9, "कार्यालय ग्राम पंचायत बीकमसरा", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Hindi", "B", 13)
    pdf.set_x(15)
    pdf.cell(180, 7, "पंचायत समिति सरदारशहर, जिला चूरू (राजस्थान)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    pdf.ln(4)
    pdf.set_font("Hindi", "", 11)
    pdf.set_x(15)
    pdf.cell(180, 6, "प्रपत्र संख्या 10 (देखिए नियम 13)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(194, 87, 10)
    pdf.set_font("Hindi", "B", 16)
    pdf.set_x(15)
    pdf.cell(180, 8, "अनुपलब्धता प्रमाण पत्र", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.line(75, pdf.get_y(), 135, pdf.get_y())

    pdf.ln(2)
    pdf.set_font("Hindi", "", 10)
    pdf.set_x(15)
    pdf.cell(180, 6, "(जन्म और मृत्यु पंजीयन अधिनियम, 1969 की धारा 17 के अंतर्गत जारी किया गया)", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)
    today_date = datetime.date.today().strftime('%d-%m-%Y')
    pdf.set_font("Hindi", "B", 11)
    pdf.set_x(18)
    pdf.cell(90, 7, f"क्रमांक / आवेदन ID: {data['app_id']}", align="L")
    pdf.cell(84, 7, f"दिनांक: {today_date}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.line(18, pdf.get_y() + 1, 192, pdf.get_y() + 1)

    pdf.ln(7)
    pdf.set_font("Hindi", "", 12)
    pdf.set_x(18)
    intro_text = (
        f"यह प्रमाणित किया जाता है कि श्री/श्रीमती {data['applicant_name']} "
        f"({data['applicant_relation']} {data['applicant_father_husband']}), "
        f"जाति {data['applicant_caste']}, निवासी {data['applicant_address']} के अनुरोध पर स्थानीय क्षेत्र "
        f"ग्राम पंचायत बीकमसरा, तहसील सरदारशहर, जिला चूरू (राजस्थान) के संबंधित "
        f"रजिस्ट्रीकरण अभिलेख (जन्म-मृत्यु रजिस्टर) में भली-भाँति तलाशी की गई और यह पाया गया कि :-"
    )
    pdf.multi_cell(174, 7.5, intro_text, align="J")

    pdf.ln(5)
    rows = [
        ("घटना का प्रकार", data['event_type']),
        ("नाम (जिसकी घटना हुई)", f"{data['person_name']} ({data['person_gender']})"),
        ("पिता / पति का नाम", data['person_father_husband']),
        ("माता का नाम", data['person_mother']),
        ("जाति", data['person_caste']),
        ("घटना की दिनांक", data['event_date']),
        ("घटना का स्थान", data['event_place']),
    ]
    for label, val in rows:
        table_row(pdf, label, val, 65, 109)

    pdf.ln(6)
    pdf.set_font("Hindi", "", 12)
    pdf.set_x(18)
    closing_text = (
        f"उक्त {data['event_type']} की घटना का ग्राम पंचायत बीकमसरा के अभिलेख में पूर्व में कोई पंजीकरण "
        f"दर्ज नहीं हुआ है। अतः नियमानुसार यह अनुपलब्धता प्रमाण पत्र जारी किया जाता है।"
    )
    pdf.multi_cell(174, 7.5, closing_text, align="J")

    qr_data = f"GP Beekamsara | ID: {data['app_id']} | Name: {data['person_name']} | Verified"
    qr = qrcode.make(qr_data)
    qr_path = os.path.join(TEMP_DIR, f"{data['app_id']}_qr.png")
    qr.save(qr_path)
    pdf.image(qr_path, x=20, y=235, w=28, h=28)
    pdf.set_font("Hindi", "", 8)
    pdf.set_xy(18, 264)
    pdf.cell(32, 4, "Scan to Verify Record", align="C")

    pdf.set_font("Hindi", "B", 11)
    pdf.set_xy(110, 240)
    pdf.cell(80, 6, "रजिस्ट्रार (जन्म-मृत्यु)", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(110)
    pdf.cell(80, 6, "एवं ग्राम विकास अधिकारी", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(110)
    pdf.cell(80, 6, "ग्राम पंचायत बीकमसरा", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(110)
    pdf.cell(80, 6, "पंचायत समिति सरदारशहर", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.output(output_pdf_path)
    return output_pdf_path


def generate_patta_pdf(data, output_pdf_path):
    det = get_details(data)
    pdf = new_pdf()
    draw_frame(pdf, 12, 12, 186, 273)

    pdf.set_text_color(27, 42, 74)
    pdf.set_font("Hindi", "B", 15)
    pdf.set_xy(15, 19)
    pdf.cell(180, 8, "पुराने गृहों का विनियमितिकरण", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(194, 87, 10)
    pdf.set_font("Hindi", "B", 11)
    pdf.set_x(15)
    pdf.cell(180, 7, "(पैतृक विरासत में प्राप्त मकान का पट्टा चाहने बाबत प्रार्थना पत्र)", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.line(18, pdf.get_y() + 1, 192, pdf.get_y() + 1)

    pdf.ln(5)
    pdf.set_font("Hindi", "", 11)
    pdf.set_x(18)
    pdf.multi_cell(174, 6.5,
        f"सेवा में,\n"
        f"श्रीमान् सरपंच महोदय,\n"
        f"ग्राम पंचायत बीकमसरा, पंचायत समिति सरदारशहर, जिला चूरू\n\n"
        f"विषय :- पुराने गृहों का विनियमितिकरण का पट्टा जारी कराने बाबत।\n\n"
        f"प्रार्थी का नाम श्री/श्रीमती {data['applicant_name']} ({data['applicant_relation']} {data['applicant_father_husband']}), "
        f"जाति {data['applicant_caste']}, आयु {det.get('age', '-')} वर्ष, निवासी मोहल्ला {det.get('mohalla', '-')}, "
        f"वार्ड संख्या {det.get('ward', '-')}, ग्राम {det.get('village', 'बीकमसरा')}, तहसील सरदारशहर, जिला चूरू।"
    )

    pdf.ln(3)
    pdf.set_x(18)
    pdf.set_font("Hindi", "B", 11)
    pdf.cell(174, 7, "महोदय, मुझ प्रार्थी का मकान निम्नलिखित सीमाविस्तार में स्थित है :-", new_x="LMARGIN", new_y="NEXT")

    bounds = [
        ("पूर्व दिशा", det.get("east", "-")),
        ("पश्चिम दिशा", det.get("west", "-")),
        ("उत्तर दिशा", det.get("north", "-")),
        ("दक्षिण दिशा", det.get("south", "-")),
    ]
    for label, val in bounds:
        table_row(pdf, label, val, 50, 124, h=8)

    pdf.ln(4)
    pdf.set_x(18)
    pdf.set_font("Hindi", "", 11)
    pdf.multi_cell(174, 6.5,
        f"यह है कि मुझ प्रार्थी का पैतृक मकान का आज दिनांक {datetime.date.today().strftime('%d-%m-%Y')} से पूर्व मैंने या मेरे पूर्वजों/भाइयों द्वारा किसी संस्था या रियासत राजपूताना से पट्टा प्राप्त नहीं किया है।\n"
        f"यह है कि इस पैतृक मकान पर किसी बैंक/संस्था का ऋण नहीं है, इसे बेचान नहीं किया गया है तथा किसी न्यायालय में वाद लम्बित नहीं है।\n"
        f"यह है कि मेरा पैतृक मकान ग्राम पंचायत की आबादी भूमि में स्थित है, जिसका आराजी खसरा नम्बर {det.get('khasra', '-')}, रकबा {det.get('rakba', '-')} हेक्टेयर, भूमि का वर्गीकरण {det.get('land_type', '-')} रिकॉर्ड दर्ज है।\n"
        f"अतः मुझ प्रार्थी को नियमानुसार पट्टा जारी करवाने की कृपा करावें। मैं पंचायत की नियमानुसार शुल्क राशि जमा कराने को सहमत हूँ।"
    )

    pdf.set_font("Hindi", "B", 11)
    pdf.set_xy(20, 250)
    pdf.cell(60, 7, "सरपंच / ग्राम विकास अधिकारी", align="L")
    pdf.set_xy(130, 250)
    pdf.cell(60, 7, "हस्ताक्षर प्रार्थी", align="R")

    pdf.output(output_pdf_path)
    return output_pdf_path


def generate_ration_noc_pdf(data, output_pdf_path):
    det = get_details(data)
    members = det.get("members", [])

    pdf = new_pdf("L")
    draw_frame(pdf, 10, 10, 277, 190)

    pdf.set_text_color(27, 42, 74)
    pdf.set_font("Hindi", "B", 16)
    pdf.set_xy(15, 17)
    pdf.cell(267, 8, "कार्यालय ग्राम पंचायत बीकमसरा, पं.स. सरदारशहर, जिला - चूरू", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    pdf.set_font("Hindi", "B", 11)
    pdf.set_x(16)
    pdf.cell(130, 7, f"क्रमांक: {data['app_id']}", align="L")
    pdf.cell(135, 7, f"दिनांक: {datetime.date.today().strftime('%d-%m-%Y')}", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(2)
    pdf.set_text_color(194, 87, 10)
    pdf.set_font("Hindi", "B", 14)
    pdf.set_x(15)
    pdf.cell(267, 8, "राशन कार्ड यूनिट समर्पण / राशन कार्ड निरस्तीकरण प्रमाण पत्र", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.line(80, pdf.get_y(), 217, pdf.get_y())

    pdf.ln(5)
    pdf.set_font("Hindi", "", 11)
    pdf.set_x(16)
    pdf.multi_cell(265, 6.5,
        f"प्रमाणित किया जाता है कि श्री/सुश्री/श्रीमती {data['applicant_name']} ({data['applicant_relation']} {data['applicant_father_husband']}) "
        f"श्रेणी {det.get('category', '-')} पता {data['applicant_address']} के आवेदन पर इस राशन कार्ड संख्या {det.get('ration_no', '-')} "
        f"(कुल सदस्य संख्या {det.get('total_members', '-')}) की निम्न कुल {len(members)} यूनिट इस राशन कार्ड से विलोपित / निरस्त की गई हैं :-"
    )

    pdf.ln(4)
    headers = [
        ("क्र.", 10), ("नाम", 36), ("पिता का नाम", 34), ("माता का नाम", 32),
        ("पति का नाम", 30), ("आयु", 14), ("लिंग", 18), ("मुखिया से संबंध", 28),
        ("यूआईडी नंबर", 40), ("विकलांग", 23)
    ]
    pdf.set_x(16)
    pdf.set_fill_color(253, 240, 222)
    pdf.set_font("Hindi", "B", 9)
    for h_txt, w in headers:
        pdf.cell(w, 9, h_txt, border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Hindi", "", 9)
    for idx, m in enumerate(members, start=1):
        pdf.set_x(16)
        vals = [
            str(idx), str(m.get("name", "")), str(m.get("father", "")), str(m.get("mother", "")),
            str(m.get("husband", "")), str(m.get("age", "")), str(m.get("gender", "")),
            str(m.get("relation", "")), str(m.get("uid", "")), str(m.get("disabled", "नहीं"))
        ]
        for (_, w), v in zip(headers, vals):
            pdf.cell(w, 8, v, border=1, align="C")
        pdf.ln()

    pdf.ln(6)
    pdf.set_x(16)
    pdf.set_font("Hindi", "", 11)
    pdf.multi_cell(265, 6.5,
        f"यह प्रमाणित किया जाता है कि प्रार्थी श्री/प्रार्थीया श्रीमती {data['applicant_name']} के राशन कार्ड से उपरोक्त नाम ऑनलाइन हटा दिया गया है "
        f"तथा डिजिटल समर्पण प्रमाण पत्र प्रिंट नहीं किया जा सका। वर्तमान में परिवार के किसी भी राशन कार्ड में नाम नहीं है, इसलिए यह प्रमाण पत्र जारी किया गया है।"
    )

    pdf.set_font("Hindi", "B", 11)
    pdf.set_xy(20, 175)
    pdf.cell(90, 7, "हस्ताक्षर ग्राम विकास अधिकारी", align="L")
    pdf.set_xy(185, 175)
    pdf.cell(90, 7, "हस्ताक्षर सरपंच", align="R")

    pdf.output(output_pdf_path)
    return output_pdf_path


def generate_vivah_noc_pdf(data, output_pdf_path):
    det = get_details(data)
    pdf = new_pdf()
    draw_frame(pdf, 12, 12, 186, 273)

    pdf.set_text_color(27, 42, 74)
    pdf.set_font("Hindi", "B", 17)
    pdf.set_xy(15, 22)
    pdf.cell(180, 9, "कार्यालय ग्राम पंचायत बीकमसरा, पं.स. सरदारशहर", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)
    pdf.set_text_color(194, 87, 10)
    pdf.set_font("Hindi", "B", 16)
    pdf.set_x(15)
    pdf.cell(180, 8, "अनापति प्रमाण-पत्र", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.line(78, pdf.get_y(), 132, pdf.get_y())

    pdf.ln(8)
    pdf.set_font("Hindi", "B", 11)
    pdf.set_x(18)
    pdf.cell(90, 7, f"क्रमांक / आवेदन ID: {data['app_id']}", align="L")
    pdf.cell(84, 7, f"दिनांक: {datetime.date.today().strftime('%d-%m-%Y')}", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(12)
    pdf.set_font("Hindi", "", 13)
    pdf.set_x(18)
    body_text = (
        f"यह प्रमाणित किया जाता है कि {data['applicant_name']} ({data['applicant_relation']} श्री {data['applicant_father_husband']}) "
        f"जाति - {data['applicant_caste']}, उम्र - {det.get('bride_age', '-')} वर्ष, निवासी - {data['applicant_address']}, तहसील - सरदारशहर, "
        f"जिला - चूरू की मूलनिवासी है, जिसका विवाह दिनांक {data['event_date']} को {det.get('groom_name', '-')} "
        f"पुत्र श्री {det.get('groom_father', '-')} के साथ हुआ है, जिसका पंजीयन ग्राम पंचायत बीकमसरा में नहीं हुआ है।\n\n"
        f"{data['applicant_name']} ({data['applicant_relation']} श्री {data['applicant_father_husband']}) अपना विवाह पंजीयन अपने ससुराल "
        f"{det.get('inlaw_place', '-')} में करवाना चाहती है, तो विवाह पंजीयन अधिकारी बीकमसरा एवं ग्राम पंचायत बीकमसरा को कोई आपत्ति नहीं है।"
    )
    pdf.multi_cell(174, 9, body_text, align="J")

    qr_data = f"GP Beekamsara Vivah NOC | ID: {data['app_id']} | Name: {data['applicant_name']} | Verified"
    qr = qrcode.make(qr_data)
    qr_path = os.path.join(TEMP_DIR, f"{data['app_id']}_qr.png")
    qr.save(qr_path)
    pdf.image(qr_path, x=20, y=228, w=28, h=28)
    pdf.set_font("Hindi", "", 8)
    pdf.set_xy(18, 257)
    pdf.cell(32, 4, "Scan to Verify Record", align="C")

    pdf.set_font("Hindi", "B", 12)
    pdf.set_xy(110, 238)
    pdf.cell(80, 7, "विवाह पंजीयन अधिकारी", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(110)
    pdf.cell(80, 7, "बीकमसरा", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.output(output_pdf_path)
    return output_pdf_path


# ==========================================
# 5. Portal Interface
# ==========================================
st.markdown(
    '<div class="gp-hero">'
    f'<div class="gp-emblem">{EMBLEM_SVG}</div>'
    '<div><h1>ग्राम पंचायत बीकमसरा</h1>'
    '<p>पंचायत समिति सरदारशहर, जिला चूरू (राजस्थान) — ऑनलाइन नागरिक सेवा एवं आवेदन पोर्टल</p>'
    '<div class="gp-chips"><span class="gp-chip">जन्म / मृत्यु NAC</span><span class="gp-chip">पट्टा आवेदन</span>'
    '<span class="gp-chip">राशन कार्ड NOC</span><span class="gp-chip">विवाह NOC</span>'
    '<span class="gp-chip">अन्य आवेदन / शिकायत</span></div></div>'
    '</div>',
    unsafe_allow_html=True,
)

st.sidebar.markdown(
    f'<div class="gp-side">{EMBLEM_SVG}<b>ग्राम पंचायत बीकमसरा</b><small>ऑनलाइन सेवा पोर्टल</small></div>',
    unsafe_allow_html=True,
)
menu = st.sidebar.radio("मेनू चुनें:", [
    "📝 नया आवेदन करें (Citizen)",
    "📥 स्थिति जांचें / डाउनलोड करें",
    "🔐 ग्राम विकास अधिकारी / Admin लॉगिन"
])

# --- Tab 1: Naya Aawedan ---
if menu == "📝 नया आवेदन करें (Citizen)":
    st.markdown(
        '<div class="gp-steps">'
        '<div class="gp-step"><i>1</i><div><b>सेवा चुनें</b><br>और फॉर्म भरें</div></div>'
        '<div class="gp-step"><i>2</i><div><b>दस्तावेज़ अपलोड करें</b><br>PDF / JPG / PNG</div></div>'
        '<div class="gp-step"><i>3</i><div><b>पावती रसीद लें</b><br>आवेदन संख्या सुरक्षित रखें</div></div>'
        '<div class="gp-step"><i>4</i><div><b>प्रमाण पत्र डाउनलोड करें</b><br>स्वीकृति के बाद इसी पोर्टल से</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    section("उपलब्ध सेवाएं", "नीचे सूची से अपनी सेवा चुनें")
    current_service = st.session_state.get("service_select", SERVICES[0])
    cards = "".join(
        f'<div class="gp-card{" on" if SERVICES[i] == current_service else ""}">'
        f'<div class="ic">{ic}</div><b>{name}</b><small>{desc}</small></div>'
        for i, (ic, name, desc) in enumerate(SERVICE_CARDS)
    )
    st.markdown(f'<div class="gp-grid">{cards}</div>', unsafe_allow_html=True)
    st.write("")

    service_category = st.selectbox("सेवा / आवेदन का प्रकार चुनें *", SERVICES, key="service_select")

    is_nac = "NAC" in service_category
    is_patta = "पट्टा आवेदन" in service_category
    is_ration = "राशन कार्ड NOC" in service_category
    is_vivah = "विवाह पंजीयन" in service_category

    # Patta Checklist info
    if is_patta:
        with st.expander("📋 पट्टा आवेदन के साथ लगने वाली 13-बिंदु चेकलिस्ट (देखें)"):
            st.markdown("""
1. प्रार्थी का प्रार्थना पत्र
2. स्वयं का ID प्रूफ (आधार/वोटर ID आदि)
3. परिवार राशन कार्ड की प्रति
4. पासपोर्ट साइज 4 रंगीन फोटो
5. पुराने नल या बिजली बिल की प्रति
6. मकान के 3 जियो-टैग फोटो (4"x6")
7. माता-पिता/भाइयों/पड़ोसियों का अनापत्ति प्रमाण पत्र व ID
8. पैतृक होने पर मृत्यु प्रमाण पत्र व सजरा
9. मकान का ब्लूप्रिंट नक्शा
10. 65+ वर्ष के दो व्यक्तियों के बयान फॉर्म
11. तीन पंचों का निरीक्षण प्रपत्र
12. स्वघोषणा शपथ पत्र (नोटेरी सहित)
13. आपत्ति चस्पा प्रपत्र

*(इन सभी की एक संयुक्त PDF अपलोड करें)*
            """)

    # Ration Card members dynamic editor (form se bahar)
    ration_members = []
    if is_ration:
        section("विलोपित किए जाने वाले सदस्य", "यहाँ से एक या अधिक नाम जोड़ें")
        default_df = pd.DataFrame([{
            "name": "", "father": "", "mother": "", "husband": "",
            "age": "", "gender": "पुरुष", "relation": "", "uid": "", "disabled": "नहीं"
        }])
        edited_df = st.data_editor(
            default_df,
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "name": "नाम *",
                "father": "पिता का नाम",
                "mother": "माता का नाम",
                "husband": "पति का नाम",
                "age": "आयु",
                "gender": st.column_config.SelectboxColumn("लिंग", options=["पुरुष", "महिला", "अन्य"]),
                "relation": "मुखिया से संबंध",
                "uid": "यूआईडी (Aadhaar)",
                "disabled": st.column_config.SelectboxColumn("विकलांग", options=["नहीं", "हाँ"]),
            },
            key="ration_members_editor"
        )
        ration_members = [r for r in edited_df.to_dict("records") if str(r.get("name", "")).strip()]

    section("आवेदन फॉर्म", "* वाले खाने भरना अनिवार्य है")
    with st.form("gp_service_form", clear_on_submit=False):
        details_dict = {}
        col1, col2 = st.columns(2, gap="large")
        with col1:
            st.markdown("##### 👤 आवेदक की जानकारी")
            applicant_name = st.text_input("आवेदक / प्रार्थी का पूरा नाम *")
            applicant_relation = st.selectbox("संबंध *", ["पुत्र श्री", "पुत्री श्री", "पत्नी श्री"])
            applicant_father_husband = st.text_input("आवेदक के पिता / पति का नाम *")
            applicant_caste = st.text_input("जाति *" if (is_nac or is_patta or is_vivah) else "जाति (वैकल्पिक)")
            applicant_address = st.text_input("पता / वार्ड नंबर *", value="बीकमसरा")
            mobile = st.text_input("मोबाइल नंबर (WhatsApp सहित) *")

        with col2:
            st.markdown("##### 📄 सेवा से जुड़ी जानकारी")
            if is_nac:
                event_type = "जन्म (Birth)" if "Birth" in service_category else "मृत्यु (Death)"
                st.text_input("प्रमाण पत्र का प्रकार", value=event_type, disabled=True)
                person_name = st.text_input("जिसका जन्म / मृत्यु प्रमाण पत्र बनवाना है, उसका नाम *")
                person_gender = st.selectbox("लिंग *", ["पुरुष / लड़का", "महिला / लड़की", "अन्य"])
                person_father_husband = st.text_input("पिता / पति का नाम *")
                person_mother = st.text_input("माता का नाम *")
                person_caste = st.text_input("जाति *", key="person_caste")
                event_date = st.date_input("जन्म या मृत्यु की दिनांक *", min_value=datetime.date(1940, 1, 1), max_value=datetime.date.today())
                event_place = st.text_input("जन्म / मृत्यु का स्थान *", value="ग्राम बीकमसरा")

            elif is_patta:
                event_type = "पट्टा आवेदन"
                age = st.text_input("प्रार्थी की आयु (वर्ष में) *")
                mohalla = st.text_input("मोहल्ला")
                ward = st.text_input("वार्ड संख्या *")
                khasra = st.text_input("आराजी खसरा नम्बर")
                rakba = st.text_input("रकबा (हेक्टेयर में)")
                land_type = st.text_input("भूमि का वर्गीकरण", value="आबादी भूमि")
                person_name = f"पैतृक मकान पट्टा (वार्ड {ward})"
                person_gender, person_father_husband, person_mother, person_caste = "-", "-", "-", "-"
                event_date = datetime.date.today()
                event_place = f"{mohalla} वार्ड {ward}, बीकमसरा"
                details_dict = {"age": age, "mohalla": mohalla, "ward": ward, "village": "बीकमसरा", "khasra": khasra, "rakba": rakba, "land_type": land_type}

            elif is_ration:
                event_type = "राशन कार्ड NOC"
                ration_no = st.text_input("राशन कार्ड संख्या *")
                category = st.selectbox("श्रेणी *", ["APL", "BPL", "State BPL", "NFSA", "अंत्योदय (AAY)", "अन्य"])
                total_members = st.text_input("राशन कार्ड में कुल सदस्य संख्या *")
                person_name = f"राशन कार्ड सं. {ration_no} ({len(ration_members)} यूनिट)"
                person_gender, person_father_husband, person_mother, person_caste = "-", "-", "-", "-"
                event_date = datetime.date.today()
                event_place = applicant_address
                details_dict = {"ration_no": ration_no, "category": category, "total_members": total_members, "members": ration_members}

            elif is_vivah:
                event_type = "विवाह NOC"
                bride_age = st.text_input("वधु / प्रार्थीया की उम्र (वर्ष) *")
                event_date = st.date_input("विवाह की दिनांक *", min_value=datetime.date(1970, 1, 1), max_value=datetime.date.today())
                groom_name = st.text_input("वर (पति) का नाम *")
                groom_father = st.text_input("वर के पिता का नाम *")
                inlaw_place = st.text_input("ससुराल का पता (जहाँ विवाह पंजीयन करवाना है, जैसे: बाना तहसील श्रीडूंगरगढ़) *")
                person_name = f"{applicant_name} संग {groom_name}"
                person_gender, person_father_husband, person_mother, person_caste = "महिला", groom_father, "-", applicant_caste
                event_place = inlaw_place
                details_dict = {"bride_age": bride_age, "groom_name": groom_name, "groom_father": groom_father, "inlaw_place": inlaw_place}

            else:
                event_type = service_category
                person_name = st.text_input("आवेदन का विषय / संक्षिप्त शीर्षक *")
                person_gender = "-"
                person_father_husband = st.text_area("पूरा विवरण / समस्या / मांग लिखें *", height=110)
                person_mother, person_caste = "-", "-"
                event_date = datetime.date.today()
                event_place = st.text_input("स्थान (वार्ड / मोहल्ला) *", value="ग्राम बीकमसरा")

        # Patta chatur-sima extra row
        if is_patta:
            st.markdown("##### 🧭 मकान की चतुर्सीमा (4 दिशाएँ)")
            b1, b2, b3, b4 = st.columns(4)
            details_dict["east"] = b1.text_input("पूर्व दिशा *")
            details_dict["west"] = b2.text_input("पश्चिम दिशा *")
            details_dict["north"] = b3.text_input("उत्तर दिशा *")
            details_dict["south"] = b4.text_input("दक्षिण दिशा *")

        st.markdown("---")
        st.markdown("##### 📎 दस्तावेज़")
        uploaded_file = st.file_uploader("संलग्न दस्तावेज़ / फोटो अपलोड करें (PDF, JPG, PNG) *", type=["pdf", "jpg", "jpeg", "png"])
        submitted = st.form_submit_button("✅ आवेदन सबमिट करें", use_container_width=True)

        if submitted:
            missing_fields = []
            # Common * fields
            if not applicant_name.strip():
                missing_fields.append("आवेदक / प्रार्थी का पूरा नाम")
            if not applicant_father_husband.strip():
                missing_fields.append("आवेदक के पिता / पति का नाम")
            if (is_nac or is_patta or is_vivah) and not applicant_caste.strip():
                missing_fields.append("जाति")
            if not applicant_address.strip():
                missing_fields.append("पता / वार्ड नंबर")
            if not mobile.strip() or len("".join(filter(str.isdigit, mobile))) < 10:
                missing_fields.append("मोबाइल नंबर (सही 10 अंक)")

            # Service-specific * fields
            if is_nac:
                if not person_name.strip():
                    missing_fields.append("जिसका जन्म / मृत्यु प्रमाण पत्र बनवाना है, उसका नाम")
                if not person_father_husband.strip():
                    missing_fields.append("पिता / पति का नाम (दाईं ओर)")
                if not person_mother.strip():
                    missing_fields.append("माता का नाम")
                if not person_caste.strip():
                    missing_fields.append("जाति (दाईं ओर)")
                if not event_place.strip():
                    missing_fields.append("जन्म / मृत्यु का स्थान")
            elif is_patta:
                if not age.strip():
                    missing_fields.append("प्रार्थी की आयु")
                if not ward.strip():
                    missing_fields.append("वार्ड संख्या")
                for key, label in [("east", "पूर्व दिशा"), ("west", "पश्चिम दिशा"), ("north", "उत्तर दिशा"), ("south", "दक्षिण दिशा")]:
                    if not details_dict.get(key, "").strip():
                        missing_fields.append(label)
            elif is_ration:
                if not ration_members:
                    missing_fields.append("राशन कार्ड NOC सदस्य तालिका (कम से कम 1 सदस्य का नाम)")
                if not ration_no.strip():
                    missing_fields.append("राशन कार्ड संख्या")
                if not total_members.strip():
                    missing_fields.append("राशन कार्ड में कुल सदस्य संख्या")
            elif is_vivah:
                if not bride_age.strip():
                    missing_fields.append("वधु / प्रार्थीया की उम्र")
                if not groom_name.strip():
                    missing_fields.append("वर (पति) का नाम")
                if not groom_father.strip():
                    missing_fields.append("वर के पिता का नाम")
                if not inlaw_place.strip():
                    missing_fields.append("ससुराल का पता")
            else:
                if not person_name.strip():
                    missing_fields.append("आवेदन का विषय / संक्षिप्त शीर्षक")
                if not person_father_husband.strip():
                    missing_fields.append("पूरा विवरण / समस्या / मांग")

            if not uploaded_file:
                missing_fields.append("संलग्न दस्तावेज़ / फोटो अपलोड")

            if missing_fields:
                st.error("⚠️ कृपया निम्नलिखित अनिवार्य (*) खाने भरें (आपका भरा हुआ डेटा सुरक्षित है):")
                st.markdown("\n".join([f"- **{field}**" for field in missing_fields]))
            else:
                with st.spinner("आवेदन जमा हो रहा है..."):
                    prefix = "NAC" if is_nac else ("PAT" if is_patta else ("RC" if is_ration else ("VN" if is_vivah else "GP")))
                    app_id = f"{prefix}-{datetime.date.today().year}-{str(uuid.uuid4())[:6].upper()}"
                    file_ext = uploaded_file.name.split(".")[-1]
                    storage_path = f"docs/{app_id}_docs.{file_ext}"

                    supabase.storage.from_(BUCKET_NAME).upload(
                        path=storage_path,
                        file=uploaded_file.getvalue(),
                        file_options={"content-type": uploaded_file.type}
                    )
                    doc_public_url = supabase.storage.from_(BUCKET_NAME).get_public_url(storage_path)

                    record = {
                        "app_id": app_id,
                        "service_category": service_category,
                        "event_type": event_type,
                        "applicant_name": applicant_name,
                        "applicant_relation": applicant_relation,
                        "applicant_father_husband": applicant_father_husband,
                        "applicant_caste": applicant_caste or "-",
                        "applicant_address": applicant_address,
                        "mobile": mobile.strip(),
                        "person_name": person_name or applicant_name,
                        "person_gender": person_gender,
                        "person_father_husband": person_father_husband or "-",
                        "person_mother": person_mother,
                        "person_caste": person_caste,
                        "event_date": event_date.strftime("%d-%m-%Y"),
                        "event_place": event_place,
                        "doc_url": doc_public_url,
                        "status": "Pending",
                        "remark": "",
                        "details_json": details_dict
                    }
                    supabase.table("applications").insert(record).execute()

                receipt_path = os.path.join(TEMP_DIR, f"{app_id}_receipt.pdf")
                generate_receipt_pdf(record, receipt_path)
                with open(receipt_path, "rb") as rf:
                    st.session_state["last_receipt_bytes"] = rf.read()
                st.session_state["last_receipt_name"] = f"Receipt_{app_id}.pdf"
                st.session_state["last_app_id"] = app_id

    # st.download_button form ke bahar rakha gaya hai
    if st.session_state.get("last_receipt_bytes"):
        st.balloons()
        st.success(f"🎉 आपका आवेदन सफलतापूर्वक दर्ज हो गया है! आपकी आवेदन संख्या: **{st.session_state['last_app_id']}**")
        st.download_button(
            label="🧾 पावती रसीद (Acknowledgement PDF) डाउनलोड करें",
            data=st.session_state["last_receipt_bytes"],
            file_name=st.session_state["last_receipt_name"],
            mime="application/pdf"
        )

# --- Tab 2: Status & Download (ID ya Mobile se) ---
elif menu == "📥 स्थिति जांचें / डाउनलोड करें":
    section("आवेदन की स्थिति जांचें", "प्रमाण पत्र स्वीकृत होने पर यहीं से डाउनलोड करें")
    s_col1, s_col2 = st.columns([4, 1], vertical_alignment="bottom")
    with s_col1:
        search_val = st.text_input("अपनी आवेदन संख्या (जैसे NAC-2026-XXXXXX) या 10 अंकों का मोबाइल नंबर दर्ज करें:").strip()
    with s_col2:
        do_search = st.button("🔍 स्थिति जांचें", use_container_width=True)

    if do_search:
        if search_val:
            if search_val.isdigit() and len(search_val) >= 10:
                res = supabase.table("applications").select("*").eq("mobile", search_val).order("created_at", desc=True).execute()
            else:
                res = supabase.table("applications").select("*").eq("app_id", search_val.upper()).execute()

            if res.data:
                for row in res.data:
                    st.markdown(status_card_html(row), unsafe_allow_html=True)
                    if row['status'] == "Approved" and row.get('signed_pdf_url'):
                        st.success("✅ आपका आवेदन स्वीकृत कर डिजिटल हस्ताक्षरित प्रमाण पत्र / आदेश जारी कर दिया गया है।")
                        st.link_button("📄 प्रमाण पत्र / जवाब PDF खोलें व डाउनलोड करें", row['signed_pdf_url'])
                    elif row['status'] == "Rejected":
                        st.error(f"❌ आपका आवेदन निरस्त कर दिया गया है। **कारण:** {row.get('remark') or 'दस्तावेज़ अपूर्ण / कार्यालय में संपर्क करें।'}")
                    else:
                        st.info("⏳ आपका आवेदन वर्तमान में लंबित (Pending) है। सत्यापन के बाद यहाँ डाउनलोड लिंक सक्रिय हो जाएगा।")
            else:
                st.error("⚠️ कोई रिकॉर्ड नहीं मिला। कृपया सही आवेदन संख्या या मोबाइल नंबर दर्ज करें।")

# --- Tab 3: VDO / Admin Panel ---
elif menu == "🔐 ग्राम विकास अधिकारी / Admin लॉगिन":
    password = st.sidebar.text_input("पासवर्ड दर्ज करें:", type="password")

    if password == ADMIN_PASSWORD:
        st.success("लॉगिन सफल! स्वागत है, ग्राम विकास अधिकारी — ग्राम पंचायत बीकमसरा।")
        res = supabase.table("applications").select("*").order("created_at", desc=True).execute()
        all_apps = res.data

        if not all_apps:
            st.info("अभी तक कोई आवेदन प्राप्त नहीं हुआ है।")
        else:
            section("आवेदन रजिस्टर", "सभी प्राप्त आवेदनों का सारांश")
            n_p = sum(1 for a in all_apps if a["status"] == "Pending")
            n_a = sum(1 for a in all_apps if a["status"] == "Approved")
            n_r = sum(1 for a in all_apps if a["status"] == "Rejected")
            st.markdown(
                '<div class="gp-stats">'
                f'<div class="gp-stat"><div class="n">{len(all_apps)}</div><div class="l">कुल आवेदन</div></div>'
                f'<div class="gp-stat p"><div class="n">{n_p}</div><div class="l">लंबित (Pending)</div></div>'
                f'<div class="gp-stat a"><div class="n">{n_a}</div><div class="l">स्वीकृत (Approved)</div></div>'
                f'<div class="gp-stat r"><div class="n">{n_r}</div><div class="l">निरस्त (Rejected)</div></div>'
                '</div>',
                unsafe_allow_html=True,
            )

            df = pd.DataFrame(all_apps)
            csv_data = df.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="📊 पूरा रजिस्टर Excel / CSV में डाउनलोड करें",
                data=csv_data,
                file_name=f"GP_Beekamsara_Register_{datetime.date.today().strftime('%d-%m-%Y')}.csv",
                mime="text/csv"
            )

            f_col1, f_col2, f_col3 = st.columns(3)
            with f_col1:
                status_filter = st.selectbox("स्थिति फ़िल्टर:", ["सभी (All)", "Pending", "Approved", "Rejected"])
            with f_col2:
                service_filter = st.selectbox("सेवा फ़िल्टर:", ["सभी (All)"] + SERVICES)
            with f_col3:
                text_search = st.text_input("नाम / ID / मोबाइल से खोजें:").strip().lower()

            filtered = []
            for a in all_apps:
                cat = a.get("service_category", a["event_type"])
                if status_filter != "सभी (All)" and a["status"] != status_filter:
                    continue
                if service_filter != "सभी (All)" and cat != service_filter:
                    continue
                if text_search:
                    blob = f"{a['app_id']} {a['applicant_name']} {a['person_name']} {a['mobile']}".lower()
                    if text_search not in blob:
                        continue
                filtered.append(a)

            st.caption(f"कुल मिलान: {len(filtered)} आवेदन")

            status_icon = {"Pending": "🟡", "Approved": "🟢", "Rejected": "🔴"}
            for app in filtered:
                cat = app.get("service_category", app["event_type"])
                with st.expander(f"{status_icon.get(app['status'], '📌')} {app['app_id']} | {cat} | {app['applicant_name']} [{app['status']}]"):
                    col_a, col_b = st.columns(2, gap="large")
                    with col_a:
                        st.write(f"**आवेदक:** {app['applicant_name']} ({app['applicant_relation']} {app['applicant_father_husband']})")
                        st.write(f"**पता व मोबाइल:** {app['applicant_address']} | {app['mobile']}")
                        st.write(f"**विषय / लाभार्थी:** {app['person_name']}")
                        if app.get("remark"):
                            st.write(f"**टिप्पणी / कारण:** {app['remark']}")
                        if app.get('doc_url'):
                            st.link_button("📂 आवेदक के दस्तावेज़ देखें", app['doc_url'])

                        clean_mob = "".join(filter(str.isdigit, str(app['mobile'])))[-10:]
                        if len(clean_mob) == 10:
                            wa_msg = f"ग्राम पंचायत बीकमसरा: आपका आवेदन ({app['app_id']} - {cat}) की वर्तमान स्थिति '{app['status']}' है। अधिक जानकारी व डाउनलोड के लिए देखें: {PORTAL_URL}"
                            wa_url = f"https://wa.me/91{clean_mob}?text={urllib.parse.quote(wa_msg)}"
                            st.link_button("💬 आवेदक को WhatsApp सूचना भेजें", wa_url)

                    with col_b:
                        st.markdown("**कार्यवाही (Action):**")
                        pdf_path = os.path.join(TEMP_DIR, f"{app['app_id']}_gen.pdf")
                        pdf_label = None

                        if "NAC" in cat or app['app_id'].startswith("NAC"):
                            generate_nac_pdf(app, pdf_path)
                            pdf_label = "1️⃣ प्रपत्र-10 PDF डाउनलोड करें (DSC साइन के लिए)"
                        elif "पट्टा" in cat or app['app_id'].startswith("PAT"):
                            generate_patta_pdf(app, pdf_path)
                            pdf_label = "1️⃣ पट्टा प्रार्थना पत्र PDF डाउनलोड करें"
                        elif "राशन कार्ड" in cat or app['app_id'].startswith("RC"):
                            generate_ration_noc_pdf(app, pdf_path)
                            pdf_label = "1️⃣ राशन कार्ड NOC PDF डाउनलोड करें (DSC/हस्ताक्षर के लिए)"
                        elif "विवाह" in cat or app['app_id'].startswith("VN"):
                            generate_vivah_noc_pdf(app, pdf_path)
                            pdf_label = "1️⃣ विवाह अनापत्ति प्रमाण-पत्र PDF डाउनलोड करें"

                        if pdf_label and os.path.exists(pdf_path):
                            with open(pdf_path, "rb") as pdf_f:
                                st.download_button(
                                    label=pdf_label,
                                    data=pdf_f.read(),
                                    file_name=f"{app['app_id']}.pdf",
                                    mime="application/pdf",
                                    key=f"gen_{app['app_id']}"
                                )

                        signed_upload = st.file_uploader(
                            "2️⃣ साइन किया हुआ प्रमाण पत्र / आदेश PDF अपलोड करें:",
                            type=["pdf"],
                            key=f"up_{app['app_id']}"
                        )

                        reject_reason = st.text_input("निरस्त (Reject) करने का कारण (यदि निरस्त कर रहे हों):", key=f"rem_{app['app_id']}")

                        col_btn1, col_btn2 = st.columns(2)
                        with col_btn1:
                            if st.button("✅ अपलोड व जारी करें", key=f"app_btn_{app['app_id']}"):
                                if signed_upload:
                                    with st.spinner("अपलोड हो रहा है..."):
                                        signed_path = f"signed/{app['app_id']}_SIGNED.pdf"
                                        supabase.storage.from_(BUCKET_NAME).upload(
                                            path=signed_path,
                                            file=signed_upload.getvalue(),
                                            file_options={"content-type": "application/pdf", "upsert": "true"}
                                        )
                                        signed_public_url = supabase.storage.from_(BUCKET_NAME).get_public_url(signed_path)
                                        supabase.table("applications").update({
                                            "status": "Approved",
                                            "signed_pdf_url": signed_public_url,
                                            "remark": ""
                                        }).eq("app_id", app['app_id']).execute()
                                    st.success("जारी कर दिया गया!")
                                    st.rerun()
                                else:
                                    st.error("कृपया पहले PDF फाइल चुनें।")

                        with col_btn2:
                            if st.button("❌ निरस्त (Reject) करें", key=f"rej_btn_{app['app_id']}"):
                                supabase.table("applications").update({
                                    "status": "Rejected",
                                    "remark": reject_reason or "दस्तावेज़ अपूर्ण / ग्राम पंचायत में संपर्क करें।"
                                }).eq("app_id", app['app_id']).execute()
                                st.warning("आवेदन निरस्त कर दिया गया।")
                                st.rerun()
    elif password != "":
        st.error("❌ गलत पासवर्ड!")
    else:
        st.info("🔐 बाईं ओर साइडबार में पासवर्ड दर्ज करें।")

st.markdown(
    f'<div class="gp-foot">© {datetime.date.today().year} कार्यालय ग्राम पंचायत बीकमसरा, पंचायत समिति सरदारशहर, जिला चूरू (राजस्थान)</div>',
    unsafe_allow_html=True,
)
