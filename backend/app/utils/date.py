from datetime import datetime, timezone


def _utcnow() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


def format_datetime(dt: datetime | None) -> str | None:
    """Format a datetime to ISO 8601 string for consistent serialization."""
    if dt is None:
        return None
    return dt.isoformat()
