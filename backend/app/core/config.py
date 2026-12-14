"""
Configuration settings for Golden Hour Grid
"""

from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = Field(
        default="postgresql://ghg_user:ghg_pass@localhost:5432/golden_hour_grid",
        description="PostgreSQL connection string"
    )

    # OSRM
    OSRM_URL: str = Field(
        default="http://localhost:5000",
        description="OSRM routing engine URL"
    )

    # Redis
    REDIS_URL: str = Field(
        default="redis://localhost:6379",
        description="Redis connection string"
    )

    # CORS
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:3001"],
        description="Allowed CORS origins"
    )

    # API
    API_PREFIX: str = "/api/v1"

    # Pilot Corridor
    PILOT_CORRIDOR_ID: str = "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"
    PILOT_CORRIDOR_NAME: str = "NH-32 Chennai to Tiruchirappalli"

    # Grid
    GRID_CELL_SIZE_KM: float = 1.0

    # Coverage thresholds (minutes)
    COVERAGE_THRESHOLD_GOOD: int = 30
    COVERAGE_THRESHOLD_ACCEPTABLE: int = 60

    # Simulation
    DEFAULT_CRASH_RATE_PER_KM_PER_YEAR: float = 0.5
    DEFAULT_FATALITY_RATE_WITHOUT_CARE: float = 0.15
    DEFAULT_FATALITY_RATE_WITH_CARE: float = 0.05
    DEFAULT_SIMULATION_ITERATIONS: int = 10000

    # WhatsApp (mocked for prototype)
    WHATSAPP_VERIFY_TOKEN: str = "golden_hour_grid_verify"
    WHATSAPP_PHONE_NUMBER_ID: str = "mock_phone_id"
    WHATSAPP_ACCESS_TOKEN: str = "mock_access_token"

    # SMS Gateway (mocked for prototype)
    SMS_GATEWAY_URL: str = "http://mock-sms-gateway"
    SMS_API_KEY: str = "mock_sms_key"

    # Emergency numbers
    EMERGENCY_NUMBER_108: str = "108"
    EMERGENCY_NUMBER_112: str = "112"

    # Languages supported
    SUPPORTED_LANGUAGES: List[str] = ["en", "ta", "hi"]
    DEFAULT_LANGUAGE: str = "en"

    # Encryption
    ENCRYPTION_KEY: str = "golden_hour_grid_encryption_key_32_chars_long!!"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()