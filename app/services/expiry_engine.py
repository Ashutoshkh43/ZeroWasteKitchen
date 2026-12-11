from datetime import date
from typing import Optional

EXPIRING_SOON_DAYS = 2


def get_expiry_status(
    expiry_date: Optional[date],
    today: Optional[date] = None,
) -> dict:
    """Calculate expiry status and days remaining for an ingredient."""
    if expiry_date is None:
        return {
            "status": "unknown",
            "label": "No Expiry",
            "days_remaining": None,
            "badge_class": "badge-muted",
        }

    ref_date = today or date.today()
    days_remaining = (expiry_date - ref_date).days

    if days_remaining < 0:
        return {
            "status": "expired",
            "label": "Expired",
            "days_remaining": days_remaining,
            "badge_class": "badge-danger",
        }
    if days_remaining <= EXPIRING_SOON_DAYS:
        return {
            "status": "expiring_soon",
            "label": "Expiring Soon",
            "days_remaining": days_remaining,
            "badge_class": "badge-warn",
        }
    return {
        "status": "fresh",
        "label": "Fresh",
        "days_remaining": days_remaining,
        "badge_class": "badge-ok",
    }
