"""Fail loudly if the exported n8n workflow contains anything that looks like a secret or personal data.

Usage: python scripts/check_export.py [workflow/brand_deal_triage.json]
Exit 0 and print OK if clean; exit 1 with one line per finding (pattern, JSON path, redacted snippet).
n8n exports reference credentials as {"id": ..., "name": ...}; those contain no secret and pass.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EXPORT = ROOT / "workflow" / "brand_deal_triage.json"

PATTERNS = {
    "Anthropic API key": re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}"),
    "OpenAI-style sk- key": re.compile(r"\bsk-(?!ant-)[A-Za-z0-9_-]{20,}"),
    "Slack token": re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,}"),
    "GitHub token": re.compile(r"\b(?:gh[po]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    "Google API key": re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    "Google OAuth client secret": re.compile(r"GOCSPX-[A-Za-z0-9_-]{20,}"),
    "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
SECRET_KEYS = {"password", "token", "secret", "apikey", "accesstoken", "refreshtoken", "clientsecret"}
SECRET_KEY_WORDS = ("token", "secret", "password", "apikey")
BLOB = re.compile(r"[A-Za-z0-9+/=_-]{32,}")  # long base64 or hex
# Fake scam samples use webmail on purpose; webmail domains are real, so there only the exact fake address passes.
WEBMAIL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "yahoo.com", "icloud.com"}
FAKE_DATA = [*(ROOT / "sample_data" / "emails").glob("*.txt"), ROOT / "prompts" / "extract.md"]


def known_fakes():
    """Addresses and fictional domains from the repo's own fake data (the Build request node embeds the prompt)."""
    addresses = {m.lower() for p in FAKE_DATA for m in EMAIL.findall(p.read_text(encoding="utf-8"))}
    return addresses, {a.split("@")[1] for a in addresses} - WEBMAIL


def redact(text):
    return f"{text[:4]}... ({len(text)} chars)" if len(text) >= 12 else f"*** ({len(text)} chars)"


def walk(node, path="$", key=None):
    """Yield (path, key, value) for every string in the JSON tree. Paths name n8n nodes: $.nodes[2](Validate)."""
    if isinstance(node, str):
        yield path, key, node
    elif isinstance(node, dict):
        for child_key, value in node.items():
            yield from walk(value, f"{path}.{child_key}", child_key)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            name = item.get("name") if isinstance(item, dict) else None
            yield from walk(item, f"{path}[{i}]" + (f"({name})" if isinstance(name, str) else ""), key)


def scan(data):
    """Parsed export -> list of (what, where, redacted snippet)."""
    addresses, domains = known_fakes()
    findings = []
    for where, key, value in walk(data):
        for what, pattern in PATTERNS.items():
            findings += [(what, where, redact(m)) for m in pattern.findall(value)]
        for address in EMAIL.findall(value):
            domain = address.split("@")[1].lower()
            if not (domain == "example.com" or domain.endswith(".example") or domain in domains
                    or address.lower() in addresses):
                findings.append(("email address", where, f"{address[0]}***@{domain}"))
        name = re.sub(r"[^a-z0-9]", "", (key or "").lower())
        if name in SECRET_KEYS and value.strip():
            findings.append((f'non-empty "{key}" value', where, redact(value.strip())))
        elif any(word in name for word in SECRET_KEY_WORDS) and BLOB.fullmatch(value.strip()):
            findings.append((f'long base64/hex blob in "{key}"', where, redact(value.strip())))
    return findings


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    path = Path(argv[0]) if argv else DEFAULT_EXPORT
    if not path.is_file():
        print(f"ERROR: {path} not found. Export the workflow from n8n first.", file=sys.stderr)
        return 1
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        print(f"ERROR: {path} is not valid JSON: {error}", file=sys.stderr)
        return 1
    findings = scan(data)
    for what, where, snippet in findings:
        print(f"LEAK: {what} at {where}: {snippet}", file=sys.stderr)
    if findings:
        print(f"FAILED: {len(findings)} possible secret(s) or personal data in {path}. Remove them; "
              "n8n should reference credentials by name only.", file=sys.stderr)
        return 1
    print(f"OK: no secrets or personal data found in {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
