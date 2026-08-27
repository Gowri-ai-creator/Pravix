"""
PRAVIX Core Configuration

Central configuration management using Pydantic BaseSettings.
All settings can be overridden via environment variables or a .env file.
"""

from pydantic_settings import BaseSettings
from pydantic import ConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # --- Project ---
    PROJECT_NAME: str = "PRAVIX"
    PROJECT_DESCRIPTION: str = "AI-Powered 24×7 Smart Healthcare Screening System"
    API_VERSION: str = "v1"
    DEBUG: bool = True

    # --- Database ---
    DATABASE_URL: str = "sqlite:///./pravix.db"

    # --- Authentication ---
    SECRET_KEY: str = "CHANGE-THIS-IN-PRODUCTION-USE-A-REAL-SECRET-KEY"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # --- Supported Languages ---
    SUPPORTED_LANGUAGES: list[str] = ["en", "ta", "hi"]
    DEFAULT_LANGUAGE: str = "en"

    # --- Triage Thresholds (configurable, not hardcoded) ---
    # These will be expanded in Phase 7 (Triage Engine)
    # Stored here as defaults; can be overridden by DB config table later
    TRIAGE_TEMP_RED_HIGH: float = 40.0   # °C
    TRIAGE_TEMP_YELLOW_HIGH: float = 38.5
    TRIAGE_TEMP_YELLOW_LOW: float = 35.0
    TRIAGE_TEMP_RED_LOW: float = 34.0
    TRIAGE_PULSE_RED_HIGH: int = 130
    TRIAGE_PULSE_YELLOW_HIGH: int = 100
    TRIAGE_PULSE_YELLOW_LOW: int = 50
    TRIAGE_PULSE_RED_LOW: int = 40
    TRIAGE_SPO2_RED: int = 90
    TRIAGE_SPO2_YELLOW: int = 94
    TRIAGE_BP_SYS_RED_HIGH: int = 180
    TRIAGE_BP_SYS_YELLOW_HIGH: int = 140
    TRIAGE_BP_SYS_YELLOW_LOW: int = 90
    TRIAGE_BP_SYS_RED_LOW: int = 70


# Singleton settings instance
settings = Settings()
