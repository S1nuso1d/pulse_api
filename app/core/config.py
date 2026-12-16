"""Настройки приложения из переменных окружения."""

from functools import lru_cache
import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str = "Pulsea — API абонементов фитнес-клуба"
    app_version: str = "1.2.0"
    database_url: str = "sqlite:///./pulsea.db"
    club_timezone: str = "Europe/Moscow"


@lru_cache
def get_settings() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./pulsea.db"),
        club_timezone=os.getenv("CLUB_TIMEZONE", "Europe/Moscow"),
    )


settings = get_settings()
