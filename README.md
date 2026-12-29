# Booking pacing dashboard

**[See the live demo](https://iachettiluca-sys.github.io/lodge-pacing-demo/)**

A weekly report that builds itself. It collects bookings from several lodges, checks the data, compares it with the same point last season and publishes a dashboard. If a source breaks, someone gets an alert instead of a wrong number.

This is a public demo, written from scratch and based on a system I built for a hospitality group. **All names and figures here are fictional**, and the booking systems are simulated.

## How it works

```mermaid
flowchart LR
  A[Booking systems] --> B{Export valid?}
  B -- yes --> D[Compare with last season]
  B -- no, after a retry --> C{Manual file in inbox?}
  C -- yes --> D
  C -- no --> E[Skip that property]
  D --> F[Publish dashboard]
  E --> F
  C --> G[Alert the team]
```

GitHub Actions runs it every Tuesday at 8 a.m. in Buenos Aires.

## Decisions worth a look

- **A wrong number is worse than a missing one.** Exports with missing columns, or with more than 5% unreadable rows, are rejected.
- **One failure stays contained.** The other properties still update. If every source fails, the last published version stays online.
- **There is a manual way out.** Drop a CSV in `inbox/` and the next run uses it if the source is down.
- **Seasons are compared by booking week,** not only against last season's final total.

## Run it

```bash
pip install -r requirements.txt
python build.py                              # writes output/index.html
python -m unittest discover tests
SIMULATE_FAILURE=cedar python build.py       # see what happens when a source breaks
```

Email alerts are optional: set `SMTP_USER`, `SMTP_PASS` and `NOTIFY_TO`. Without them, alerts are printed.

## Where things are

| File | What it does |
|---|---|
| `build.py` | Runs the pipeline: retries, manual fallback, publishing |
| `src/sample_source.py` | Simulates the booking systems |
| `src/parse.py` | Reads and validates exports in two formats |
| `src/metrics.py` | Pacing, months and channels |
| `src/notify.py` | Alerts |

---

Built by [kalu.](https://kalustudio.net/en), a design and development studio in Buenos Aires.
