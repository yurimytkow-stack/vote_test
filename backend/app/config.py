"""
Application configuration
"""
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///voting.db"
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    RATE_LIMIT_MAX_REQUESTS: int = 10
    MAX_VOTES_PER_DEVICE: int = 3
    FRAUD_RISK_SCORE_CAPTCHA: int = 40
    FRAUD_RISK_SCORE_SMS: int = 70
    SMS_CODE_EXPIRY_MINUTES: int = 10
    SMS_CODE_MAX_ATTEMPTS: int = 3
    CAPTCHA_SECRET_KEY: str = "mock-secret-key"
    CAPTCHA_SITE_KEY: str = "mock-site-key"
    SMS_PROVIDER_API_KEY: str = "mock-sms-api-key"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()

