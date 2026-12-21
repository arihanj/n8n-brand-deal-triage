"""Send the 21 fake sample emails through the workflow running in local n8n, then score what it wrote.

    python scripts/setup_n8n.py                      # once: starts n8n and loads the workflow
    python scripts/run_n8n_samples.py                # all 21, then writes results/n8n_run/report.md
    python scripts/run_n8n_samples.py --only 01,13   # just send these: no scoring, the last report stays

Each email goes to the workflow's Sample webhook, one at a time. The answer comes back once the last node has
finished, so the measured time covers the whole run: filter, Claude call, checks and the line in the local file.
"""
import argparse
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from statistics import median

from eval_extraction import load_emails
from score_live_run import score, write_report
from validate import ROOT

WEBHOOK = "http://127.0.0.1:5678/webhook/brand-deal-samples"  # not localhost: Windows tries IPv6 first and adds 2 s
OUTPUT = ROOT / "n8n_output" / "deals.jsonl"  # git-ignored: with Gmail connected it would hold real emails
REPORT = ROOT / "results" / "n8n_run" / "report.md"


def as_gmail(email_id, email_text):
    """Sample file text -> the fields the Gmail Trigger gives with Simplify off."""
    head, _, body = email_text.partition("\n\n")
    headers = dict(line.split(": ", 1) for line in head.splitlines())
    received = parsedate_to_datetime(headers["Date"]).astimezone(timezone.utc)
    return {"id": email_id, "subject": headers["Subject"], "date": received.isoformat(),
            "from": {"text": headers["From"]}, "to": {"text": headers["To"]},
            "headers": {"date": f"Date: {headers['Date']}"}, "text": body}


def send(email):
    """Post one email and wait for the run to finish. Returns the seconds it took."""
    request = urllib.request.Request(WEBHOOK, json.dumps(email).encode(), {"content-type": "application/json"})
    start = time.perf_counter()
    try:
        urllib.request.urlopen(request, timeout=120).read()
    except urllib.error.HTTPError as error:
        raise SystemExit(f"ERROR: n8n answered {error.code} for email {email['id']}: {error.read().decode()[:300]}")
    except OSError as error:
        raise SystemExit(f"ERROR: cannot reach n8n ({error}). Run python scripts/setup_n8n.py first.")
    return time.perf_counter() - start


def sample_lines(start, sample_ids):
    """Lines n8n appended after byte `start`, for sample emails only: with Gmail connected, real emails land there too."""
    text = OUTPUT.read_bytes()[start:].decode("utf-8") if OUTPUT.exists() else ""
    return [line for line in text.split("\n") if line and json.loads(line).get("message_id") in sample_ids]


def wrong_channel(rows):
    return [r["message_id"] for r in rows
            if r["slack_channel"] != ("#deals-urgent" if r["priority"] == "high" else "#deals-inbox")]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="comma-separated ids, e.g. 01,13")
    args = parser.parse_args()
    emails = load_emails()
    ids = args.only.split(",") if args.only else list(emails)
    if set(ids) - set(emails):
        parser.error(f"no such sample: {', '.join(sorted(set(ids) - set(emails)))}")

    start = OUTPUT.stat().st_size if OUTPUT.exists() else 0  # never emptied: earlier lines may be real deals
    log, seconds = [], {}
    for email_id in ids:
        log.append({"id": email_id, "sent_at_utc": datetime.now(timezone.utc).isoformat()})
        seconds[email_id] = send(as_gmail(email_id, emails[email_id]))
        print(f"{email_id}  {seconds[email_id]:.1f} s")
    if args.only:
        return

    lines = sample_lines(start, set(ids))
    if not lines:
        raise SystemExit(f"ERROR: n8n wrote nothing to {OUTPUT}. Are the local file nodes still in the workflow?")
    rows = [{k: "" if v is None else str(v) for k, v in json.loads(line).items()} for line in lines]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.with_name("deals.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    wrong, times = wrong_channel(rows), sorted(seconds.values())
    write_report(score(rows, log), REPORT, target="local file", intro=(
        f"# n8n run report\n\n{len(ids)} sample emails sent through the workflow in local n8n on "
        f"{datetime.now():%d %b %Y}. The rows and Slack texts went to a local file (`deals.jsonl`), "
        "not to Google Sheets or Slack."), extra=(
        f"| Rows whose Slack channel matches their priority | {len(rows) - len(wrong)}/{len(rows)} |",
        f"| Seconds per email, sent to written: median / slowest | {median(times):.1f} / {times[-1]:.1f} |"))
    print(REPORT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
