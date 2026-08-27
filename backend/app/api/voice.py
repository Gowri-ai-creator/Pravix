"""
PRAVIX API — Voice Routes

Generalized TTS endpoint so ANY screen (consent, triage, registration, vitals)
can generate spoken audio — not just the symptom follow-up questions.
"""

from pydantic import BaseModel
from fastapi import APIRouter

from ai_service.text_to_speech import generate_speech_audio

router = APIRouter(prefix="/voice", tags=["Voice"])


class SpeakRequest(BaseModel):
    text: str
    language: str = "en"


class SpeakResponse(BaseModel):
    audio_url: str


@router.post("/speak", response_model=SpeakResponse)
async def speak_text(req: SpeakRequest):
    """
    Convert arbitrary text to speech audio.
    Returns the URL path to the generated MP3 file.
    """
    audio_url = generate_speech_audio(req.text, req.language)
    return SpeakResponse(audio_url=audio_url)
