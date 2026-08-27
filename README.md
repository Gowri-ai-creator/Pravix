# PRAVIX — AI-Powered 24×7 Smart Healthcare Screening System

## Overview

PRAVIX provides patients with a 24×7 self-service health screening experience. It collects patient data (vitals + voice-reported symptoms), runs AI-assisted analysis, classifies risk (Green/Yellow/Red), and routes patients into a telemedicine flow with a doctor.

**PRAVIX is a clinical decision-support tool, not an autonomous doctor.**

### Non-Negotiable Rule
> AI does NOT directly prescribe or dispense medication.
> `AI → Assessment → Telemedicine → Doctor Review → Doctor Authorization → Medication`
> Every prescription/medication record **must** have a `doctor_id` and `authorization_id` before it can be marked "authorized."

## Technology Stack

| Layer | Technology |
|---|---|
| Patient Prototype UI | Python + Streamlit |
| Backend | Python + FastAPI |
| Database (Prototype) | SQLite + SQLAlchemy |
| AI / NLP | Python (STT, NLP symptom extraction) |
| Authentication | JWT-based |
| API Style | REST |
| Testing | Pytest |

## Supported Languages

- Tamil (தமிழ்)
- English
- Hindi (हिन्दी)

## Project Structure

```
pravix/
├── backend/           # FastAPI backend
├── frontend_patient/  # Streamlit patient app
├── frontend_doctor/   # Streamlit doctor dashboard
├── ai_service/        # AI/NLP modules
├── tests/             # Pytest test suite
└── docs/              # Documentation
```

## Quick Start

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows

# 2. Install dependencies
pip install -r backend/requirements.txt

# 3. Start the backend
uvicorn backend.app.main:app --reload

# 4. Start the patient UI
streamlit run frontend_patient/app.py

# 5. Start the doctor dashboard
streamlit run frontend_doctor/app.py
```

## Development Phases

- [x] Phase 1: Project Scaffolding
- [ ] Phase 2: Database Models
- [ ] Phase 3: Authentication (JWT)
- [ ] Phase 4: Patient Registration API + UI
- [ ] Phase 5: Vitals Entry
- [ ] Phase 6: Symptom Collection + AI Extraction
- [ ] Phase 7: Triage Engine
- [ ] Phase 8: Doctor Dashboard
- [ ] Phase 9: Telemedicine Placeholder
- [ ] Phase 10: Medication Authorization
- [ ] Phase 11: Medical Records + Reports
- [ ] Phase 12: Emergency Alert Flow
- [ ] Phase 13: Integration
- [ ] Phase 14: Testing
- [ ] Phase 15: Voice STT/TTS (Future)

## License

Proprietary — All rights reserved.
