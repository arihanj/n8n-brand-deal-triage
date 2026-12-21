"""Send the sample emails to the TEST Gmail inbox, one every 10 seconds.

Gmail's SMTP rewrites the From line to the account that logs in, so each sample is sent as a forward
(the way a manager forwards brand mail into a triage inbox) and keeps its original From and Date inside.

    python scripts/send_samples.py                 # all 21
    python scripts/send_samples.py --only 01,05    # a subset
    python scripts/send_samples.py --dry-run       # print, send nothing

Needs in .env: TEST_GMAIL_ADDRESS and TEST_GMAIL_APP_PASSWORD. Gmail can mark mail you send to yourself
as read; to have it arrive unread, also set SENDER_GMAIL_ADDRESS and SENDER_GMAIL_APP_PASSWORD (a second account).
"""
import argparse
import csv
import os
import smtplib
import time
from datetime import datetime, timezone
from email.message import EmailMessage

from dotenv import load_dotenv

from eval_extraction import load_emails
from validate import ROOT

SEND_LOG = ROOT / "results" / "send_log.csv"


def as_forward(email_text):
    """Sample file text -> (subject, body) of a Gmail-style forward."""
    head, _, body = email_text.partition("\n\n")
    headers = dict(line.split(":", 1) for line in head.splitlines() if ":" in line)
    headers = {k.strip(): v.strip() for k, v in headers.items()}
    original = "\n".join(f"{k}: {headers[k]}" for k in ("From", "Date", "Subject", "To") if k in headers)
    return f"Fwd: {headers['Subject']}", f"---------- Forwarded message ---------\n{original}\n\n{body.strip()}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="comma-separated ids, e.g. 01,05")
    parser.add_argument("--delay", type=float, default=10, help="seconds between emails (default 10)")
    parser.add_argument("--dry-run", action="store_true", help="print the first message and send nothing")
    args = parser.parse_args()

    emails = load_emails()
    ids = args.only.split(",") if args.only else list(emails)
    missing = [i for i in ids if i not in emails]
    if missing:
        parser.error(f"no such sample: {', '.join(missing)}")

    if args.dry_run:
        subject, body = as_forward(emails[ids[0]])
        print(f"Subject: {subject}\n\n{body}\n({len(ids)} emails would be sent)")
        return

    load_dotenv(ROOT / ".env")
    to_addr = os.getenv("TEST_GMAIL_ADDRESS")
    from_addr = os.getenv("SENDER_GMAIL_ADDRESS") or to_addr
    password = os.getenv("SENDER_GMAIL_APP_PASSWORD") or os.getenv("TEST_GMAIL_APP_PASSWORD")
    if not to_addr or password in (None, "", "your-app-password"):  # empty, or untouched .env.example values
        print("Skipped, nothing sent: set TEST_GMAIL_ADDRESS and TEST_GMAIL_APP_PASSWORD in .env to send the samples.")
        return

    SEND_LOG.parent.mkdir(exist_ok=True)
    new_log = not SEND_LOG.exists()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp, SEND_LOG.open("a", newline="", encoding="utf-8") as log:
        smtp.login(from_addr, password)
        writer = csv.writer(log)
        if new_log:
            writer.writerow(["id", "subject", "sent_at_utc"])
        for n, email_id in enumerate(ids):
            if n:
                time.sleep(args.delay)
            subject, body = as_forward(emails[email_id])
            msg = EmailMessage()
            msg["From"], msg["To"], msg["Subject"] = from_addr, to_addr, subject
            msg.set_content(body)
            smtp.send_message(msg)
            writer.writerow([email_id, subject, datetime.now(timezone.utc).isoformat(timespec="seconds")])
            log.flush()
            print(f"sent {email_id}: {subject}")


if __name__ == "__main__":
    main()
