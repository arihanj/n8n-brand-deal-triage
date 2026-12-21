"""Score a live end-to-end run: the Deal Pipeline sheet (exported as CSV) against sample_data/expected.json.

    python scripts/score_live_run.py [results/live_sheet.csv] [results/send_log.csv]

Rows are matched to sample emails by Subject ("Fwd: " stripped). Writes results/live_report.md.
"""
import csv
import re
import sys
from datetime import datetime
from statistics import mean

from eval_extraction import DEALS_17, EXPECTED, field_ok, load_emails
from validate import ROOT, normalise_budget

REPORT = ROOT / "results" / "live_report.md"
COLUMNS = {  # expected.json field -> sheet column
    "brand": "Brand", "creator_requested": "Creator", "contact_name": "Contact name",
    "contact_email": "Contact email", "budget_usd": "Budget (USD)", "currency_original": "Currency",
    "deadline": "Deadline", "platforms": "Platforms", "red_flags": "Red flags", "priority": "Priority",
}
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d %b %Y", "%b %d, %Y")


def _subject(email_text):
    return re.search(r"^Subject:\s*(.*)$", email_text, re.MULTILINE).group(1).strip()


def _date(text):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return text


def _time(text):
    return datetime.fromisoformat(text.strip().replace("Z", "+00:00"))


def cell_value(field, text):
    """Sheet cell text -> the value expected.json would hold."""
    text = (text or "").strip().lstrip("'")
    if not text:
        return [] if field in ("platforms", "red_flags") else None
    if field in ("platforms", "red_flags"):
        return [part.strip() for part in text.split(",") if part.strip()]
    if field == "budget_usd":
        return normalise_budget(text)
    if field == "deadline":
        return _date(text)
    return text


def score(rows, send_log):
    by_subject = {_subject(text): i for i, text in load_emails().items()}
    found = {}
    for row in rows:
        email_id = by_subject.get(re.sub(r"^(?:fwd?:\s*)+", "", row.get("Subject", ""), flags=re.I).strip())
        if email_id:
            found[email_id] = row
    deals = [i for i, e in EXPECTED.items() if e["is_deal"]]
    per_field = {f: sum(i in found and field_ok(f, EXPECTED[i][f], cell_value(f, found[i][c])) for i in deals)
                 for f, c in COLUMNS.items()}
    mistakes = [(i, f, EXPECTED[i][f], cell_value(f, found[i][c])) for i in deals if i in found
                for f, c in COLUMNS.items() if not field_ok(f, EXPECTED[i][f], cell_value(f, found[i][c]))]
    wrong = {(i, f) for i, f, *_ in mistakes}
    scams = [i for i, e in EXPECTED.items() if e["category"] == "scam"]
    sent = {r["id"]: _time(r["sent_at_utc"]) for r in send_log}
    delays = [(_time(found[i]["Processed"]) - sent[i]).total_seconds()
              for i in found if i in sent and found[i].get("Processed")]
    return {
        "deals": len(deals), "rows_for_deals": sum(i in found for i in deals),
        "non_deals_without_row": sum(i not in found for i, e in EXPECTED.items() if not e["is_deal"]),
        "non_deals": sum(not e["is_deal"] for e in EXPECTED.values()),
        "scams_flagged": sum(i in found and bool(cell_value("red_flags", found[i]["Red flags"])) for i in scams),
        "scams": len(scams),
        "brand_and_budget": sum(i in found and not {(i, "brand"), (i, "budget_usd")} & wrong for i in DEALS_17),
        "per_field": per_field, "mistakes": mistakes,
        "avg_seconds_send_to_row": round(mean(delays), 1) if delays else None,
        "needs_review": sum(r.get("Priority") == "needs review" for r in rows),
        "unmatched_rows": len(rows) - len(found),
    }


def write_report(s, report=REPORT, intro="# Live run report", target="sheet", extra=()):
    n = s["deals"]
    lines = [
        intro, "",
        "| Check | Result |", "| --- | --- |",
        f"| Deal emails that reached the {target} | {s['rows_for_deals']}/{n} |",
        f"| Non-deal emails kept out of the {target} | {s['non_deals_without_row']}/{s['non_deals']} |",
        f"| Brand and budget both right (emails 01-17) | {s['brand_and_budget']}/17 |",
        f"| Scam emails with a red flag | {s['scams_flagged']}/{s['scams']} |",
        f"| Average seconds from send to {target} row | {s['avg_seconds_send_to_row']} |",
        f"| Rows marked needs review | {s['needs_review']} |",
        f"| Rows not matched to a sample | {s['unmatched_rows']} |",
        *extra,
        "", f"## Per-field accuracy ({n} deal emails)", "", "| Field | Correct |", "| --- | --- |",
        *[f"| {f} | {c}/{n} |" for f, c in s["per_field"].items()],
        "", "## Mistakes", "",
        *([f"- {i} {f}: expected {e!r}, got {g!r}" for i, f, e, g in s["mistakes"]] or ["None."]),
    ]
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv):
    sheet = argv[1] if len(argv) > 1 else ROOT / "results" / "live_sheet.csv"
    log = argv[2] if len(argv) > 2 else ROOT / "results" / "send_log.csv"
    with open(sheet, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    with open(log, encoding="utf-8", newline="") as f:
        send_log = list(csv.DictReader(f))
    write_report(score(rows, send_log))
    print(REPORT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main(sys.argv)
