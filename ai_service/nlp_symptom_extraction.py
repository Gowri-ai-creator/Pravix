"""
PRAVIX — NLP Symptom Extraction Module

Extracts structured symptoms, duration, and preliminary severity from patient-reported text.
Supports multi-lingual keyword matching for English, Tamil (தமிழ்), and Hindi (हिन्दी).

Architecture Note:
This rule/keyword-based NLP engine provides fast, offline, and deterministic symptom
extraction for prototype and edge/kiosk operation. It can be seamlessly swapped or augmented
with an LLM or fine-tuned spaCy NER model in production.
"""

import re
from typing import Dict, Any, List

# --- Keyword Taxonomies across supported languages ---
SYMPTOM_TAXONOMY = {
    "fever": {
        "keywords": ["fever", "high temperature", "chills", "காய்ச்சல்", "காய்ச்சல்", "बुखार", "तापमान"],
        "category": "systemic",
    },
    "cough": {
        "keywords": ["cough", "coughing", "dry cough", "இருமல்", "இருமலாக", "खांसी", "खाँसी"],
        "category": "respiratory",
    },
    "shortness_of_breath": {
        "keywords": [
            "shortness of breath", "difficulty breathing", "breathlessness", "cannot breathe",
            "மூச்சுத்திணறல்", "மூச்சு வாங்குவது", "சாச்சு திணறல்",
            "सांस लेने में तकलीफ", "सांस फूलना", "सांस लेने में दिक्कत"
        ],
        "category": "respiratory",
        "red_flag": True,
    },
    "chest_pain": {
        "keywords": [
            "chest pain", "chest tightness", "pain in chest", "நெஞ்சு வலி", "நெஞ்சில் வலி",
            "सीने में दर्द", "छाती में दर्द"
        ],
        "category": "cardiovascular",
        "red_flag": True,
    },
    "headache": {
        "keywords": ["headache", "head pain", "தலைவலி", "தலை வலி", "सिरदर्द", "सिर में दर्द"],
        "category": "neurological",
    },
    "vomiting": {
        "keywords": ["vomiting", "nausea", "vomit", "வாந்தி", "வாந்தி எடுத்தல்", "उल्टी", "जी मिचलाना"],
        "category": "gastrointestinal",
    },
    "fatigue": {
        "keywords": ["fatigue", "tiredness", "weakness", "சோர்வு", "பலவீனம்", "थकान", "कमजोरी"],
        "category": "systemic",
    },
    "abdominal_pain": {
        "keywords": ["abdominal pain", "stomach pain", "belly ache", "வயிறு வலி", "पेट दर्द"],
        "category": "gastrointestinal",
    },
    "sore_throat": {
        "keywords": ["sore throat", "throat pain", "தொண்டை வலி", "गले में खराश", "गले में दर्द"],
        "category": "respiratory",
    },
    "dizziness": {
        "keywords": ["dizziness", "dizzy", "giddiness", "மயக்கம்", "தலைச்சுற்றல்", "चक्कर"],
        "category": "neurological",
    },
}

SEVERITY_KEYWORDS = {
    "severe": ["severe", "extreme", "unbearable", "very bad", "அதிகமான", "கடுமையான", "गंभीर", "बहुत तेज़"],
    "moderate": ["moderate", "medium", "நடுத்தர", "मध्यम"],
    "mild": ["mild", "slight", "little", "லேசான", "ஹல்கா", "हल्का"],
}


def extract_duration_days(text: str) -> int:
    """Extract symptom duration in days using regex pattern matching."""
    text_lower = text.lower()

    # Pattern: number + day(s) / week(s) / month(s) / நாட்கள் / दिन
    days_match = re.search(r"(\d+)\s*(?:day|days|நாட்கள்|நாள்|दिन)", text_lower)
    if days_match:
        return int(days_match.group(1))

    weeks_match = re.search(r"(\d+)\s*(?:week|weeks|வாரங்கள்|வாரம்|हफ्ते|हफ्ता)", text_lower)
    if weeks_match:
        return int(weeks_match.group(1)) * 7

    months_match = re.search(r"(\d+)\s*(?:month|months|மாதங்கள்|மாதம்|महीने|महीना)", text_lower)
    if months_match:
        return int(months_match.group(1)) * 30

    if "today" in text_lower or "இன்று" in text_lower or "आज" in text_lower:
        return 1
    if "yesterday" in text_lower or "நேற்று" in text_lower or "कल" in text_lower:
        return 2

    return 1  # Default to 1 day if not specified


def extract_severity(text: str) -> str:
    """Extract severity level from text."""
    text_lower = text.lower()
    for sev, keywords in SEVERITY_KEYWORDS.items():
        for kw in keywords:
            if kw in text_lower:
                return sev
    return "moderate"


def extract_symptoms(text: str, language: str = "en") -> Dict[str, Any]:
    """
    Extract structured symptom objects from free text.
    Returns:
      {
        "primary_symptom": str,
        "extracted_symptoms": List[dict],
        "duration_days": int,
        "severity": str,
        "red_flags": List[str]
      }
    """
    text_lower = text.lower()
    found_symptoms: List[Dict[str, Any]] = []
    red_flags: List[str] = []

    for symptom_key, data in SYMPTOM_TAXONOMY.items():
        for kw in data["keywords"]:
            if kw in text_lower:
                found_symptom = {
                    "symptom": symptom_key,
                    "matched_keyword": kw,
                    "category": data["category"],
                }
                found_symptoms.append(found_symptom)

                if data.get("red_flag"):
                    red_flags.append(symptom_key)
                break  # Match one keyword per symptom type

    duration_days = extract_duration_days(text)
    severity = extract_severity(text)

    # Determine primary symptom
    primary_symptom = found_symptoms[0]["symptom"] if found_symptoms else "unspecified_symptom"

    return {
        "primary_symptom": primary_symptom,
        "extracted_symptoms": found_symptoms,
        "duration_days": duration_days,
        "severity": severity,
        "red_flags": list(set(red_flags)),
    }
