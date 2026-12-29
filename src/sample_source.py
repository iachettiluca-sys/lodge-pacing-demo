"""Stand-in for the booking systems: writes fictional exports.

In a real deployment this module is replaced by one that logs in to each system
and downloads its export. The rest of the pipeline does not change.
"""
import csv
import datetime as dt
import io
import os
import random

from seasons import WINDOW_WEEKS

MONTH_WEIGHTS = [(11, 12), (12, 20), (1, 24), (2, 21), (3, 15), (4, 8)]
HEADER = ["id", "status", "check_in", "guests", "bed_nights", "total", "created_on", "channel"]


class SourceError(RuntimeError):
    pass


def fetch(prop: dict, start: dt.date, today: dt.date, channels: list[str]) -> bytes:
    if prop["key"] in os.environ.get("SIMULATE_FAILURE", "").split(","):
        raise SourceError("booking system did not respond (simulated)")

    # Fixed seed: a season always contains the same bookings, revealed over time.
    rng = random.Random(f"{prop['key']}-{start.year}")
    target = prop["nights"] * rng.uniform(0.92, 1.12)
    opened = start - dt.timedelta(weeks=WINDOW_WEEKS)
    semicolon = prop["format"] == "semicolon"
    date_format = "%d/%m/%Y" if semicolon else "%Y-%m-%d"

    out = io.StringIO()
    writer = csv.writer(out, delimiter=";" if semicolon else ",")
    writer.writerow(HEADER)
    total_nights = number = 0
    while total_nights < target:
        number += 1
        month = rng.choices(*zip(*MONTH_WEIGHTS))[0]
        year = start.year if month >= 11 else start.year + 1
        check_in = dt.date(year, month, rng.randint(1, 28))
        lead = int((check_in - opened).days * rng.betavariate(2.2, 2.6))
        created = check_in - dt.timedelta(days=max(3, lead))
        guests = rng.choice([1, 2, 2, 2, 3, 4, 4, 6])
        nights = guests * rng.randint(2, 6)
        price = round(nights * prop["rate"] * rng.uniform(0.85, 1.15))
        tentative = rng.random() < 0.13
        channel = rng.choices(channels, weights=[45, 35, 20])[0]
        total_nights += nights
        if created <= today:
            writer.writerow([
                f"{prop['key']}-{number}", "Tentative" if tentative else "Confirmed",
                check_in.strftime(date_format), guests, nights, price,
                created.strftime(date_format), channel,
            ])
    return out.getvalue().encode("utf-8")
