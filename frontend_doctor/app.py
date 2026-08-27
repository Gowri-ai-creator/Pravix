"""
PRAVIX — Doctor Dashboard & Telemedicine Portal (Streamlit)

Doctor & Clinical Staff web application for managing triage queues, reviewing
auditable AI/rule-engine cases, and performing telemedicine consultation sessions.

Run with:
  streamlit run frontend_doctor/app.py --server.port 8502
"""

import streamlit as st
import requests

# --- Configuration ---
API_BASE = "http://localhost:8000"

# --- Page Configuration ---
st.set_page_config(
    page_title="PRAVIX — Doctor Portal",
    page_icon="👨‍⚕️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Initialize Session State ---
if "token" not in st.session_state:
    st.session_state.token = None
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "selected_patient_id" not in st.session_state:
    st.session_state.selected_patient_id = None
if "active_session_id" not in st.session_state:
    st.session_state.active_session_id = None


# =============================================================================
# SCREEN 1: Doctor Login
# =============================================================================
def screen_login():
    st.markdown("# 👨‍⚕️ PRAVIX — Doctor & Clinical Portal")
    st.markdown("### Clinical Staff Authentication")
    st.divider()

    col1, col2 = st.columns([1, 1])

    with col1:
        st.info("💡 **Demo Doctor Credentials:**\n\n• **Username:** `doctor1`\n• **Password:** `doctor123`")
        with st.form("doctor_login_form"):
            username = st.text_input("Username / Email", value="doctor1")
            password = st.text_input("Password", type="password", value="doctor123")
            login_submitted = st.form_submit_button("Sign In to Portal", type="primary", use_container_width=True)

        if login_submitted:
            try:
                resp = requests.post(
                    f"{API_BASE}/auth/login",
                    data={"username": username.strip(), "password": password.strip()},
                    timeout=5,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    st.session_state.token = data["access_token"]
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    st.success("Authentication successful!")
                    st.rerun()
                else:
                    st.error("Invalid doctor username or password.")
            except requests.ConnectionError:
                st.error("Cannot connect to PRAVIX API server. Ensure backend is running on port 8000.")

    with col2:
        st.markdown(
            "#### 🏥 PRAVIX Clinical Decision Support Features\n"
            "• **Priority Queueing:** Automatic RED / YELLOW / GREEN classification\n"
            "• **Auditable Rule Trace:** Review exact clinical parameters triggering alerts\n"
            "• **Telemedicine Workflow:** Live video placeholder, consultation controls, & decision routing\n"
            "• **Human-in-the-Loop:** Doctor-authorized medication & prescription safety"
        )


# =============================================================================
# SCREEN 2: Triage Queue Dashboard
# =============================================================================
def screen_queue_dashboard():
    st.sidebar.markdown(f"### 👨‍⚕️ Welcome, {st.session_state.username}")
    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.token = None
        st.session_state.selected_patient_id = None
        st.session_state.active_session_id = None
        st.rerun()

    st.markdown("# 📊 Clinical Triage Queue")
    st.markdown("Patients ordered strictly by priority: **RED (Emergency)** → **YELLOW (Moderate)** → **GREEN (Routine)**")
    st.divider()

    # Check for active emergency alerts (Bypasses normal queue)
    try:
        emerg_resp = requests.get(f"{API_BASE}/doctors/emergency-alerts", timeout=3)
        if emerg_resp.status_code == 200:
            emerg_alerts = emerg_resp.json()
            if emerg_alerts:
                st.error(f"🚨 **CRITICAL EMERGENCY ALERTS ({len(emerg_alerts)})** — IMMEDIATE ATTENTION REQUIRED")
                for ea in emerg_alerts:
                    st.warning(
                        f"🚨 **EMERGENCY PATIENT #{ea['patient_id']}** — **{ea['patient_name']}** ({ea['age']} yrs, {ea['gender']})  \n"
                        f"**Primary Cause:** `{ea['reason']}` | **Time:** `{ea['created_at']}`"
                    )
                    ca1, ca2, _ = st.columns([1, 1, 2])
                    with ca1:
                        if st.button(f"✅ Acknowledge Alert #{ea['id']}", key=f"ack_{ea['id']}"):
                            requests.patch(f"{API_BASE}/doctors/emergency-alerts/{ea['id']}/acknowledge")
                            st.rerun()
                    with ca2:
                        if st.button(f"🚨 OPEN CASE #{ea['patient_id']}", key=f"open_emerg_{ea['patient_id']}", type="primary"):
                            requests.patch(f"{API_BASE}/doctors/emergency-alerts/{ea['id']}/acknowledge")
                            st.session_state.selected_patient_id = ea['patient_id']
                            st.rerun()
                st.divider()
    except requests.ConnectionError:
        pass

    try:
        resp = requests.get(f"{API_BASE}/doctors/queue", timeout=5)
        if resp.status_code == 200:
            queue_data = resp.json()

            red_count = sum(1 for p in queue_data if p["risk_level"] == "RED")
            yellow_count = sum(1 for p in queue_data if p["risk_level"] == "YELLOW")
            green_count = sum(1 for p in queue_data if p["risk_level"] == "GREEN")

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("🚨 Emergency (RED)", red_count)
            m2.metric("⚠️ Moderate (YELLOW)", yellow_count)
            m3.metric("🟢 Routine (GREEN)", green_count)
            m4.metric("📋 Total Patients in Queue", len(queue_data))

            st.divider()
            st.markdown("### Patient Queue List")

            if not queue_data:
                st.info("No active patient cases in the queue.")

            for item in queue_data:
                risk = item["risk_level"]
                pid = item["patient_id"]

                if risk == "RED":
                    card_type = st.error
                    badge = "🚨 RED (EMERGENCY)"
                elif risk == "YELLOW":
                    card_type = st.warning
                    badge = "⚠️ YELLOW (MODERATE)"
                else:
                    card_type = st.success
                    badge = "🟢 GREEN (ROUTINE)"

                with card_type(f"**Patient ID:** #{pid} | **Name:** {item['name']} | **Age:** {item['age']} | **Gender:** {item['gender']}"):
                    c1, c2, c3 = st.columns([2, 3, 2])
                    with c1:
                        st.markdown(f"**Risk Level:** `{badge}`")
                        st.markdown(f"**Triage Time:** `{item['triage_timestamp']}`")
                    with c2:
                        st.markdown(f"**Primary Clinical Trigger:**  \n*{item['primary_reason']}*")
                    with c3:
                        if st.button(f"🔎 Review Case #{pid}", key=f"btn_{pid}", type="primary"):
                            st.session_state.selected_patient_id = pid
                            st.rerun()

        else:
            st.error(f"Failed to fetch queue: {resp.text}")
    except requests.ConnectionError:
        st.error("Cannot connect to PRAVIX backend server.")


# =============================================================================
# SCREEN 3: Clinical Case Review & Telemedicine Portal
# =============================================================================
def screen_case_detail():
    pid = st.session_state.selected_patient_id

    st.sidebar.markdown(f"### 👨‍⚕️ Welcome, {st.session_state.username}")
    if st.sidebar.button("← Return to Queue"):
        st.session_state.selected_patient_id = None
        st.session_state.active_session_id = None
        st.rerun()

    st.markdown(f"# 🩺 Telemedicine & Case Review — Patient #{pid}")
    st.divider()

    try:
        resp = requests.get(f"{API_BASE}/doctors/case/{pid}", timeout=5)
        if resp.status_code == 200:
            case_data = resp.json()
            patient = case_data["patient"]
            triage = case_data.get("triage")
            vitals = case_data.get("vitals", [])
            symptoms = case_data.get("symptoms", [])
            ai_ass = case_data.get("ai_assessment")
            actions = case_data.get("action_history", [])

            # Patient header
            c1, c2, c3 = st.columns(3)
            c1.markdown(f"**Name:** {patient['name']}")
            c1.markdown(f"**Age / Gender:** {patient['age']} / {patient['gender']}")
            c2.markdown(f"**Contact:** {patient['contact'] or 'N/A'}")
            c2.markdown(f"**Preferred Language:** {patient['language_pref'].upper()}")

            if triage:
                risk_val = triage["risk_level"]
                if risk_val == "RED":
                    c3.error("🚨 **Triage Status:** RED (CRITICAL)")
                elif risk_val == "YELLOW":
                    c3.warning("⚠️ **Triage Status:** YELLOW (MODERATE)")
                else:
                    c3.success("🟢 **Triage Status:** GREEN (ROUTINE)")

            st.divider()

            # --- Telemedicine Video Stream & Session Panel ---
            st.markdown("## 📹 Telemedicine Consultation Session")

            # Check if there is an active session for this patient
            active_check = requests.get(f"{API_BASE}/telemedicine/patient/{pid}/active-session", timeout=5)
            has_active = False
            session_info = None
            if active_check.status_code == 200:
                active_res = active_check.json()
                has_active = active_res.get("has_active_session", False)
                session_info = active_res.get("session")

            if not has_active:
                st.info("No active telemedicine session in progress for this patient.")
                if st.button("📞 Start Telemedicine Consultation", type="primary"):
                    # Create session
                    create_resp = requests.post(
                        f"{API_BASE}/telemedicine/session",
                        json={"patient_id": pid, "notes": "Initiated from Doctor Portal"},
                        timeout=5,
                    )
                    if create_resp.status_code == 201:
                        sess_id = create_resp.json()["id"]
                        # Start session
                        start_resp = requests.patch(f"{API_BASE}/telemedicine/session/{sess_id}/start", timeout=5)
                        if start_resp.status_code == 200:
                            st.session_state.active_session_id = sess_id
                            st.success(f"Telemedicine Session #{sess_id} Started!")
                            st.rerun()
            else:
                sess_id = session_info["id"]
                st.session_state.active_session_id = sess_id

                # Video Feed UI Placeholder Box
                with st.container():
                    st.error(f"🟢 **LIVE SESSION ACTIVE** | Session ID: #{sess_id} | Status: `{session_info['status'].upper()}`")

                    v_col1, v_col2 = st.columns(2)
                    with v_col1:
                        st.markdown(
                            "##### 🎥 Patient Camera Feed (Remote)\n"
                            "```\n"
                            "+-----------------------------------+\n"
                            "|                                   |\n"
                            "|     [ 👤 PATIENT STREAM LIVE ]    |\n"
                            "|                                   |\n"
                            "|  Audio: ON 🔊 | Resolution: 1080p |\n"
                            "+-----------------------------------+\n"
                            "```"
                        )
                    with v_col2:
                        st.markdown(
                            "##### 🩺 Doctor Local Preview\n"
                            "```\n"
                            "+-----------------------------------+\n"
                            "|                                   |\n"
                            "|      [ 👨‍⚕️ DOCTOR FEED ACTIVE ]   |\n"
                            "|                                   |\n"
                            "|  Mic: ON 🎙️ | Cam: ON 📹           |\n"
                            "+-----------------------------------+\n"
                            "```"
                        )

                    # Controls bar
                    ctrl1, ctrl2, ctrl3, ctrl4 = st.columns(4)
                    ctrl1.button("🎙️ Mute / Unmute Mic")
                    ctrl2.button("📹 Toggle Camera")
                    ctrl3.button("🖥️ Share Screen")
                    ctrl4.info("⏱️ Call Duration: `04:12`")

                st.divider()
                st.markdown("### 📋 Conclude Telemedicine Session & Record Decision")
                with st.form("close_session_form"):
                    decision = st.selectbox(
                        "Clinical Decision",
                        options=[
                            ("MEDICATION", "💊 Prescription / Medication Needed"),
                            ("ADVICE", "🗣️ Clinical Advice Provided (Case Resolved)"),
                            ("REFERRAL", "🏥 Specialist Referral Recommended"),
                        ],
                        format_func=lambda x: x[1],
                    )
                    decision_notes = st.text_area("Consultation Summary / Clinical Decision Notes", height=100)
                    close_submit = st.form_submit_button("Conclude & Complete Session", type="primary")

                if close_submit:
                    decision_code = decision[0]
                    close_resp = requests.patch(
                        f"{API_BASE}/telemedicine/session/{sess_id}/close",
                        json={"doctor_decision": decision_code, "notes": decision_notes.strip() or None},
                        timeout=5,
                    )
                    if close_resp.status_code == 200:
                        res_data = close_resp.json()
                        st.session_state.active_session_id = None
                        st.success(f"Session #{sess_id} Concluded with Decision: **{decision_code}** ({res_data['next_step']})")
                        st.rerun()
                    else:
                        st.error(f"Failed to close session: {close_resp.text}")

            st.divider()

            # --- Clinical Data Columns ---
            left_col, right_col = st.columns([1, 1])

            with left_col:
                st.markdown("### 📊 Latest Vital Signs")
                if vitals:
                    latest_v = vitals[0]
                    v1, v2, v3, v4 = st.columns(4)
                    v1.metric("Temp (°C)", f"{latest_v['temperature']}")
                    v2.metric("Pulse (bpm)", f"{latest_v['pulse']}")
                    v3.metric("SpO2 (%)", f"{latest_v['spo2']}")
                    v4.metric("BP (mmHg)", f"{latest_v['bp_systolic']}/{latest_v['bp_diastolic']}")
                else:
                    st.warning("No vitals recorded.")

                st.markdown("### 🗣️ Patient Symptoms & NLP Analysis")
                if symptoms:
                    for s in symptoms:
                        st.info(
                            f"**Raw Text:** {s['symptom_text']}  \n"
                            f"**Duration:** {s['duration_days']} days | **Language:** {s['language']}"
                        )
                else:
                    st.warning("No symptoms recorded.")

                if ai_ass:
                    st.markdown("### 🤖 AI Summary")
                    st.success(f"*{ai_ass['clinical_summary']}*")

            with right_col:
                st.markdown("### 🔍 Auditable Rule Trace")
                if triage and triage.get("rule_trace"):
                    trace = triage["rule_trace"]
                    with st.expander("Show Fired Clinical Rules", expanded=True):
                        st.write(f"**Primary Reason:** {trace.get('primary_reason')}")
                        st.write(f"**All Fired Rules:** {trace.get('fired_rules', [])}")
                        st.write(f"**Evaluated Vitals:** {trace.get('evaluated_vitals', {})}")

                st.markdown("### 💊 Prescribe & Authorize Medication")
                with st.expander("➕ Create & Authorize New Prescription", expanded=True):
                    try:
                        med_resp = requests.get(f"{API_BASE}/medications/", timeout=5)
                        if med_resp.status_code == 200:
                            med_catalog = med_resp.json()
                            med_options = {f"{m['name']} ({m['strength']})": m['id'] for m in med_catalog}

                            with st.form("prescribe_form"):
                                selected_med_name = st.selectbox("Select Medication", options=list(med_options.keys()))
                                dosage_input = st.text_input("Dosage", value="500mg twice daily after meals")
                                duration_input = st.number_input("Duration (Days)", min_value=1, max_value=30, value=5)
                                quantity_input = st.number_input("Quantity", min_value=1, max_value=100, value=10)
                                instructions_input = st.text_input("Instructions / Notes", value="Take with warm water")
                                prescribe_submitted = st.form_submit_button("✍️ Authorize & Issue Prescription", type="primary")

                            if prescribe_submitted:
                                selected_med_id = med_options[selected_med_name]
                                # Step 1: Create Prescription (PENDING) with doctor_id=1
                                p_res = requests.post(
                                    f"{API_BASE}/medications/prescribe",
                                    json={
                                        "patient_id": pid,
                                        "doctor_id": 1,
                                        "medication_id": selected_med_id,
                                        "dosage": dosage_input.strip(),
                                        "duration_days": int(duration_input),
                                        "quantity": int(quantity_input),
                                        "instructions": instructions_input.strip() or None,
                                    },
                                    timeout=5,
                                )
                                if p_res.status_code == 201:
                                    presc_id = p_res.json()["id"]
                                    # Step 2: Authorize
                                    auth_res = requests.patch(
                                        f"{API_BASE}/medications/prescribe/{presc_id}/authorize",
                                        json={"doctor_id": 1},
                                        timeout=5,
                                    )
                                    if auth_res.status_code == 200:
                                        st.success(f"Prescription #{presc_id} Created & Authorized by Doctor!")
                                        st.rerun()
                                    else:
                                        st.error(f"Failed to authorize: {auth_res.text}")
                                else:
                                    st.error(f"Prescription creation failed: {p_res.text}")
                    except requests.ConnectionError:
                        st.error("Cannot load medication catalog from backend.")

                # List active patient prescriptions
                try:
                    p_list_res = requests.get(f"{API_BASE}/medications/prescriptions/patient/{pid}", timeout=5)
                    if p_list_res.status_code == 200:
                        patient_prescs = p_list_res.json()
                        if patient_prescs:
                            st.markdown("#### Patient Prescriptions")
                            for pr in patient_prescs:
                                p_stat = pr["status"].upper()
                                if p_stat == "DISPENSED":
                                    badge_str = "✅ DISPENSED"
                                elif p_stat == "AUTHORIZED":
                                    badge_str = "📋 AUTHORIZED"
                                else:
                                    badge_str = "⏳ PENDING"

                                st.write(f"• **{pr['medication_name']}** ({pr['strength']}) — `{badge_str}`")
                                st.caption(f"Dosage: {pr['dosage']} | Qty: {pr['quantity']} | Prescribed by: {pr['doctor_name']}")
                                if p_stat == "AUTHORIZED":
                                    if st.button(f"📦 Simulate Dispensing #{pr['id']}", key=f"disp_{pr['id']}"):
                                        d_res = requests.patch(f"{API_BASE}/medications/prescribe/{pr['id']}/dispense", timeout=5)
                                        if d_res.status_code == 200:
                                            st.success(f"Prescription #{pr['id']} Dispensed!")
                                            st.rerun()
                except requests.ConnectionError:
                    pass

                st.markdown("### 📜 Action Log")
                if actions:
                    for a in actions:
                        st.caption(f"⏱️ **{a['timestamp']}** — `{a['action_type']}`: {a['notes'] or ''}")
                else:
                    st.caption("No doctor actions recorded yet.")

        else:
            st.error(f"Case data not found ({resp.status_code}).")
    except requests.ConnectionError:
        st.error("Cannot connect to backend server.")


# =============================================================================
# ROUTER
# =============================================================================
if not st.session_state.logged_in:
    screen_login()
elif st.session_state.selected_patient_id is not None:
    screen_case_detail()
else:
    screen_queue_dashboard()
