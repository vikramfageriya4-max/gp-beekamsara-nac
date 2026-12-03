import streamlit as st
import os
import datetime
import uuid
import urllib.request
import qrcode
from fpdf import FPDF
from supabase import create_client, Client

# ==========================================
# 1. कॉन्फ़िगरेशन (secrets.toml से ऑटोमैटिक पढ़ेगा)
# ==========================================
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
ADMIN_PASSWORD = st.secrets["ADMIN_PASSWORD"]

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
BUCKET_NAME = "nac-files"
TEMP_DIR = "temp_files"
os.makedirs(TEMP_DIR, exist_ok=True)

st.set_page_config(page_title="ग्राम पंचायत बीकमसरा - NAC पोर्टल", page_icon="🏛️", layout="wide")

# ==========================================
# 2. हिंदी फॉन्ट सेटअप (ऑटोमैटिक डाउनलोड)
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
# 3. प्रपत्र संख्या 10 (100% शुद्ध हिंदी PDF जनरेटर)
# ==========================================
def generate_nac_pdf(data, output_pdf_path):
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_auto_page_break(auto=False)

    # देवनागरी मात्राओं को सही जोड़ने के लिए text_shaping चालू करें
    pdf.set_text_shaping(True)

    # हिंदी फॉन्ट लोड करें
    pdf.add_font("Hindi", "", FONT_REG)
    pdf.add_font("Hindi", "B", FONT_BOLD)

    # बाहरी बॉर्डर
    pdf.set_line_width(0.6)
    pdf.rect(12, 12, 186, 273)

    # हेडर
    pdf.set_font("Hindi", "B", 18)
    pdf.set_xy(15, 20)
    pdf.cell(180, 9, "कार्यालय ग्राम पंचायत बीकमसरा", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Hindi", "B", 13)
    pdf.cell(180, 7, "पंचायत समिति सरदारशहर, जिला चूरू (राजस्थान)", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_font("Hindi", "", 11)
    pdf.cell(180, 6, "प्रपत्र संख्या 10 (देखिए नियम 13)", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Hindi", "B", 16)
    pdf.cell(180, 8, "अनुपलब्धता प्रमाण पत्र", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.line(75, pdf.get_y(), 135, pdf.get_y())

    pdf.ln(2)
    pdf.set_font("Hindi", "", 10)
    pdf.cell(180, 6, "(जन्म और मृत्यु पंजीयन अधिनियम, 1969 की धारा 17 के अंतर्गत जारी किया गया)", align="C", new_x="LMARGIN", new_y="NEXT")

    # क्रमांक और दिनांक
    pdf.ln(6)
    today_date = datetime.date.today().strftime('%d-%m-%Y')
    pdf.set_font("Hindi", "B", 11)
    pdf.set_x(18)
    pdf.cell(90, 7, f"क्रमांक / आवेदन ID: {data['app_id']}", align="L")
    pdf.cell(84, 7, f"दिनांक: {today_date}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.line(18, pdf.get_y() + 1, 192, pdf.get_y() + 1)

    # मुख्य विवरण पैराग्राफ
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

    # विवरण तालिका (Table)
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
        pdf.set_x(18)
        pdf.set_fill_color(245, 245, 245)
        pdf.set_font("Hindi", "B", 11)
        pdf.cell(65, 9, f"  {label}", border=1, fill=True)
        pdf.set_font("Hindi", "", 11)
        pdf.cell(109, 9, f"  {val}", border=1, new_x="LMARGIN", new_y="NEXT")

    # समापन पैराग्राफ
    pdf.ln(6)
    pdf.set_font("Hindi", "", 12)
    pdf.set_x(18)
    closing_text = (
        f"उक्त {data['event_type']} की घटना का ग्राम पंचायत बीकमसरा के अभिलेख में पूर्व में कोई पंजीकरण "
        f"दर्ज नहीं हुआ है। अतः नियमानुसार यह अनुपलब्धता प्रमाण पत्र जारी किया जाता है।"
    )
    pdf.multi_cell(174, 7.5, closing_text, align="J")

    # QR Code जनरेशन और प्लेसमेंट
    qr_data = f"GP Beekamsara NAC | ID: {data['app_id']} | Name: {data['person_name']} | Date: {data['event_date']} | Verified"
    qr = qrcode.make(qr_data)
    qr_path = os.path.join(TEMP_DIR, f"{data['app_id']}_qr.png")
    qr.save(qr_path)

    pdf.image(qr_path, x=20, y=235, w=28, h=28)
    pdf.set_font("Hindi", "", 8)
    pdf.set_xy(18, 264)
    pdf.cell(32, 4, "Scan to Verify Record", align="C")

    # हस्ताक्षर ब्लॉक (रजिस्ट्रार / VDO)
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

# ==========================================
# 4. पोर्टल इंटरफेस
# ==========================================
st.title("🏛️ ग्राम पंचायत बीकमसरा (प.स. सरदारशहर)")
st.subheader("ऑनलाइन जन्म / मृत्यु अनुपलब्धता प्रमाण पत्र (NAC) पोर्टल")

menu = st.sidebar.radio("मेनू चुनें:", [
    "📝 नया आवेदन करें (Citizen)",
    "📥 प्रमाण पत्र डाउनलोड करें (Print)",
    "🔐 रजिस्ट्रार / VDO लॉगिन (Admin)"
])

# --- टैब 1: नया आवेदन ---
if menu == "📝 नया आवेदन करें (Citizen)":
    st.info("कृपया सभी विवरण सही-सही भरें तथा आवश्यक दस्तावेज़ों (शपथ पत्र, पहचान पत्र, पड़ोसियों के शपथ पत्र, अंकतालिका आदि) की एक संयुक्त PDF या स्पष्ट फोटो अपलोड करें।")

    with st.form("nac_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            event_type = st.selectbox("प्रमाण पत्र का प्रकार *", ["जन्म (Birth)", "मृत्यु (Death)"])
            applicant_name = st.text_input("आवेदक का पूरा नाम *")
            applicant_relation = st.selectbox("संबंध *", ["पुत्र श्री", "पुत्री श्री", "पत्नी श्री"])
            applicant_father_husband = st.text_input("आवेदक के पिता / पति का नाम *")
            applicant_caste = st.text_input("आवेदक की जाति *")
            applicant_address = st.text_input("आवेदक का वर्तमान पता *", value="बीकमसरा")
            mobile = st.text_input("मोबाइल नंबर *")

        with col2:
            person_name = st.text_input("जिसका जन्म / मृत्यु प्रमाण पत्र बनवाना है, उसका नाम *")
            person_gender = st.selectbox("लिंग *", ["पुरुष / लड़का", "महिला / लड़की", "अन्य"])
            person_father_husband = st.text_input("पिता / पति का नाम *")
            person_mother = st.text_input("माता का नाम *")
            person_caste = st.text_input("जाति *")
            event_date = st.date_input("जन्म या मृत्यु की दिनांक *", min_value=datetime.date(1940, 1, 1), max_value=datetime.date.today())
            event_place = st.text_input("जन्म / मृत्यु का स्थान (ग्राम का नाम) *", value="ग्राम बीकमसरा")

        st.markdown("---")
        uploaded_file = st.file_uploader("संलग्न दस्तावेज़ अपलोड करें (PDF, JPG, PNG) *", type=["pdf", "jpg", "jpeg", "png"])
        submitted = st.form_submit_button("✅ आवेदन सबमिट करें")

        if submitted:
            if not (applicant_name and person_name and mobile and uploaded_file):
                st.error("⚠️ कृपया सभी अनिवार्य (*) जानकारी भरें और दस्तावेज़ अपलोड करें।")
            else:
                with st.spinner("आवेदन जमा हो रहा है..."):
                    app_id = f"NAC-{datetime.date.today().year}-{str(uuid.uuid4())[:6].upper()}"
                    file_ext = uploaded_file.name.split(".")[-1]
                    storage_path = f"docs/{app_id}_docs.{file_ext}"
                    
                    supabase.storage.from_(BUCKET_NAME).upload(
                        path=storage_path,
                        file=uploaded_file.getvalue(),
                        file_options={"content-type": uploaded_file.type}
                    )
                    doc_public_url = supabase.storage.from_(BUCKET_NAME).get_public_url(storage_path)

                    record = {
                        "app_id": app_id, "event_type": event_type, "applicant_name": applicant_name,
                        "applicant_relation": applicant_relation, "applicant_father_husband": applicant_father_husband,
                        "applicant_caste": applicant_caste, "applicant_address": applicant_address, "mobile": mobile,
                        "person_name": person_name, "person_gender": person_gender,
                        "person_father_husband": person_father_husband, "person_mother": person_mother,
                        "person_caste": person_caste, "event_date": event_date.strftime("%d-%m-%Y"),
                        "event_place": event_place, "doc_url": doc_public_url, "status": "Pending"
                    }
                    supabase.table("applications").insert(record).execute()

                st.success(f"🎉 आपका आवेदन सफलतापूर्वक दर्ज हो गया है! आपकी आवेदन संख्या है: **{app_id}**")
                st.warning("कृपया इस आवेदन संख्या को नोट कर लें या स्क्रीनशॉट ले लें। रजिस्ट्रार द्वारा डिजिटल साइन के बाद आप इसी नंबर से प्रमाण पत्र डाउनलोड कर सकेंगे।")

# --- टैब 2: प्रमाण पत्र डाउनलोड ---
elif menu == "📥 प्रमाण पत्र डाउनलोड करें (Print)":
    st.markdown("### अपना अनुपलब्धता प्रमाण पत्र डाउनलोड करें")
    search_id = st.text_input("अपनी आवेदन संख्या (Application ID) दर्ज करें (जैसे: NAC-2026-XXXXXX):").strip().upper()

    if st.button("🔍 स्थिति जांचें"):
        if search_id:
            res = supabase.table("applications").select("*").eq("app_id", search_id).execute()
            if res.data:
                row = res.data[0]
                st.write(f"**आवेदक:** {row['applicant_name']} | **लाभार्थी:** {row['person_name']} | **घटना दिनांक:** {row['event_date']}")
                if row['status'] == "Approved" and row['signed_pdf_url']:
                    st.success("✅ आपका प्रमाण पत्र रजिस्ट्रार (ग्राम विकास अधिकारी) द्वारा डिजिटल हस्ताक्षरित कर जारी कर दिया गया है।")
                    st.link_button("📄 डिजिटल साइन किया हुआ प्रमाण पत्र खोलें / डाउनलोड करें", row['signed_pdf_url'])
                elif row['status'] == "Rejected":
                    st.error("❌ आपका आवेदन दस्तावेज़ों की कमी के कारण निरस्त कर दिया गया है। कृपया ग्राम पंचायत कार्यालय में संपर्क करें।")
                else:
                    st.info("⏳ आपका आवेदन वर्तमान में लंबित (Pending) है। सत्यापन के बाद यहाँ डाउनलोड लिंक सक्रिय हो जाएगा।")
            else:
                st.error("⚠️ यह आवेदन संख्या रिकॉर्ड में नहीं मिली। कृपया सही नंबर दर्ज करें।")

# --- टैब 3: रजिस्ट्रार / VDO पैनल ---
elif menu == "🔐 रजिस्ट्रार / VDO लॉगिन (Admin)":
    password = st.sidebar.text_input("रजिस्ट्रार पासवर्ड दर्ज करें:", type="password")
    
    if password == ADMIN_PASSWORD:
        st.success("लॉगिन सफल! स्वागत है, रजिस्ट्रार (जन्म-मृत्यु) ग्राम पंचायत बीकमसरा।")
        res = supabase.table("applications").select("*").order("created_at", desc=True).execute()
        all_apps = res.data

        if not all_apps:
            st.info("अभी तक कोई आवेदन प्राप्त नहीं हुआ है।")
        else:
            for app in all_apps:
                with st.expander(f"📌 {app['app_id']} | {app['person_name']} ({app['event_type']}) - स्थिति: [{app['status']}]"):
                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.write(f"**आवेदक:** {app['applicant_name']} ({app['applicant_relation']} {app['applicant_father_husband']})")
                        st.write(f"**पता व मोबाइल:** {app['applicant_address']} | {app['mobile']}")
                        st.write(f"**लाभार्थी:** {app['person_name']} ({app['person_gender']})")
                        st.write(f"**माता / पिता:** {app['person_mother']} / {app['person_father_husband']}")
                        st.write(f"**घटना दिनांक व स्थान:** {app['event_date']} ({app['event_place']})")
                        
                        if app['doc_url']:
                            st.link_button("📂 आवेदक के दस्तावेज़ देखें / डाउनलोड करें", app['doc_url'])

                    with col_b:
                        st.markdown("**कार्यवाही (Action):**")
                        unsigned_pdf = os.path.join(TEMP_DIR, f"{app['app_id']}_unsigned.pdf")
                        generate_nac_pdf(app, unsigned_pdf)
                        with open(unsigned_pdf, "rb") as pdf_f:
                            st.download_button(
                                label="1️⃣ प्रपत्र-10 PDF डाउनलोड करें (DSC साइन के लिए)",
                                data=pdf_f,
                                file_name=f"Form10_{app['app_id']}.pdf",
                                mime="application/pdf",
                                key=f"gen_{app['app_id']}"
                            )

                        signed_upload = st.file_uploader(
                            "2️⃣ DSC साइन किया हुआ PDF यहाँ अपलोड करें:",
                            type=["pdf"],
                            key=f"up_{app['app_id']}"
                        )

                        col_btn1, col_btn2 = st.columns(2)
                        with col_btn1:
                            if st.button("✅ साइन अपलोड व जारी करें", key=f"app_btn_{app['app_id']}"):
                                if signed_upload:
                                    with st.spinner("प्रमाण पत्र अपलोड हो रहा है..."):
                                        signed_path = f"signed/{app['app_id']}_SIGNED.pdf"
                                        supabase.storage.from_(BUCKET_NAME).upload(
                                            path=signed_path,
                                            file=signed_upload.getvalue(),
                                            file_options={"content-type": "application/pdf", "upsert": "true"}
                                        )
                                        signed_public_url = supabase.storage.from_(BUCKET_NAME).get_public_url(signed_path)
                                        supabase.table("applications").update({
                                            "status": "Approved",
                                            "signed_pdf_url": signed_public_url
                                        }).eq("app_id", app['app_id']).execute()
                                    st.success("प्रमाण पत्र जारी कर दिया गया है!")
                                    st.rerun()
                                else:
                                    st.error("कृपया पहले DSC साइन किया हुआ PDF चुनें।")

                        with col_btn2:
                            if st.button("❌ निरस्त (Reject) करें", key=f"rej_btn_{app['app_id']}"):
                                supabase.table("applications").update({"status": "Rejected"}).eq("app_id", app['app_id']).execute()
                                st.warning("आवेदन निरस्त कर दिया गया।")
                                st.rerun()
    elif password != "":
        st.error("❌ गलत पासवर्ड!")