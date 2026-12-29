"""Turns a booking export into clean records, or refuses to."""
import csv
import datetime as dt
import io
from dataclasses import dataclass

REQUIRED = {"id", "status", "check_in", "guests", "bed_nights", "total", "created_on", "channel"}
MAX_BAD_ROWS = 0.05


class InvalidExport(ValueError):
    pass


@dataclass(frozen=True)
class Booking:
    id: str
    confirmed: bool
    check_in: dt.date
    guests: int
    nights: int
    total: float
    created: dt.date
    channel: str


def _date(value: str) -> dt.date:
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            pass
    raise ValueError(f"unknown date: {value!r}")


def _booking(row: dict) -> Booking:
    status = row["status"].strip().lower()
    if status not in ("confirmed", "tentative"):
        raise ValueError(f"unknown status: {status!r}")
    return Booking(
        row["id"], status == "confirmed", _date(row["check_in"]), int(row["guests"]),
        int(row["bed_nights"]), float(row["total"]), _date(row["created_on"]), row["channel"].strip(),
    )


def parse_export(data: bytes) -> list[Booking]:
    text = data.decode("utf-8-sig")
    first = text.partition("\n")[0]
    reader = csv.DictReader(io.StringIO(text), delimiter=";" if ";" in first else ",")
    missing = REQUIRED - set(reader.fieldnames or [])
    if missing:
        raise InvalidExport(f"missing columns: {', '.join(sorted(missing))}")

    bookings, bad, count = {}, 0, 0
    for row in reader:
        count += 1
        try:
            booking = _booking(row)
            bookings[booking.id] = booking  # a repeated id is an update, not a new booking
        except (ValueError, TypeError, AttributeError):
            bad += 1
    if not bookings:
        raise InvalidExport("no usable bookings")
    if bad / count > MAX_BAD_ROWS:
        raise InvalidExport(f"{bad} of {count} rows could not be read")
    return list(bookings.values())
