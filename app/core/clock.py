"""Единый источник календарной даты клуба и времени UTC."""

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from .config import settings


def today() -> date:
    return datetime.now(ZoneInfo(settings.club_timezone)).date()


def utcnow() -> datetime:
    """Текущее время UTC без tzinfo для совместимости с SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
