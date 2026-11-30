"""Sends the daily email with the new jobs, grouped by company, through Gmail.

The credentials are NEVER written in the code. They are read from environment
variables (on your computer, from the .env file; on GitHub, from Secrets):

    GMAIL_USER          the Gmail address that sends the email
    GMAIL_APP_PASSWORD  a 16 letter Google "App Password" (not your normal password)
    EMAIL_TO            who receives it (optional; defaults to GMAIL_USER).
                        Several addresses can be separated by commas.
"""

import html
import os
import smtplib
import ssl
from datetime import date
from email.message import EmailMessage

from dotenv import load_dotenv

from .config import ROOT

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465  # SSL


def _credentials() -> tuple[str, str, list[str]]:
    load_dotenv(ROOT / ".env")  # does nothing if the file does not exist (e.g. on GitHub)
    user = os.environ.get("GMAIL_USER", "").strip()
    password = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()
    to = os.environ.get("EMAIL_TO", "").strip() or user
    missing = [name for name, value in
               (("GMAIL_USER", user), ("GMAIL_APP_PASSWORD", password)) if not value]
    if missing:
        raise RuntimeError(f"Missing setting(s): {', '.join(missing)}. "
                           "Add them to the .env file (or to GitHub Secrets).")
    return user, password, [a.strip() for a in to.split(",") if a.strip()]


def _years(job) -> str:
    return f"{job.years_required}+ yrs" if job.years_required else "yrs not stated"


def _error_lines(results) -> list[str]:
    """Groups companies that failed for the same reason into one short line."""
    by_reason: dict[str, list[str]] = {}
    for r in results:
        if r.status == "error":
            reason = r.note.split(" for url")[0]  # drop the long web address
            by_reason.setdefault(reason, []).append(r.name)
    return [f"Could not be checked today ({reason}): {', '.join(names)}"
            for reason, names in by_reason.items()]


def _groups(results):
    """Companies that have new jobs, newest jobs first inside each one."""
    for r in results:
        if r.new_jobs:
            yield r.name, sorted(r.new_jobs, key=lambda j: j.posted or "", reverse=True)


def build_text(results) -> str:
    lines = []
    for company, jobs in _groups(results):
        lines.append(f"\n{company} ({len(jobs)})")
        for j in jobs:
            lines.append(f"  - {j.title}\n    {j.location} | posted {j.posted or 'n/a'} | {_years(j)}"
                         f"\n    Apply: {j.url}")
    unsupported = [r.name for r in results if r.status == "unsupported"]
    for line in _error_lines(results):
        lines.append("\n" + line)
    if unsupported:
        lines.append("\nNot supported (check by hand): " + ", ".join(unsupported))
    return "\n".join(lines).strip() + "\n"


def build_html(results) -> str:
    e = html.escape
    parts = ['<div style="font-family:Arial,sans-serif;font-size:14px;color:#222">']
    for company, jobs in _groups(results):
        parts.append(f'<h3 style="margin:18px 0 6px">{e(company)} ({len(jobs)})</h3><ul style="margin:0">')
        for j in jobs:
            parts.append(
                f'<li style="margin-bottom:8px"><a href="{e(j.url, quote=True)}">{e(j.title)}</a><br>'
                f'<span style="color:#555">{e(j.location)} | posted {e(j.posted or "n/a")} '
                f'| {_years(j)}</span></li>')
        parts.append("</ul>")
    unsupported = [r.name for r in results if r.status == "unsupported"]
    footer = [e(line) for line in _error_lines(results)]
    if unsupported:
        footer.append("Not supported (check by hand): " + e(", ".join(unsupported)))
    if footer:
        parts.append('<p style="color:#777;font-size:12px;margin-top:24px">' + "<br>".join(footer) + "</p>")
    parts.append("</div>")
    return "".join(parts)


def build_message(results, sender: str, recipients: list[str]) -> EmailMessage:
    total = sum(len(r.new_jobs) for r in results)
    companies = sum(1 for r in results if r.new_jobs)
    msg = EmailMessage()
    msg["Subject"] = (f"{total} new finance job{'s' if total != 1 else ''} "
                      f"at {companies} compan{'ies' if companies != 1 else 'y'} ({date.today():%b %d})")
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg.set_content(build_text(results))
    msg.add_alternative(build_html(results), subtype="html")
    return msg


def send_email(results) -> None:
    user, password, recipients = _credentials()
    msg = build_message(results, user, recipients)
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ssl.create_default_context(), timeout=60) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)
