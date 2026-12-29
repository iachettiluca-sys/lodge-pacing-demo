#!/usr/bin/env python3
"""Fetch, validate, compare and publish. One broken source never blocks the others."""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from metrics import summarize  # noqa: E402
from notify import alert  # noqa: E402
from parse import InvalidExport, parse_export  # noqa: E402
from sample_source import SourceError, fetch  # noqa: E402
from seasons import season_label, season_start  # noqa: E402


def load(prop, start, today, channels, problems, attempts=2, wait=1):
    """Try the source, then the manual inbox. Returns None if neither works."""
    error = None
    for attempt in range(attempts):
        try:
            return parse_export(fetch(prop, start, today, channels))
        except (SourceError, InvalidExport) as e:
            error = e
            if attempt + 1 < attempts:
                time.sleep(wait)
    manual = ROOT / "inbox" / f"{prop['key']}.csv"
    if manual.exists():
        try:
            bookings = parse_export(manual.read_bytes())
            problems.append(f"{prop['name']}: {error}. Used the manual file instead.")
            return bookings
        except (InvalidExport, UnicodeDecodeError) as e:
            error = f"{error}; manual file rejected: {e}"
    problems.append(f"{prop['name']}: {error}. Skipped this week.")
    return None


def build(today: dt.date, out: Path) -> list[str]:
    config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    channels, problems, results = config["channels"], [], []
    start = season_start(today)
    previous_start = dt.date(start.year - 1, 11, 1)

    for prop in config["properties"]:
        entry = {"key": prop["key"], "name": prop["name"], "region": prop["region"], "data": None}
        current = load(prop, start, today, channels, problems)
        if current is not None:
            previous = load(prop, previous_start, today, channels, problems)
            if previous is not None:
                entry["data"] = summarize(current, previous, start, previous_start, today, channels)
                for name in entry["data"]["unknown_channels"]:
                    problems.append(f"{prop['name']}: unclassified channel {name!r}.")
        results.append(entry)

    if not any(r["data"] for r in results):
        alert(problems)
        raise SystemExit("No source worked; keeping the last published version.")

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)
    html = env.get_template("dashboard.html").render(
        payload=json.dumps(results).replace("<", "\\u003c"),
        updated=f"{today.day} {today:%B %Y}",
        season=season_label(start), last_season=season_label(previous_start),
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    if problems:
        alert(problems)
    return problems


if __name__ == "__main__":
    build(dt.date.today(), ROOT / "output" / "index.html")
    print("Dashboard written to output/index.html")
