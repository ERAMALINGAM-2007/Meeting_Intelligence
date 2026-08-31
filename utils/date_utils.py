from datetime import datetime, date
from typing import Optional, Tuple


def parse_flexible_date(date_str: Optional[str]) -> Optional[date]:
    """
    Attempts to parse a date string in various standard and human formats.
    Returns a datetime.date object or None if unparseable.
    """
    if not date_str or not isinstance(date_str, str):
        return None

    cleaned = date_str.strip()
    if not cleaned or cleaned.lower() in {"none", "null", "n/a", "unknown", "not specified", "tbd"}:
        return None

    formats = [
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%B %d, %Y",
        "%b %d, %Y",
        "%B %d %Y",
        "%b %d %Y",
        "%d %B %Y",
        "%d %b %Y",
        "%Y/%m/%d"
    ]

    for fmt in formats:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue

    return None


def get_deadline_status(deadline_str: Optional[str], status: str) -> str:
    """
    Evaluates the deadline status of an action item.
    Returns: 'Completed', 'Overdue', 'Due today', 'Upcoming', 'No deadline', or 'Deadline specified'
    """
    if status == "Completed":
        return "Completed"

    if not deadline_str:
        return "No deadline"

    parsed_date = parse_flexible_date(deadline_str)
    if parsed_date is None:
        return "Deadline specified"

    today = date.today()
    if parsed_date < today:
        return "Overdue"
    elif parsed_date == today:
        return "Due today"
    else:
        return "Upcoming"


def format_display_date(dt_or_str: Optional[str]) -> str:
    """Formats date or timestamp for user display."""
    if not dt_or_str:
        return "Not specified"
    parsed = parse_flexible_date(str(dt_or_str))
    if parsed:
        return parsed.strftime("%b %d, %Y")
    return str(dt_or_str)
