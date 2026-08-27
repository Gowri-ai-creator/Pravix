"""
PRAVIX — Dynamic Question Engine

Generates intelligent follow-up questions based on currently extracted symptoms
and previously answered questions in the interaction loop.

Rule-based decision tree for clinical triage safety.
"""

from typing import Dict, Any, List


# --- Dynamic Question Repository ---
QUESTIONS_REPO = {
    "ask_cough": {
        "en": "Are you also experiencing a cough, sore throat, or nasal congestion?",
        "ta": "உங்களுக்கு இருமல், தொண்டை வலி அல்லது மூக்கடைப்பு இருக்கிறதா?",
        "hi": "क्या आपको खांसी, गले में खराश या नाक बंद होने की समस्या भी है?",
    },
    "ask_breathing": {
        "en": "Do you have any difficulty breathing or shortness of breath?",
        "ta": "உங்களுக்கு மூச்சுத்திணறல் அல்லது சுவாசிப்பதில் சிரமம் உள்ளதா?",
        "hi": "क्या आपको सांस लेने में कोई तकलीफ या कठिनाई हो रही है?",
    },
    "ask_chest_pain_details": {
        "en": "Is the chest pain spreading to your neck, jaw, back, or arm?",
        "ta": "நெஞ்சு வலி உங்கள் கழுத்து, தாடை, முதுகு அல்லது கைக்கு பரவுகிறதா?",
        "hi": "क्या छाती का दर्द आपकी गर्दन, जबड़े, पीठ या हाथ में फैल रहा है?",
    },
    "ask_cough_type": {
        "en": "Is your cough dry, or are you coughing up phlegm/mucus?",
        "ta": "உங்கள் இருமல் வறண்ட இருமலா, அல்லது சளி வருகிறதா?",
        "hi": "क्या आपकी खांसी सूखी है, या बलगम आ रहा है?",
    },
    "ask_fever_chills": {
        "en": "Are you experiencing chills, shivering, or sweating along with the fever?",
        "ta": "காய்ச்சலுடன் குளுமை, நடுக்கம் அல்லது வேர்வை உள்ளதா?",
        "hi": "क्या बुखार के साथ ठंड लगना, कांपना या पसीना आ रहा है?",
    },
    "ask_vomiting_fluids": {
        "en": "Have you been able to keep fluids down, or are you feeling dehydrated?",
        "ta": "உங்களால் நீர் அருந்த முடிகிறதா, அல்லது நீர்ச்சத்து குறைவு உணர்கிறீர்களா?",
        "hi": "क्या आप तरल पदार्थ पी पा रहे हैं, या डिहाइड्रेशन महसूस हो रहा है?",
    },
    "general_followup": {
        "en": "Do you have any other symptoms such as body ache, dizziness, or loss of appetite?",
        "ta": "உடம்பு வலி, தலைச்சுற்றல் அல்லது பசியின்மை போன்ற வேறு அறிகுறிகள் உள்ளதா?",
        "hi": "क्या आपको शरीर में दर्द, चक्कर आना या भूख न लगना जैसे कोई अन्य लक्षण हैं?",
    },
}


def get_next_question(
    extracted_symptoms_data: Dict[str, Any],
    asked_question_ids: List[str],
    language: str = "en",
) -> Dict[str, Any]:
    """
    Decide the next dynamic follow-up question based on:
      1. Extracted symptoms so far
      2. Questions already asked in this session
      3. Language preference (en, ta, hi)

    Returns:
      {
        "question_id": str,
        "question": str,
        "is_complete": bool
      }
    """
    symptoms = [s["symptom"] for s in extracted_symptoms_data.get("extracted_symptoms", [])]
    red_flags = extracted_symptoms_data.get("red_flags", [])
    lang = language if language in ["en", "ta", "hi"] else "en"

    # Stop condition: max 3 follow-ups asked
    if len(asked_question_ids) >= 3:
        return {
            "question_id": "complete",
            "question": "",
            "is_complete": True,
        }

    # Rule 1: Red flag check for chest pain
    if "chest_pain" in symptoms and "ask_chest_pain_details" not in asked_question_ids:
        q_id = "ask_chest_pain_details"
        return {
            "question_id": q_id,
            "question": QUESTIONS_REPO[q_id].get(lang, QUESTIONS_REPO[q_id]["en"]),
            "is_complete": False,
        }

    # Rule 2: If fever present, check breathing/cough
    if "fever" in symptoms:
        if "shortness_of_breath" not in symptoms and "ask_breathing" not in asked_question_ids:
            q_id = "ask_breathing"
            return {
                "question_id": q_id,
                "question": QUESTIONS_REPO[q_id].get(lang, QUESTIONS_REPO[q_id]["en"]),
                "is_complete": False,
            }
        if "cough" not in symptoms and "ask_cough" not in asked_question_ids:
            q_id = "ask_cough"
            return {
                "question_id": q_id,
                "question": QUESTIONS_REPO[q_id].get(lang, QUESTIONS_REPO[q_id]["en"]),
                "is_complete": False,
            }
        if "ask_fever_chills" not in asked_question_ids:
            q_id = "ask_fever_chills"
            return {
                "question_id": q_id,
                "question": QUESTIONS_REPO[q_id].get(lang, QUESTIONS_REPO[q_id]["en"]),
                "is_complete": False,
            }

    # Rule 3: If cough present, ask cough type
    if "cough" in symptoms and "ask_cough_type" not in asked_question_ids:
        q_id = "ask_cough_type"
        return {
            "question_id": q_id,
            "question": QUESTIONS_REPO[q_id].get(lang, QUESTIONS_REPO[q_id]["en"]),
            "is_complete": False,
        }

    # Rule 4: If vomiting present
    if "vomiting" in symptoms and "ask_vomiting_fluids" not in asked_question_ids:
        q_id = "ask_vomiting_fluids"
        return {
            "question_id": q_id,
            "question": QUESTIONS_REPO[q_id].get(lang, QUESTIONS_REPO[q_id]["en"]),
            "is_complete": False,
        }

    # Default Rule: General follow-up
    if "general_followup" not in asked_question_ids:
        q_id = "general_followup"
        return {
            "question_id": q_id,
            "question": QUESTIONS_REPO[q_id].get(lang, QUESTIONS_REPO[q_id]["en"]),
            "is_complete": False,
        }

    return {
        "question_id": "complete",
        "question": "",
        "is_complete": True,
    }
