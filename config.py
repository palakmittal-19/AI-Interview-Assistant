"""
Central configuration — reads from environment variables / .env file.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Gemini
    GEMINI_API_KEY: str = "your-gemini-api-key"
    GEMINI_MODEL: str = "gemini-2.0-flash"

    # Upstream APIs
    JD_API_BASE_URL: str = "http://localhost:8001"          # Your JD summarisation service
    RESUME_API_BASE_URL: str = "http://localhost:8002"      # Your resume parsing service

    # Timeouts (seconds)
    HTTP_TIMEOUT: int = 30
    GEMINI_TIMEOUT: int = 60

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()