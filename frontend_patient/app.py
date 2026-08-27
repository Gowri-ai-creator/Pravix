"""
PRAVIX — Patient Screening App (Streamlit)

Multi-screen patient registration and screening flow:
  Screen 1: Welcome + Language Selection
  Screen 2: Existing Patient / New Patient / Emergency Access
  Screen 3: Consent Capture
  Screen 4: Vitals Entry (manual/mock with confirmation preview)
  Screen 5: Symptom Intake & AI Dynamic Follow-up Questions
  Screen 6: Clinical Triage Assessment (patient-facing guidance)
  Screen 7: Patient Dashboard (post-registration, vitals, symptoms, triage)

Calls the backend API — no business logic in the frontend.
"""

import streamlit as st
import requests

# --- Configuration ---
API_BASE = "http://localhost:8000"

# --- Page Config ---
st.set_page_config(
    page_title="PRAVIX — Patient Screening",
    page_icon="🏥",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# --- Initialize Session State ---
if "screen" not in st.session_state:
    st.session_state.screen = "welcome"
if "language" not in st.session_state:
    st.session_state.language = "en"
if "patient_id" not in st.session_state:
    st.session_state.patient_id = None
if "patient_name" not in st.session_state:
    st.session_state.patient_name = ""
if "is_emergency" not in st.session_state:
    st.session_state.is_emergency = False
if "latest_vitals_id" not in st.session_state:
    st.session_state.latest_vitals_id = None
if "asked_question_ids" not in st.session_state:
    st.session_state.asked_question_ids = []
if "symptoms_recorded" not in st.session_state:
    st.session_state.symptoms_recorded = False
if "triage_assessed" not in st.session_state:
    st.session_state.triage_assessed = False

# --- Translations ---
TRANSLATIONS = {
    "en": {
        "welcome_title": "🏥 PRAVIX",
        "welcome_subtitle": "AI-Powered 24×7 Smart Healthcare Screening",
        "select_language": "Select Your Language",
        "continue": "Continue",
        "new_patient": "🆕 New Patient",
        "existing_patient": "🔍 Existing Patient",
        "emergency": "🚨 Emergency Access",
        "enter_patient_id": "Enter your Patient ID",
        "lookup": "Look Up",
        "patient_not_found": "Patient not found. Please check your ID.",
        "register_title": "Patient Registration",
        "name": "Full Name",
        "age": "Age",
        "gender": "Gender",
        "contact": "Contact Number",
        "register": "Register",
        "consent_title": "Consent Required",
        "consent_intro": "Please review and grant consent for the following:",
        "consent_data": "📋 I consent to collection of my health data",
        "consent_voice": "🎙️ I consent to voice processing for symptom analysis",
        "consent_tele": "📹 I consent to telemedicine consultation",
        "consent_record": "🗂️ I consent to storage of my medical records",
        "consent_all_required": "All consents must be granted to proceed.",
        "submit_consent": "Submit Consent & Proceed",
        "registration_success": "Registration Successful!",
        "your_patient_id": "Your Patient ID",
        "save_id_note": "⚠️ Please save this ID — you will need it for future visits.",
        "proceed_screening": "Proceed to Screening →",
        "vitals_title": "🩺 Vitals Check",
        "vitals_subtitle": "Please enter your current vital signs (manual entry):",
        "temperature": "Body Temperature (°C)",
        "pulse": "Pulse Rate (bpm)",
        "spo2": "SpO2 Saturation (%)",
        "bp_sys": "Systolic BP (mmHg)",
        "bp_dia": "Diastolic BP (mmHg)",
        "vitals_summary": "📋 Summary of Vitals to Submit",
        "submit_vitals": "Confirm & Submit Vitals",
        "vitals_success": "Vitals recorded successfully!",
        "symptoms_title": "🗣️ Describe Your Symptoms",
        "symptoms_subtitle": "Please describe your symptoms in your own words (Voice/Text Input):",
        "symptoms_placeholder": "e.g., I have fever for 3 days and severe headache...",
        "submit_initial_symptoms": "Analyze Symptoms & Continue",
        "ai_followup_title": "🤖 Dynamic AI Follow-up Question",
        "submit_answer": "Submit Answer",
        "complete_symptoms_btn": "Run Clinical Assessment →",
        "triage_title": "📋 Screening Assessment Complete",
        "triage_patient_msg": "Please connect with a healthcare professional for consultation.",
        "triage_urgent_notice": "🚨 Urgent priority care indicated. Please proceed immediately to consultation.",
        "view_dashboard": "View Patient Summary Dashboard →",
        "dashboard_title": "Patient Dashboard",
        "ready_message": "Vitals, symptoms, and clinical assessment complete.",
        "back_to_home": "← Back to Home",
        "male": "Male",
        "female": "Female",
        "other": "Other",
    },
    "ta": {
        "welcome_title": "🏥 PRAVIX",
        "welcome_subtitle": "AI-இயக்கப்படும் 24×7 ஸ்மார்ட் சுகாதார திரையிடல்",
        "select_language": "உங்கள் மொழியைத் தேர்ந்தெடுக்கவும்",
        "continue": "தொடரவும்",
        "new_patient": "🆕 புதிய நோயாளி",
        "existing_patient": "🔍 ஏற்கனவே பதிவு செய்தவர்",
        "emergency": "🚨 அவசர அணுகல்",
        "enter_patient_id": "உங்கள் நோயாளி எண்ணை உள்ளிடவும்",
        "lookup": "தேடு",
        "patient_not_found": "நோயாளி கிடைக்கவில்லை. உங்கள் எண்ணை சரிபார்க்கவும்.",
        "register_title": "நோயாளி பதிவு",
        "name": "முழு பெயர்",
        "age": "வயது",
        "gender": "பாலினம்",
        "contact": "தொடர்பு எண்",
        "register": "பதிவு செய்",
        "consent_title": "ஒப்புதல் தேவை",
        "consent_intro": "பின்வருவனவற்றுக்கு ஒப்புதல் அளிக்கவும்:",
        "consent_data": "📋 என் சுகாதார தரவுகளை சேகரிக்க ஒப்புக்கொள்கிறேன்",
        "consent_voice": "🎙️ அறிகுறி பகுப்பாய்வுக்காக குரல் செயலாக்கத்திற்கு ஒப்புக்கொள்கிறேன்",
        "consent_tele": "📹 தொலை மருத்துவ ஆலோசனைக்கு ஒப்புக்கொள்கிறேன்",
        "consent_record": "🗂️ என் மருத்துவ பதிவுகளை சேமிக்க ஒப்புக்கொள்கிறேன்",
        "consent_all_required": "தொடர அனைத்து ஒப்புதல்களும் தேவை.",
        "submit_consent": "ஒப்புதல் அளித்து தொடரவும்",
        "registration_success": "பதிவு வெற்றிகரமாக முடிந்தது!",
        "your_patient_id": "உங்கள் நோயாளி எண்",
        "save_id_note": "⚠️ இந்த எண்ணை சேமிக்கவும் — எதிர்கால வருகைகளுக்கு தேவைப்படும்.",
        "proceed_screening": "திரையிடலுக்கு செல்க →",
        "vitals_title": "🩺 உடல்நிலை அளவீடுகள்",
        "vitals_subtitle": "உங்கள் தற்போதைய அளவீடுகளை உள்ளிடவும்:",
        "temperature": "உடல் வெப்பநிலை (°C)",
        "pulse": "நாடித் துடிப்பு (bpm)",
        "spo2": "ஆக்ஸிஜன் அளவு (%)",
        "bp_sys": "சிஸ்டாலிக் ரத்த அழுத்தம் (mmHg)",
        "bp_dia": "டயஸ்டாலிக் ரத்த அழுத்தம் (mmHg)",
        "vitals_summary": "📋 சமர்ப்பிக்க வேண்டிய அளவீடுகளின் சுருக்கம்",
        "submit_vitals": "உறுதிசெய்து சமர்ப்பிக்கவும்",
        "vitals_success": "அளவீடுகள் வெற்றிகரமாக பதிவு செய்யப்பட்டன!",
        "symptoms_title": "🗣️ உங்கள் அறிகுறிகளை விளக்குங்கள்",
        "symptoms_subtitle": "உங்கள் அறிகுறிகளை உங்கள் சொந்த வார்த்தைகளில் விவரிக்கவும் (குரல்/எழுத்து மூலம்):",
        "symptoms_placeholder": "எ.கா: எனக்கு 3 நாட்களாக காய்ச்சல் மற்றும் கடுமையான தலைவலி உள்ளது...",
        "submit_initial_symptoms": "அறிகுறிகளை ஆய்வு செய்து தொடரவும்",
        "ai_followup_title": "🤖 AI தொடர் கேள்வி",
        "submit_answer": "பதிலைச் சமர்ப்பிக்கவும்",
        "complete_symptoms_btn": "சுகாதார மதிப்பீட்டை இயக்கவும் →",
        "triage_title": "📋 திரையிடல் மதிப்பீடு முடிந்தது",
        "triage_patient_msg": "மருத்துவ ஆலோசனையைப் பெற மருத்துவரைத் தொடர்பு கொள்ளவும்.",
        "triage_urgent_notice": "🚨 அவசர சிகிச்சை தேவைப்படுகிறது. உடனடியாக மருத்துவரை அணுகவும்.",
        "view_dashboard": "சுருக்கத் தகவல்களைக் காண்க →",
        "dashboard_title": "நோயாளி டாஷ்போர்டு",
        "ready_message": "அளவீடுகள், அறிகுறிகள் மற்றும் மதிப்பீடு முடிந்தது.",
        "back_to_home": "← முகப்புக்கு செல்",
        "male": "ஆண்",
        "female": "பெண்",
        "other": "மற்றவை",
    },
    "hi": {
        "welcome_title": "🏥 PRAVIX",
        "welcome_subtitle": "AI-संचालित 24×7 स्मार्ट स्वास्थ्य स्क्रीनिंग",
        "select_language": "अपनी भाषा चुनें",
        "continue": "जारी रखें",
        "new_patient": "🆕 नया मरीज़",
        "existing_patient": "🔍 पंजीकृत मरीज़",
        "emergency": "🚨 आपातकालीन",
        "enter_patient_id": "अपना मरीज़ आईडी दर्ज करें",
        "lookup": "खोजें",
        "patient_not_found": "मरीज़ नहीं मिला। कृपया अपना आईडी जाँचें।",
        "register_title": "मरीज़ पंजीकरण",
        "name": "पूरा नाम",
        "age": "उम्र",
        "gender": "लिंग",
        "contact": "संपर्क नंबर",
        "register": "पंजीकरण करें",
        "consent_title": "सहमति आवश्यक",
        "consent_intro": "कृपया निम्नलिखित के लिए सहमति दें:",
        "consent_data": "📋 मैं अपने स्वास्थ्य डेटा के संग्रह के लिए सहमत हूँ",
        "consent_voice": "🎙️ मैं लक्षण विश्लेषण के लिए आवाज़ प्रसंस्करण के लिए सहमत हूँ",
        "consent_tele": "📹 मैं टेलीमेडिसिन परामर्श के लिए सहमत हूँ",
        "consent_record": "🗂️ मैं अपने चिकित्सा रिकॉर्ड के भंडारण के लिए सहमत हूँ",
        "consent_all_required": "जारी रखने के लिए सभी सहमतियाँ आवश्यक हैं।",
        "submit_consent": "सहमति दें और जारी रखें",
        "registration_success": "पंजीकरण सफल!",
        "your_patient_id": "आपका मरीज़ आईडी",
        "save_id_note": "⚠️ कृपया यह आईडी सहेजें — भविष्य की यात्राओं के लिए आवश्यक होगा।",
        "proceed_screening": "स्क्रीनिंग के लिए आगे बढ़ें →",
        "vitals_title": "🩺 वाइटल्स जाँच",
        "vitals_subtitle": "कृपया अपने वर्तमान वाइटल्स दर्ज करें:",
        "temperature": "शरीर का तापमान (°C)",
        "pulse": "पल्स दर (bpm)",
        "spo2": "ऑक्सीजन स्तर (%)",
        "bp_sys": "सिस्टोलिक रक्तचाप (mmHg)",
        "bp_dia": "डायस्टोलिक रक्तचाप (mmHg)",
        "vitals_summary": "📋 जमा किए जाने वाले वाइटल्स का सारांश",
        "submit_vitals": "पुष्टि करें और वाइटल्स जमा करें",
        "vitals_success": "वाइटल्स सफलतापूर्वक दर्ज किए गए!",
        "symptoms_title": "🗣️ अपने लक्षणों का वर्णन करें",
        "symptoms_subtitle": "कृपया अपने शब्दों में अपने लक्षणों का वर्णन करें (आवाज़/पाठ इनपुट):",
        "symptoms_placeholder": "जैसे, मुझे 3 दिनों से बुखार है और तेज सिरदर्द है...",
        "submit_initial_symptoms": "लक्षणों का विश्लेषण करें और आगे बढ़ें",
        "ai_followup_title": "🤖 AI अनुवर्ती प्रश्न",
        "submit_answer": "उत्तर जमा करें",
        "complete_symptoms_btn": "स्वास्थ्य मूल्यांकन चलाएं →",
        "triage_title": "📋 स्क्रीनिंग मूल्यांकन पूर्ण",
        "triage_patient_msg": "कृपया परामर्श के लिए स्वास्थ्य पेशेवर से जुड़ें।",
        "triage_urgent_notice": "🚨 तत्काल देखभाल की आवश्यकता है। कृपया तुरंत परामर्श करें।",
        "view_dashboard": "डैशबोर्ड सारांश देखें →",
        "dashboard_title": "मरीज़ डैशबोर्ड",
        "ready_message": "वाइटल्स, लक्षण और मूल्यांकन पूरा हो गया है।",
        "back_to_home": "← होम पर वापस जाएं",
        "male": "पुरुष",
        "female": "महिला",
        "other": "अन्य",
    },
}


def t(key: str) -> str:
    """Get translated text for the current language."""
    lang = st.session_state.language
    return TRANSLATIONS.get(lang, TRANSLATIONS["en"]).get(key, key)


GENDER_MAP = {
    "en": {"Male": "male", "Female": "female", "Other": "other"},
    "ta": {"ஆண்": "male", "பெண்": "female", "மற்றவை": "other"},
    "hi": {"पुरुष": "male", "महिला": "female", "अन्य": "other"},
}


# =============================================================================
# SCREEN 1: Welcome + Language Selection
# =============================================================================
def screen_welcome():
    st.title(t("welcome_title"))
    st.subheader(t("welcome_subtitle"))
    st.divider()

    st.markdown(f"### {t('select_language')}")

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("English", use_container_width=True, type="primary"):
            st.session_state.language = "en"
            st.session_state.screen = "patient_type"
            st.rerun()
    with col2:
        if st.button("தமிழ்", use_container_width=True, type="primary"):
            st.session_state.language = "ta"
            st.session_state.screen = "patient_type"
            st.rerun()
    with col3:
        if st.button("हिन्दी", use_container_width=True, type="primary"):
            st.session_state.language = "hi"
            st.session_state.screen = "patient_type"
            st.rerun()


# =============================================================================
# SCREEN 2: New / Existing / Emergency
# =============================================================================
def screen_patient_type():
    st.title(t("welcome_title"))
    st.divider()

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button(t("new_patient"), use_container_width=True, type="primary"):
            st.session_state.screen = "register"
            st.session_state.is_emergency = False
            st.rerun()
    with col2:
        if st.button(t("existing_patient"), use_container_width=True):
            st.session_state.screen = "lookup"
            st.session_state.is_emergency = False
            st.rerun()
    with col3:
        if st.button(t("emergency"), use_container_width=True):
            st.session_state.screen = "register"
            st.session_state.is_emergency = True
            st.rerun()


# =============================================================================
# SCREEN: Existing Patient Lookup
# =============================================================================
def screen_lookup():
    st.title(t("welcome_title"))
    st.divider()

    patient_id_input = st.text_input(t("enter_patient_id"), key="lookup_id")

    if st.button(t("lookup"), type="primary"):
        if patient_id_input:
            try:
                resp = requests.get(f"{API_BASE}/patients/{patient_id_input}", timeout=5)
                if resp.status_code == 200:
                    data = resp.json()
                    st.session_state.patient_id = data["id"]
                    st.session_state.patient_name = data["name"]
                    st.session_state.screen = "vitals"
                    st.rerun()
                else:
                    st.error(t("patient_not_found"))
            except requests.ConnectionError:
                st.error("Cannot connect to backend. Is the server running?")

    if st.button(t("back_to_home")):
        st.session_state.screen = "welcome"
        st.rerun()


# =============================================================================
# SCREEN 3a: New Patient Registration Form
# =============================================================================
def screen_register():
    st.title(t("register_title"))
    if st.session_state.is_emergency:
        st.warning("🚨 EMERGENCY MODE — Minimal registration")
    st.divider()

    lang = st.session_state.language
    gender_options = list(GENDER_MAP.get(lang, GENDER_MAP["en"]).keys())

    with st.form("registration_form"):
        name = st.text_input(t("name"))
        age = st.number_input(t("age"), min_value=0, max_value=150, value=30)
        gender_label = st.selectbox(t("gender"), options=gender_options)
        contact = st.text_input(t("contact"))
        submitted = st.form_submit_button(t("register"), type="primary")

    if submitted:
        if not name.strip():
            st.error("Name is required." if lang == "en" else t("name"))
            return

        gender_value = GENDER_MAP.get(lang, GENDER_MAP["en"]).get(gender_label, "other")

        payload = {
            "name": name.strip(),
            "age": age,
            "gender": gender_value,
            "language_pref": lang,
            "contact": contact.strip() or None,
        }

        try:
            resp = requests.post(f"{API_BASE}/patients/register", json=payload, timeout=5)
            if resp.status_code == 201:
                data = resp.json()
                st.session_state.patient_id = data["id"]
                st.session_state.patient_name = data["name"]
                st.session_state.screen = "consent"
                st.rerun()
            else:
                st.error(f"Registration failed: {resp.text}")
        except requests.ConnectionError:
            st.error("Cannot connect to backend. Is the server running?")

    if st.button(t("back_to_home")):
        st.session_state.screen = "welcome"
        st.rerun()


# =============================================================================
# SCREEN 3b: Consent
# =============================================================================
def screen_consent():
    st.title(t("consent_title"))
    st.markdown(t("consent_intro"))
    st.divider()

    st.success(f"✅ {t('registration_success')}")
    st.markdown(
        f"### {t('your_patient_id')}: **{st.session_state.patient_id}**"
    )
    st.warning(t("save_id_note"))
    st.divider()

    consent_data = st.checkbox(t("consent_data"), key="c_data")
    consent_voice = st.checkbox(t("consent_voice"), key="c_voice")
    consent_tele = st.checkbox(t("consent_tele"), key="c_tele")
    consent_record = st.checkbox(t("consent_record"), key="c_record")

    all_granted = consent_data and consent_voice and consent_tele and consent_record

    if not all_granted:
        st.info(t("consent_all_required"))

    if st.button(t("submit_consent"), type="primary", disabled=not all_granted):
        pid = st.session_state.patient_id
        consent_types = [
            ("data_collection", consent_data),
            ("voice_processing", consent_voice),
            ("telemedicine", consent_tele),
            ("record_storage", consent_record),
        ]
        success = True
        for ctype, granted in consent_types:
            try:
                resp = requests.post(
                    f"{API_BASE}/patients/{pid}/consent",
                    json={"patient_id": pid, "consent_type": ctype, "granted": granted},
                    timeout=5,
                )
                if resp.status_code != 201:
                    st.error(f"Failed to record consent: {ctype}")
                    success = False
            except requests.ConnectionError:
                st.error("Cannot connect to backend.")
                success = False
                break

        if success:
            st.session_state.screen = "vitals"
            st.rerun()


# =============================================================================
# SCREEN 4: Vitals Entry (with Confirmation Preview)
# =============================================================================
def screen_vitals():
    st.title(t("vitals_title"))
    st.markdown(t("vitals_subtitle"))
    if st.session_state.is_emergency:
        st.error("🚨 EMERGENCY ACCESS MODE — Enter vitals immediately")
    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        temperature = st.number_input(t("temperature"), min_value=30.0, max_value=45.0, value=37.0, step=0.1)
        pulse = st.number_input(t("pulse"), min_value=30, max_value=220, value=75)
        spo2 = st.number_input(t("spo2"), min_value=0, max_value=100, value=98)
    with col2:
        bp_sys = st.number_input(t("bp_sys"), min_value=50, max_value=250, value=120)
        bp_dia = st.number_input(t("bp_dia"), min_value=30, max_value=150, value=80)

    st.divider()
    st.markdown(f"### {t('vitals_summary')}")
    st.info(
        f"🌡️ **{t('temperature')}:** {temperature:.1f} °C  \n"
        f"💓 **{t('pulse')}:** {pulse} bpm  \n"
        f"🫁 **{t('spo2')}:** {spo2} %  \n"
        f"🩸 **Blood Pressure:** {bp_sys} / {bp_dia} mmHg"
    )

    if st.button(t("submit_vitals"), type="primary", use_container_width=True):
        pid = st.session_state.patient_id
        if not pid:
            st.error("No active patient selected.")
            return

        payload = {
            "patient_id": pid,
            "temperature": float(temperature),
            "pulse": int(pulse),
            "spo2": int(spo2),
            "bp_systolic": int(bp_sys),
            "bp_diastolic": int(bp_dia),
        }

        try:
            resp = requests.post(f"{API_BASE}/vitals/", json=payload, timeout=5)
            if resp.status_code == 201:
                data = resp.json()
                st.session_state.latest_vitals_id = data["id"]
                st.success(t("vitals_success"))
                st.session_state.screen = "symptoms"
                st.rerun()
            elif resp.status_code == 422:
                st.error(f"Validation Error (422): Out of plausible clinical range. Details: {resp.text}")
            else:
                st.error(f"Failed to record vitals ({resp.status_code}): {resp.text}")
        except requests.ConnectionError:
            st.error("Cannot connect to backend API server.")

    if st.button(t("back_to_home")):
        st.session_state.screen = "welcome"
        st.rerun()


# =============================================================================
# SCREEN 5: Symptom Intake & AI Dynamic Questions
# =============================================================================
def screen_symptoms():
    st.title(t("symptoms_title"))
    st.markdown(t("symptoms_subtitle"))
    st.divider()

    pid = st.session_state.patient_id
    lang = st.session_state.language

    # 1. Initial Symptom Intake Form
    if not st.session_state.symptoms_recorded:
        with st.form("initial_symptom_form"):
            symptom_text = st.text_area(
                "Describe your symptoms (e.g. fever, cough, chest pain...)",
                placeholder=t("symptoms_placeholder"),
                height=120,
            )
            submitted = st.form_submit_button(t("submit_initial_symptoms"), type="primary")

        if submitted:
            if not symptom_text.strip():
                st.error("Please enter a description of your symptoms.")
                return

            payload = {
                "patient_id": pid,
                "symptom_text": symptom_text.strip(),
                "language": lang,
            }
            try:
                resp = requests.post(f"{API_BASE}/symptoms/", json=payload, timeout=5)
                if resp.status_code == 201:
                    st.session_state.symptoms_recorded = True
                    st.success("Symptoms analyzed by AI.")
                    st.rerun()
                else:
                    st.error(f"Failed to record symptoms: {resp.text}")
            except requests.ConnectionError:
                st.error("Cannot connect to backend server.")

    # 2. Dynamic Follow-Up Question Loop
    else:
        try:
            req_payload = {
                "asked_question_ids": st.session_state.asked_question_ids,
                "language": lang,
            }
            resp = requests.post(f"{API_BASE}/symptoms/{pid}/next-question", json=req_payload, timeout=5)
            if resp.status_code == 200:
                q_data = resp.json()

                if q_data["is_complete"] or q_data["question_id"] == "complete":
                    st.success("🎉 Symptom intake complete!")
                    if st.button(t("complete_symptoms_btn"), type="primary", use_container_width=True):
                        st.session_state.screen = "triage"
                        st.rerun()
                else:
                    st.markdown(f"### {t('ai_followup_title')}")
                    st.info(f"❓ **{q_data['question']}**")

                    with st.form("followup_form"):
                        answer_text = st.text_input("Your Answer / Additional Info")
                        ans_submitted = st.form_submit_button(t("submit_answer"), type="primary")

                    if ans_submitted:
                        if answer_text.strip():
                            requests.post(
                                f"{API_BASE}/symptoms/",
                                json={
                                    "patient_id": pid,
                                    "symptom_text": answer_text.strip(),
                                    "language": lang,
                                },
                                timeout=5,
                            )
                        st.session_state.asked_question_ids.append(q_data["question_id"])
                        st.rerun()

        except requests.ConnectionError:
            st.error("Cannot connect to backend server.")

    if st.button(t("back_to_home")):
        st.session_state.screen = "welcome"
        st.rerun()


# =============================================================================
# SCREEN 6: Clinical Triage Assessment (Patient-Facing)
# =============================================================================
def screen_triage():
    st.title(t("triage_title"))
    st.divider()

    pid = st.session_state.patient_id

    # Execute backend triage assessment if not already ran
    if not st.session_state.triage_assessed and pid:
        try:
            resp = requests.post(f"{API_BASE}/triage/assess", json={"patient_id": pid}, timeout=5)
            if resp.status_code == 201:
                st.session_state.triage_assessed = True
        except requests.ConnectionError:
            st.error("Cannot connect to backend triage service.")

    if st.session_state.is_emergency:
        st.error(t("triage_urgent_notice"))

    st.success(f"🏥 **{t('triage_patient_msg')}**")

    st.info("ℹ️ Your screening records have been securely packaged for your doctor's clinical review.")

    if st.button(t("view_dashboard"), type="primary", use_container_width=True):
        st.session_state.screen = "dashboard"
        st.rerun()

    if st.button(t("back_to_home")):
        st.session_state.screen = "welcome"
        st.rerun()


# =============================================================================
# SCREEN 7: Patient Dashboard
# =============================================================================
def screen_dashboard():
    st.title(t("dashboard_title"))
    st.divider()

    st.markdown(f"**{t('your_patient_id')}:** `{st.session_state.patient_id}`")
    st.markdown(f"**{t('name')}:** {st.session_state.patient_name}")

    if st.session_state.is_emergency:
        st.error("🚨 EMERGENCY — Emergency priority flow active.")

    st.success(t("ready_message"))

    # Fetch and display vital history
    pid = st.session_state.patient_id
    if pid:
        try:
            resp_v = requests.get(f"{API_BASE}/vitals/{pid}", timeout=5)
            if resp_v.status_code == 200:
                vitals_list = resp_v.json()
                if vitals_list:
                    st.markdown("### 📊 Recorded Vitals History")
                    for v in vitals_list:
                        st.info(
                            f"⏱️ **Recorded At:** {v['recorded_at']}\n\n"
                            f"• **Temp:** {v['temperature']}°C | "
                            f"**Pulse:** {v['pulse']} bpm | "
                            f"**SpO2:** {v['spo2']}% | "
                            f"**BP:** {v['bp_systolic']}/{v['bp_diastolic']} mmHg"
                        )
        except requests.ConnectionError:
            pass

        try:
            resp_s = requests.get(f"{API_BASE}/symptoms/{pid}", timeout=5)
            if resp_s.status_code == 200:
                symptom_list = resp_s.json()
                if symptom_list:
                    st.markdown("### 🗣️ Reported Symptoms History")
                    for s in symptom_list:
                        st.success(
                            f"⏱️ **Recorded At:** {s['recorded_at']}\n\n"
                            f"• **Input:** {s['symptom_text']}\n\n"
                            f"• **Duration:** {s['duration_days']} days | **Language:** {s['language']}"
                        )
        except requests.ConnectionError:
            pass

        try:
            resp_p = requests.get(f"{API_BASE}/medications/prescriptions/patient/{pid}", timeout=5)
            if resp_p.status_code == 200:
                presc_list = resp_p.json()
                if presc_list:
                    st.markdown("### 💊 Authorized Prescriptions & Dispensing Status")
                    for p in presc_list:
                        status_str = p['status'].upper()
                        if status_str == "DISPENSED":
                            status_badge = "✅ DISPENSED"
                            card = st.success
                        elif status_str == "AUTHORIZED":
                            status_badge = "📋 AUTHORIZED BY DOCTOR"
                            card = st.warning
                        else:
                            status_badge = "⏳ PENDING AUTHORIZATION"
                            card = st.info

                        with card(f"**{p['medication_name']}** ({p['strength']}) — `{status_badge}`"):
                            st.write(f"• **Dosage:** {p['dosage']}")
                            st.write(f"• **Duration:** {p['duration_days']} days | **Quantity:** {p['quantity']}")
                            st.write(f"• **Prescribing Doctor:** {p['doctor_name']}")
                            if p['instructions']:
                                st.write(f"• **Instructions:** {p['instructions']}")
        except requests.ConnectionError:
            pass

        st.divider()
        st.markdown("### 📄 Visit Complete — Download Medical Report")
        try:
            pdf_res = requests.get(f"{API_BASE}/reports/{pid}/pdf", timeout=10)
            if pdf_res.status_code == 200:
                st.download_button(
                    label="📥 Download Clinical Visit Summary (PDF)",
                    data=pdf_res.content,
                    file_name=f"pravix_report_patient_{pid}.pdf",
                    mime="application/pdf",
                    type="primary",
                )
        except requests.ConnectionError:
            st.caption("Backend offline for PDF report generation.")

    if st.button(t("back_to_home")):
        # Reset state
        st.session_state.screen = "welcome"
        st.session_state.patient_id = None
        st.session_state.patient_name = ""
        st.session_state.is_emergency = False
        st.session_state.latest_vitals_id = None
        st.session_state.asked_question_ids = []
        st.session_state.symptoms_recorded = False
        st.session_state.triage_assessed = False
        st.rerun()


# =============================================================================
# ROUTER
# =============================================================================
SCREENS = {
    "welcome": screen_welcome,
    "patient_type": screen_patient_type,
    "lookup": screen_lookup,
    "register": screen_register,
    "consent": screen_consent,
    "vitals": screen_vitals,
    "symptoms": screen_symptoms,
    "triage": screen_triage,
    "dashboard": screen_dashboard,
}

# Render the current screen
current_screen = st.session_state.get("screen", "welcome")
screen_fn = SCREENS.get(current_screen, screen_welcome)
screen_fn()
