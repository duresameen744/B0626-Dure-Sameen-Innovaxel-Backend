"""
core/config.py

Central application configuration.
Using pydantic-settings so all config can be overridden via environment
variables — critical for Docker / CI / production deployments.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./event_registration.db"

    # Pagination defaults
    DEFAULT_PAGE_SIZE: int = 10
    MAX_PAGE_SIZE: int = 100

    # App metadata (surfaced in Swagger)
    APP_TITLE: str = "Event Registration System API"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = (
        "Production-quality Event Registration API with waitlist support, "
        "concurrency-safe seat management, and full audit trail."
    )

    class Config:
        env_file = ".env"
        case_sensitive = True


# Singleton — import this everywhere instead of instantiating Settings again
settings = Settings()
