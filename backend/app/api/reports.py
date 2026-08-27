"""
PRAVIX API — Medical Record Aggregation & PDF Report Generation

Aggregates a patient's entire medical record (vitals, symptoms, triage trace,
consultation actions, and authorized prescriptions) and generates structured JSON
and downloadable PDF reports.
"""

from io import BytesIO
from typing import Dict, Any, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

from backend.app.db.database import get_db
from backend.app.models.patient import Patient, PatientConsent
from backend.app.models.clinical import (
    VitalRecord, SymptomRecord, AIAssessment, TriageResult,
    Doctor, Consultation, DoctorAction
)
from backend.app.models.medication import Medication, Prescription


router = APIRouter(prefix="/reports", tags=["Reports"])


# =============================================================================
# DATA AGGREGATION HELPER
# =============================================================================

def aggregate_patient_record(db: Session, patient_id: int) -> Dict[str, Any]:
    """
    Collect all patient history: profile, consents, vitals, symptoms, AI assessment,
    triage result, consultations, actions, and prescriptions.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found."
        )

    # 1. Consents
    consents = db.query(PatientConsent).filter(PatientConsent.patient_id == patient_id).all()
    consent_list = [
        {"type": c.consent_type, "granted": c.granted, "timestamp": str(c.timestamp)}
        for c in consents
    ]

    # 2. Vitals
    vitals = (
        db.query(VitalRecord)
        .filter(VitalRecord.patient_id == patient_id)
        .order_by(VitalRecord.recorded_at.desc())
        .all()
    )
    vitals_list = [
        {
            "id": v.id,
            "temperature": v.temperature,
            "pulse": v.pulse,
            "spo2": v.spo2,
            "bp_systolic": v.bp_systolic,
            "bp_diastolic": v.bp_diastolic,
            "recorded_at": str(v.recorded_at),
        }
        for v in vitals
    ]

    # 3. Symptoms
    symptoms = (
        db.query(SymptomRecord)
        .filter(SymptomRecord.patient_id == patient_id)
        .order_by(SymptomRecord.recorded_at.desc())
        .all()
    )
    symptoms_list = [
        {
            "id": s.id,
            "symptom_text": s.symptom_text,
            "extracted_symptoms": s.extracted_symptoms,
            "duration_days": s.duration_days,
            "language": s.language,
            "recorded_at": str(s.recorded_at),
        }
        for s in symptoms
    ]

    # 4. AI Assessment
    ai_ass = (
        db.query(AIAssessment)
        .filter(AIAssessment.patient_id == patient_id)
        .order_by(AIAssessment.created_at.desc())
        .first()
    )
    ai_summary = ai_ass.clinical_summary if ai_ass else "No AI summary generated."

    # 5. Triage Result
    triage = (
        db.query(TriageResult)
        .filter(TriageResult.patient_id == patient_id)
        .order_by(TriageResult.created_at.desc())
        .first()
    )
    triage_info = None
    if triage:
        risk_val = triage.risk_level.value if hasattr(triage.risk_level, "value") else str(triage.risk_level)
        triage_info = {
            "risk_level": risk_val,
            "primary_reason": (triage.rule_trace or {}).get("primary_reason", "Standard Evaluation"),
            "rule_trace": triage.rule_trace,
            "assessed_at": str(triage.created_at),
        }

    # 6. Consultations & Doctor Actions
    consultations = (
        db.query(Consultation)
        .filter(Consultation.patient_id == patient_id)
        .order_by(Consultation.started_at.desc())
        .all()
    )
    consultation_list = []
    for c in consultations:
        doc = db.query(Doctor).filter(Doctor.id == c.doctor_id).first()
        consultation_list.append({
            "id": c.id,
            "doctor_name": doc.name if doc else f"Doctor #{c.doctor_id}",
            "status": c.status.value if hasattr(c.status, "value") else str(c.status),
            "doctor_decision": getattr(c, "doctor_decision", None),
            "notes": c.notes,
            "started_at": str(c.started_at) if c.started_at else None,
            "ended_at": str(c.ended_at) if c.ended_at else None,
        })

    # 7. Prescriptions
    prescriptions = (
        db.query(Prescription)
        .filter(Prescription.patient_id == patient_id)
        .order_by(Prescription.timestamp.desc())
        .all()
    )
    prescription_list = []
    for p in prescriptions:
        med = db.query(Medication).filter(Medication.id == p.medicine_id).first()
        doc = db.query(Doctor).filter(Doctor.id == p.doctor_id).first()
        prescription_list.append({
            "id": p.id,
            "medication_name": med.name if med else "Unknown",
            "strength": med.strength if med else "",
            "dose": p.dose,
            "duration": p.duration,
            "quantity": p.quantity,
            "status": p.status.value if hasattr(p.status, "value") else str(p.status),
            "doctor_name": doc.name if doc else f"Doctor #{p.doctor_id}",
            "prescribed_at": str(p.timestamp),
        })

    return {
        "patient_id": patient.id,
        "name": patient.name,
        "age": patient.age,
        "gender": patient.gender or "Unspecified",
        "phone_number": patient.contact or "N/A",
        "registered_at": str(patient.created_at),
        "report_generated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        "consents": consent_list,
        "latest_vitals": vitals_list[0] if vitals_list else None,
        "vitals_history": vitals_list,
        "symptoms": symptoms_list,
        "ai_summary": ai_summary,
        "triage": triage_info,
        "consultations": consultation_list,
        "prescriptions": prescription_list,
    }


# =============================================================================
# ENDPOINTS
# =============================================================================

@router.get("/{patient_id}", response_model=Dict[str, Any])
async def get_patient_report_json(
    patient_id: int,
    db: Session = Depends(get_db),
):
    """
    Get aggregated JSON medical record for a patient.
    """
    from backend.app.services.audit_service import log_audit
    log_audit(db, action="GENERATED_REPORT_JSON", target_table="patients", target_id=patient_id)
    return aggregate_patient_record(db, patient_id)


@router.get("/{patient_id}/pdf")
async def get_patient_report_pdf(
    patient_id: int,
    db: Session = Depends(get_db),
):
    """
    Generate downloadable PDF medical visit report for a patient using ReportLab.
    """
    from backend.app.services.audit_service import log_audit
    log_audit(db, action="GENERATED_REPORT_PDF", target_table="patients", target_id=patient_id)
    data = aggregate_patient_record(db, patient_id)

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = getSampleStyleSheet()

    # Custom Palette
    COLOR_PRIMARY = colors.HexColor("#0F172A")    # Deep Navy
    COLOR_SECONDARY = colors.HexColor("#0284C7")  # Cyan Blue
    COLOR_BORDER = colors.HexColor("#CBD5E1")     # Light Grey
    COLOR_BG_LIGHT = colors.HexColor("#F8FAFC")   # Soft Grey Background

    # Custom Typography Styles
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=20,
        leading=24,
        textColor=COLOR_PRIMARY,
        alignment=TA_LEFT,
        fontName="Helvetica-Bold",
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=COLOR_SECONDARY,
        alignment=TA_LEFT,
        fontName="Helvetica-Bold",
    )
    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        leading=16,
        textColor=COLOR_PRIMARY,
        spaceBefore=10,
        spaceAfter=6,
        fontName="Helvetica-Bold",
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#334155"),
    )

    story = []

    # Title & Subtitle Header
    story.append(Paragraph("🏥 PRAVIX Healthcare System", title_style))
    story.append(Paragraph("SMART AI SCREENING & CLINICAL VISIT REPORT", subtitle_style))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=COLOR_SECONDARY, spaceBefore=0, spaceAfter=10))

    # Patient Demographic Box
    patient_info_data = [
        [
            Paragraph(f"<b>Patient Name:</b> {data['name']}", body_style),
            Paragraph(f"<b>Patient ID:</b> #{data['patient_id']}", body_style),
        ],
        [
            Paragraph(f"<b>Age / Gender:</b> {data['age']} yrs / {data['gender']}", body_style),
            Paragraph(f"<b>Report Generated:</b> {data['report_generated_at']}", body_style),
        ],
        [
            Paragraph(f"<b>Phone:</b> {data['phone_number']}", body_style),
            Paragraph(f"<b>Registered Date:</b> {data['registered_at'][:10]}", body_style),
        ],
    ]
    patient_table = Table(patient_info_data, colWidths=[270, 270])
    patient_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), COLOR_BG_LIGHT),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('BOX', (0, 0), (-1, -1), 1, COLOR_BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(patient_table)
    story.append(Spacer(1, 12))

    # Section 1: Vital Signs Summary
    story.append(Paragraph("1. Vital Signs Measurement Summary", section_style))
    latest_v = data.get("latest_vitals")
    if latest_v:
        vitals_table_data = [
            ["Metric", "Value", "Clinical Reference Range", "Status"],
            ["Body Temperature", f"{latest_v['temperature']} °C", "36.5 — 37.5 °C", "Normal" if 36.0 <= latest_v['temperature'] <= 37.8 else "Abnormal"],
            ["Pulse Rate", f"{latest_v['pulse']} bpm", "60 — 100 bpm", "Normal" if 60 <= latest_v['pulse'] <= 100 else "Attention"],
            ["Oxygen Saturation (SpO2)", f"{latest_v['spo2']} %", "95 — 100 %", "Normal" if latest_v['spo2'] >= 95 else "Hypoxia Alert"],
            ["Blood Pressure (Systolic/Diastolic)", f"{latest_v['bp_systolic']} / {latest_v['bp_diastolic']} mmHg", "120/80 mmHg", "Normal" if latest_v['bp_systolic'] <= 130 else "Elevated"],
        ]
        v_table = Table(vitals_table_data, colWidths=[160, 110, 160, 110])
        v_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), COLOR_PRIMARY),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('GRID', (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ('PADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(v_table)
    else:
        story.append(Paragraph("<i>No vital signs recorded during visit.</i>", body_style))

    story.append(Spacer(1, 10))

    # Section 2: Reported Symptoms & AI Assessment
    story.append(Paragraph("2. Symptoms Intake & AI NLP Extraction", section_style))
    if data["symptoms"]:
        sym_text_list = [f"• {s['symptom_text']} (Duration: {s['duration_days']} days)" for s in data["symptoms"]]
        story.append(Paragraph("<br/>".join(sym_text_list), body_style))
    else:
        story.append(Paragraph("<i>No symptoms reported.</i>", body_style))

    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>AI Clinical NLP Assessment:</b> <i>{data['ai_summary']}</i>", body_style))
    story.append(Spacer(1, 10))

    # Section 3: Triage Classification
    story.append(Paragraph("3. Deterministic Clinical Triage Assessment", section_style))
    t_info = data.get("triage")
    if t_info:
        risk = t_info["risk_level"]
        risk_color = colors.HexColor("#EF4444") if risk == "RED" else (colors.HexColor("#EAB308") if risk == "YELLOW" else colors.HexColor("#22C55E"))
        triage_table_data = [
            [
                Paragraph(f"<b>Triage Risk Classification:</b> <font color='{risk_color.hexval()}'><b>{risk}</b></font>", body_style),
                Paragraph(f"<b>Primary Trigger:</b> {t_info['primary_reason']}", body_style),
            ]
        ]
        t_table = Table(triage_table_data, colWidths=[270, 270])
        t_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), COLOR_BG_LIGHT),
            ('BOX', (0, 0), (-1, -1), 1, COLOR_BORDER),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t_table)
    else:
        story.append(Paragraph("<i>Triage assessment pending.</i>", body_style))

    story.append(Spacer(1, 10))

    # Section 4: Doctor Consultation Summary
    story.append(Paragraph("4. Licensed Doctor Consultation & Telemedicine Summary", section_style))
    if data["consultations"]:
        for c in data["consultations"]:
            doc_text = (
                f"<b>Attending Doctor:</b> {c['doctor_name']} | "
                f"<b>Decision:</b> {c['doctor_decision'] or 'Consultation Logged'}<br/>"
                f"<b>Clinical Notes:</b> {c['notes'] or 'No additional notes entered.'}"
            )
            story.append(Paragraph(doc_text, body_style))
            story.append(Spacer(1, 4))
    else:
        story.append(Paragraph("<i>No consultation sessions logged yet.</i>", body_style))

    story.append(Spacer(1, 10))

    # Section 5: Prescriptions & Dispensing Status
    story.append(Paragraph("5. Doctor Authorized Prescriptions", section_style))
    if data["prescriptions"]:
        presc_table_data = [["Medication", "Strength", "Dose", "Duration", "Qty", "Status", "Doctor"]]
        for p in data["prescriptions"]:
            presc_table_data.append([
                p["medication_name"],
                p["strength"],
                p["dose"],
                p["duration"],
                str(p["quantity"]),
                p["status"].upper(),
                p["doctor_name"],
            ])
        p_table = Table(presc_table_data, colWidths=[110, 60, 110, 60, 40, 75, 85])
        p_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), COLOR_SECONDARY),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8.5),
            ('GRID', (0, 0), (-1, -1), 0.5, COLOR_BORDER),
            ('PADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(p_table)
    else:
        story.append(Paragraph("<i>No medications prescribed.</i>", body_style))

    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="100%", thickness=1, color=COLOR_BORDER, spaceBefore=0, spaceAfter=8))
    
    footer_text = (
        "<b>CLINICAL DISCLAIMER & GUARDRAIL CONFIRMATION:</b><br/>"
        "This report is generated by the PRAVIX Smart Healthcare System under human-in-the-loop medical supervision. "
        "All medication authorizations and triage approvals are verified by a licensed medical practitioner. "
        "For clinical emergencies, consult a local hospital immediately."
    )
    story.append(Paragraph(footer_text, ParagraphStyle("Footer", parent=styles["Normal"], fontSize=7.5, leading=10, textColor=colors.HexColor("#64748B"))))

    # Build PDF
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=pravix_report_patient_{patient_id}.pdf"
        },
    )
