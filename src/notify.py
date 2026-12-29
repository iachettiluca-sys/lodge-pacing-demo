"""Sends alerts by email, or prints them when SMTP is not configured."""
import os
import smtplib
import ssl
from email.message import EmailMessage


def alert(problems: list[str]) -> None:
    body = "The weekly update needs attention:\n\n" + "\n".join(f"- {p}" for p in problems)
    print(body)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as f:
            f.write(body + "\n")

    user, password = os.environ.get("SMTP_USER"), os.environ.get("SMTP_PASS")
    if not (user and password):
        return
    msg = EmailMessage()
    msg["Subject"] = "Booking dashboard: update with problems"
    msg["From"], msg["To"] = user, os.environ.get("NOTIFY_TO") or user
    msg.set_content(body)
    with smtplib.SMTP(os.environ.get("SMTP_HOST") or "smtp.gmail.com", 587, timeout=30) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(user, password)
        smtp.send_message(msg)
