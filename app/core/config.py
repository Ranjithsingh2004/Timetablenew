import os
from pathlib import Path
from typing import Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    Uses pydantic-settings for validation and .env file support.
    """

    # Gemini API Configuration
    GEMINI_API_KEY: str = Field(default="", description="Google Gemini API key")
    GEMINI_MODEL: str = Field(default="gemini-2.0-flash-exp", description="Gemini model name")
    GEMINI_TEMPERATURE: float = Field(default=0.2, ge=0.0, le=2.0, description="LLM temperature")
    GEMINI_MAX_RETRIES: int = Field(default=3, ge=1, le=10, description="Max retry attempts for LLM calls")

    # FastAPI Configuration
    FASTAPI_HOST: str = Field(default="127.0.0.1", description="FastAPI host")
    FASTAPI_PORT: int = Field(default=8000, ge=1, le=65535, description="FastAPI port")

    # Streamlit Configuration
    STREAMLIT_PORT: int = Field(default=8501, ge=1, le=65535, description="Streamlit port")

    # Logging Configuration
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_PATH: str = Field(default="logs/timetable.log", description="Log file path")
    LOG_MAX_BYTES: int = Field(default=10485760, description="Max log file size in bytes (10MB)")
    LOG_BACKUP_COUNT: int = Field(default=5, description="Number of log backup files to keep")

    # Application Settings
    MAX_UPLOAD_SIZE_MB: int = Field(default=10, description="Max CSV upload size in MB")
    DEFAULT_SLOT_DURATION_MINUTES: int = Field(default=60, description="Default slot duration in minutes")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is one of the standard logging levels."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"LOG_LEVEL must be one of {valid_levels}")
        return v_upper

    @field_validator("GEMINI_API_KEY")
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        """Validate API key is not empty or placeholder."""
        # Allow empty in tests (will be caught at runtime if actually used)
        if v == "your_gemini_api_key_here":
            raise ValueError(
                "GEMINI_API_KEY is placeholder. "
                "Please set a valid API key in .env file."
            )
        return v

    def get_log_dir(self) -> Path:
        """Get the directory for log files, creating it if necessary."""
        log_path = Path(self.LOG_PATH)
        log_dir = log_path.parent
        log_dir.mkdir(parents=True, exist_ok=True)
        return log_dir


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get or create the global settings instance.
    This allows lazy loading and prevents issues with import order.
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


# For backward compatibility and convenience
settings = get_settings()
