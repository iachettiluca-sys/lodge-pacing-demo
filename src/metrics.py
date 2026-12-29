"""Metrics for one property, compared with the same point last season."""
import datetime as dt

from parse import Booking
from seasons import MONTHS, booking_week


def pacing(bookings: list[Booking], start: dt.date, last_week: int) -> list[int]:
    weekly = [0] * (last_week + 1)
    for b in bookings:
        week = booking_week(start, b.created)
        if b.confirmed and week <= last_week:
            weekly[week] += b.nights
    total, curve = 0, []
    for nights in weekly:
        total += nights
        curve.append(total)
    return curve


def summarize(current: list[Booking], previous: list[Booking], start: dt.date,
              previous_start: dt.date, today: dt.date, channels: list[str]) -> dict:
    confirmed = [b for b in current if b.confirmed]
    before = [b for b in previous if b.confirmed]
    week = booking_week(start, today)
    final_week = booking_week(start, dt.date(start.year + 1, 4, 30))
    now, last = pacing(current, start, week), pacing(previous, previous_start, final_week)
    nights = sum(b.nights for b in confirmed)
    revenue = sum(b.total for b in confirmed)

    def in_month(items, month):
        return sum(b.nights for b in items if b.check_in.month == month)

    return {
        "nights": nights,
        "tentative": sum(b.nights for b in current if not b.confirmed),
        "guests": sum(b.guests for b in confirmed),
        "revenue": round(revenue),
        "rate": round(revenue / nights) if nights else 0,
        "last_same_week": last[min(week, final_week)],
        "last_total": last[-1],
        "pacing": now,
        "pacing_last": last,
        "months": [{
            "label": label,
            "confirmed": in_month(confirmed, month),
            "tentative": in_month([b for b in current if not b.confirmed], month),
            "last": in_month(before, month),
        } for month, label in MONTHS],
        "channels": [{
            "label": c,
            "nights": sum(b.nights for b in confirmed if b.channel == c),
            "last": sum(b.nights for b in before if b.channel == c),
        } for c in channels],
        "unknown_channels": sorted({b.channel for b in confirmed} - set(channels)),
    }
