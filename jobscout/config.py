"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///data/jobscout.db"
    default_country: str = "Nigeria"
    default_location: str = "Nigeria"
    default_timezone: str = "Africa/Lagos"
    max_concurrent_requests: int = 5
    request_timeout: float = 30.0
    log_level: str = "INFO"
    user_agent: str = "JobScout/1.0"
    search_provider: str | None = None
    brave_search_api_key: str | None = None
    serper_api_key: str | None = None
    serpapi_api_key: str | None = None
    jobspy_sites: tuple[str, ...] = ("indeed",)

    @classmethod
    def from_env(cls, env_file: str | Path | None = ".env") -> Settings:
        if env_file:
            load_dotenv(env_file)
        return cls(
            database_url=os.getenv("DATABASE_URL", cls.database_url),
            default_country=os.getenv("DEFAULT_COUNTRY", cls.default_country),
            default_location=os.getenv("DEFAULT_LOCATION", cls.default_location),
            default_timezone=os.getenv("DEFAULT_TIMEZONE", cls.default_timezone),
            max_concurrent_requests=_positive_int("MAX_CONCURRENT_REQUESTS", 5),
            request_timeout=_positive_float("REQUEST_TIMEOUT", 30.0),
            log_level=os.getenv("LOG_LEVEL", cls.log_level).upper(),
            user_agent=os.getenv("USER_AGENT", cls.user_agent),
            search_provider=os.getenv("SEARCH_PROVIDER") or None,
            brave_search_api_key=os.getenv("BRAVE_SEARCH_API_KEY") or None,
            serper_api_key=os.getenv("SERPER_API_KEY") or None,
            serpapi_api_key=os.getenv("SERPAPI_API_KEY") or None,
            jobspy_sites=_csv_values(os.getenv("JOBSPY_SITES", "indeed")),
        )


def _positive_int(name: str, default: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if value < 1:
        raise ValueError(f"{name} must be greater than zero")
    return value


def _positive_float(name: str, default: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except ValueError as exc:
        raise ValueError(f"{name} must be a number") from exc
    if value <= 0:
        raise ValueError(f"{name} must be greater than zero")
    return value


def _csv_values(value: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(item.strip().lower() for item in value.split(",") if item.strip()))


def ensure_directories(settings: Settings) -> None:
    """Create only application-owned data directories."""
    Path("data").mkdir(exist_ok=True)
    Path("exports").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
