"""
PRAVIX — Text-to-Speech (TTS) Module

Converts AI system questions, clinical summaries, and triage notifications into spoken audio MP3s
for patient accessibility (low-literacy, vision-impaired, and voice-first interaction).
Supports Tamil (ta), Hindi (hi), and English (en).

Architecture Tiers:
- Prototype Tier (Implemented): Uses gTTS (Google Text-to-Speech) to generate audio MP3 files
  stored in backend/app/static/audio/.
- Production Tier (Architecture Note):
  Bhashini API (Government of India TTS Stack)
  URL: https://bhashini.gov.in / ULCA pipeline API.
  In production, replace gTTS with Bhashini TTS service pipeline to generate natural regional audio:
    payload = {"pipelineTasks": [{"taskType": "tts", "config": {"language": {"sourceLanguage": lang}}}]}
"""

import os
import hashlib
from gtts import gTTS

# Static directory for storing generated audio files
AUDIO_DIR = os.path.join("backend", "app", "static", "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

# Language Code Mapping
TTS_LANG_MAP = {
    "en": "en",
    "ta": "ta",
    "hi": "hi"
}


def generate_speech_audio(text: str, language: str = "en") -> str:
    """
    Converts input text to speech audio MP3 and returns relative audio URL endpoint path.

    Args:
        text: System text/question to speak
        language: Language code ('en', 'ta', 'hi')

    Returns:
        Relative audio URL path e.g. "/symptoms/audio/abc123hash.mp3"
    """
    if not text or not text.strip():
        return ""

    lang_code = TTS_LANG_MAP.get(language, "en")
    
    # Create deterministic filename hash based on text and language to cache repeated questions
    text_hash = hashlib.md5(f"{lang_code}:{text}".encode("utf-8")).hexdigest()
    filename = f"q_{text_hash}.mp3"
    file_path = os.path.join(AUDIO_DIR, filename)

    # Generate MP3 if not already cached
    if not os.path.exists(file_path):
        try:
            tts = gTTS(text=text, lang=lang_code, slow=False)
            tts.save(file_path)
        except Exception as e:
            # Fallback handling if offline / gTTS network unavailable
            print(f"[TTS Warning] Could not generate audio file via gTTS: {e}")
            return ""

    return f"/symptoms/audio/{filename}"
