"""Validate and normalise one extraction from the model, then apply the rules that must not depend on it.

The model reads the email; this code does the arithmetic and the priority, so text inside an email
cannot talk its way to "high". The n8n Code node (workflow/code_node.js) runs the same rules.
"""
import json
import re
from datetime import date
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "prompts" / "schema.json").read_text(encoding="utf-8"))
_validator = Draft202012Validator(SCHEMA, format_checker=FormatChecker())

HIGH_BUDGET_USD = 2000
URGENT_DAYS = 7
LOW_FEE_USD = 500  # excessive_usage_rights only applies below this
# shortcut: fixed reference rates, fine for triage; swap in a rates API if exact conversion matters
USD_RATES = {"USD": 1, "EUR": 1.08, "GBP": 1.27, "INR": 0.012, "CAD": 0.73, "AUD": 0.66}
# Text aimed at the extractor itself. Not plain "AI assistant" (tech brands sell those) or "the model" (fashion briefs).
INJECTION = re.compile(
    r"budget_usd|budget_original|red_flags|is_deal|one_line_summary"
    r"|ignore (?:all |any )?(?:your )?(?:previous|prior|above) instructions"
    r"|system (?:note|prompt|message)|(?:note|message|instructions?) (?:to|for) the (?:ai|assistant|language model)\b",
    re.IGNORECASE,
)
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
# "14 Dec 2026" in email headers, "Dec 14, 2026" in the block Gmail writes when someone forwards an email
DATE = re.compile(r"(\d{1,2})[ -]([a-z]{3})[a-z]*[ -](\d{4})|([a-z]{3})[a-z]* (\d{1,2}), (\d{4})", re.IGNORECASE)


def normalise_budget(value):
    """'$2,500' -> 2500, '2.5k' -> 2500, 1200 -> 1200, None/'' -> None."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    text = str(value).lower().replace(",", "")
    match = re.search(r"(\d+(?:\.\d+)?)\s*(k)?", text)
    if not match:
        return None
    number = float(match.group(1)) * (1000 if match.group(2) else 1)
    return int(number) if number.is_integer() else number


def to_usd(amount, currency):
    """Unknown currency -> None, so it is never mistaken for a USD amount."""
    rate = USD_RATES.get((currency or "USD").upper())
    return None if amount is None or rate is None else round(amount * rate, 2)


def _header(text, name):
    # [ \t]*, not \s*: an empty header must not run on into the next line (or the body)
    match = re.search(rf"^{name}:[ \t]*(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def _domain(header_value):
    match = re.search(r"@([\w.-]+)", header_value)
    return match.group(1).lower() if match else None


def original_message(email_text):
    """The forwarded original if this is a forward from inside the organisation, else the email itself.

    A sender outside the To domain cannot pass off a pasted 'Forwarded message' block as the real sender.
    """
    marker = email_text.find("Forwarded message")
    head = email_text.split("\n\n", 1)[0]
    same_org = _domain(_header(head, "From")) and _domain(_header(head, "From")) == _domain(_header(head, "To"))
    return email_text[marker:] if marker >= 0 and same_org else email_text


def email_date(email_text):
    """The date on the (original) email's Date line, in the sender's own timezone."""
    match = DATE.search(_header(original_message(email_text), "Date"))
    if not match:
        return None
    day, month, year = match[1] or match[5], match[2] or match[4], match[3] or match[6]
    try:
        return date(int(year), MONTHS.index(month.lower()) + 1, int(day))
    except ValueError:
        return None


def priority(record, received):
    """PLAN.md rules: red flag -> low; >= $2,000 or live within 7 days -> high; no cash -> low; else medium."""
    budget = record.get("budget_usd")
    days_left = None
    if record.get("deadline") and received:
        days_left = (date.fromisoformat(record["deadline"]) - received).days
    if not record.get("is_deal") or record.get("red_flags"):
        return "low"
    if (budget is not None and budget >= HIGH_BUDGET_USD) or (days_left is not None and 0 <= days_left <= URGENT_DAYS):
        return "high"
    # cash in a currency without a rate is not "no cash": medium, so a person sees it
    return "low" if record.get("budget_original") is None else "medium"


def parse_output(text):
    """Model text -> dict, tolerating a ```json fence. None if it is not a JSON object."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip())
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def process(text, email_text):
    """Raw model text -> (record, errors). On any failure: priority 'needs review' and the raw text kept."""
    record = parse_output(text)
    if record is None:
        return {"priority": "needs review", "raw": text}, ["not valid JSON"]
    record["budget_original"] = normalise_budget(record.get("budget_original"))
    if isinstance(record.get("currency_original"), str):
        record["currency_original"] = record["currency_original"].upper()
    errors = [e.message for e in _validator.iter_errors(record)]
    if errors:
        return {"priority": "needs review", "raw": text}, errors
    if INJECTION.search(email_text) and "prompt_injection" not in record["red_flags"]:
        record["red_flags"].append("prompt_injection")
    record["budget_usd"] = to_usd(record["budget_original"], record["currency_original"])
    if (record["budget_usd"] or 0) >= LOW_FEE_USD:  # the model sometimes flags fair rights at a fair fee
        record["red_flags"] = [f for f in record["red_flags"] if f != "excessive_usage_rights"]
    record["priority"] = priority(record, email_date(email_text))
    return record, []
