# PRAVIX Schemas Package

from backend.app.schemas.user import UserCreate, UserOut, Token, TokenData
from backend.app.schemas.patient import (
    PatientCreate, PatientUpdate, PatientOut,
    ConsentCreate, ConsentOut,
    MedicalHistoryCreate, MedicalHistoryOut,
    AllergyCreate, AllergyOut,
)
from backend.app.schemas.clinical import (
    VitalRecordCreate, VitalRecordOut,
    SymptomRecordCreate, SymptomRecordOut,
    TriageResultCreate, TriageResultOut,
    ConsultationCreate, ConsultationUpdate, ConsultationOut,
)
from backend.app.schemas.medication import (
    PrescriptionCreate, PrescriptionUpdate, PrescriptionOut,
)
