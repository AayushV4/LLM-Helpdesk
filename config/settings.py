"""
Configuration settings for the LLM Helpdesk application.
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "LLM Helpdesk for Events & Tourism"
    app_version: str = "2.0.0"
    environment: str = "development"  # development, staging, production
    debug: bool = True

    # OpenAI Configuration
    openai_api_key: str
    openai_model: str = "gpt-3.5-turbo"
    openai_max_retries: int = 3
    openai_timeout: int = 30

    # Vector DB Configuration
    vector_db_path: str = "./data/vector_db"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_prefix: str = "/api/v1"
    allowed_origins: str = "*"  # Comma-separated origins for CORS

    # Dashboard Configuration
    dashboard_port: int = 8501

    # Database Configuration
    database_url: str = "sqlite:///./data/helpdesk.db"

    # Redis Configuration (for caching and sessions)
    redis_url: str = "redis://localhost:6379/0"
    enable_cache: bool = True
    cache_ttl: int = 3600  # Default cache TTL in seconds

    # Session Management
    session_ttl: int = 3600  # Session TTL in seconds
    max_conversation_history: int = 10  # Max messages to keep in context

    # Rate Limiting
    enable_rate_limiting: bool = True
    rate_limit_per_minute: int = 20
    rate_limit_per_hour: int = 100

    # Monitoring Configuration
    log_level: str = "INFO"
    log_format: str = "json"  # json or text
    enable_feedback: bool = True
    enable_prometheus: bool = True

    # Email Configuration (for notifications)
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    enable_email_notifications: bool = False

    # Stripe Mock Configuration
    stripe_secret_key: str = "sk_test_mock_key"
    stripe_publishable_key: str = "pk_test_mock_key"

    # Guardrails Configuration
    max_tokens: int = 500
    temperature: float = 0.7
    enable_content_filter: bool = True
    enable_pii_detection: bool = True

    # Security
    secret_key: str = "your-secret-key-change-in-production"
    access_token_expire_minutes: int = 30

    # Admin Configuration
    admin_username: str = "admin"
    admin_password: str = "changeme"  # Change in production!

    # Feature Flags
    enable_analytics_export: bool = True
    enable_conversation_export: bool = True
    enable_admin_panel: bool = True

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == "production"

    @property
    def cors_origins(self) -> list:
        """Get CORS origins as list."""
        if self.allowed_origins == "*":
            return ["*"]
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = False


def get_settings() -> Settings:
    """Get application settings singleton."""
    return Settings()


settings = get_settings()
