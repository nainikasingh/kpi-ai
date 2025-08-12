# utils/helpers.py
from datetime import datetime, timedelta
import re
from typing import Tuple, Optional, Dict, Any

def parse_time_range(text: str) -> Tuple[datetime, datetime]:
    """
    Rule-based parser to extract a time range from text.
    Supports:
      - 'yesterday'
      - 'today'
      - 'last X days'
      - 'last week'
      - 'this month'
      - 'last month'
      - 'quarter'
      - 'last X months'
    Defaults to: last 30 days
    Returns (start_datetime, end_datetime)
    """
    now = datetime.utcnow()
    text = text.lower()

    if "yesterday" in text:
        start = now - timedelta(days=1)
        end = now
        return start, end

    if "today" in text:
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
        return start, end

    m = re.search(r"last\s+(\d+)\s+days", text)
    if m:
        days = int(m.group(1))
        return now - timedelta(days=days), now

    if "last week" in text:
        return now - timedelta(days=7), now

    if "this month" in text:
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, now

    if "last month" in text:
        first_of_this = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_month_end = first_of_this - timedelta(seconds=1)
        start_last_month = last_month_end.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return start_last_month, last_month_end

    if "quarter" in text:
        return now - timedelta(days=90), now

    m = re.search(r"last\s+(\d+)\s+months", text)
    if m:
        months = int(m.group(1))
        return now - timedelta(days=30 * months), now

    # Fallback: last 30 days
    return now - timedelta(days=30), now


def extract_numeric_from_fields(fields: dict) -> Optional[float]:
    """
    Given the fields object from kpientries, return the most likely numeric KPI value.
    Looks for common numeric keys first, then falls back to first numeric field.
    """
    if not isinstance(fields, dict) or not fields:
        return None

    for key in ("value", "percentage", "value_numeric", "percentage_value"):
        if key in fields and fields[key] not in (None, ""):
            try:
                return float(fields[key])
            except Exception:
                pass

    for v in fields.values():
        try:
            return float(v)
        except (ValueError, TypeError):
            continue
    return None


def safe_float(x, default=0.0):
    """Safely convert to float, with a default fallback."""
    try:
        return float(x)
    except Exception:
        return default
