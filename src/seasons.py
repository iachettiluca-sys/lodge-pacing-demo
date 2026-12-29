"""Season calendar: each season runs from 1 November to 30 April."""
import datetime as dt

MONTHS = [(11, "Nov"), (12, "Dec"), (1, "Jan"), (2, "Feb"), (3, "Mar"), (4, "Apr")]
WINDOW_WEEKS = 44  # bookings open this many weeks before the season starts


def season_start(today: dt.date) -> dt.date:
    """The season in progress, or the next one from May onwards."""
    return dt.date(today.year if today.month >= 5 else today.year - 1, 11, 1)


def season_label(start: dt.date) -> str:
    return f"{start.year % 100:02d}/{(start.year + 1) % 100:02d}"


def booking_week(start: dt.date, created: dt.date) -> int:
    """Weeks since bookings opened. Makes two seasons comparable."""
    opened = start - dt.timedelta(weeks=WINDOW_WEEKS)
    return max(0, (created - opened).days // 7)
