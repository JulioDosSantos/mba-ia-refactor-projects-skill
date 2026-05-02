"""Pure helper functions used across the app."""
import re
import uuid
from datetime import datetime


EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$")


def format_date(date_obj) -> str | None:
    if date_obj is None:
        return None
    return str(date_obj)


def calculate_percentage(part: float, total: float) -> float:
    if total == 0:
        return 0
    return round((part / total) * 100, 2)


def validate_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email or ""))


def sanitize_string(value: str | None) -> str | None:
    return value.strip() if value else value


def generate_id() -> str:
    return str(uuid.uuid4())


def parse_date(date_string: str):
    """Tenta múltiplos formatos. Retorna datetime ou None."""
    if not date_string:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(date_string, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(date_string)
    except ValueError:
        return None


def is_valid_color(color: str | None) -> bool:
    return bool(color and len(color) == 7 and color[0] == "#")
