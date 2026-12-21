"""Run the extraction prompt on one email: live (cached in .cache/) or replayed from demo_cache/."""
import hashlib
import json
import re
import os
from pathlib import Path

from dotenv import load_dotenv

from validate import ROOT, SCHEMA, process

load_dotenv(ROOT / ".env")

SYSTEM_PROMPT = (ROOT / "prompts" / "extract.md").read_text(encoding="utf-8")
API_SCHEMA = {k: v for k, v in SCHEMA.items() if k not in ("$schema", "title")}
CACHE_DIR = ROOT / ".cache"
DEMO_DIR = ROOT / "demo_cache"
MAX_TOKENS = 500


def model_name():
    return os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")


def demo_mode():
    return os.getenv("DEMO_MODE", "true").strip().lower() != "false"


def user_message(email_text):
    # neutralise every <email>/</email> variant so an email cannot close the data block and add its own
    safe = re.sub(r"<\s*(/?)\s*email\b[^>]*>", r"[\1email]", email_text, flags=re.IGNORECASE)
    return "<email>\n" + safe.strip() + "\n</email>"


def cache_key(email_text):
    blob = json.dumps([model_name(), SYSTEM_PROMPT, API_SCHEMA, user_message(email_text)], sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:24]


def call_api(email_text, client=None):
    """One live Messages API call. Returns {"text", "stop_reason", "usage"}."""
    import anthropic

    client = client or anthropic.Anthropic()
    response = client.messages.create(
        model=model_name(),
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message(email_text)}],
        # Haiku 5.5 rejects any temperature; thinking off + a schema keep the output short and fixed-shape
        thinking={"type": "disabled"},
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": API_SCHEMA}},
    )
    text = "".join(block.text for block in response.content if block.type == "text")
    usage = {"input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens}
    return {"text": text, "stop_reason": response.stop_reason, "usage": usage}


def extract(email_text, client=None, cache_dir=None):
    """Email text -> (record, errors, raw). Demo mode never calls the API."""
    key = cache_key(email_text)
    if demo_mode():
        path = DEMO_DIR / f"{key}.json"
        if not path.exists():
            raise FileNotFoundError(
                f"demo_cache/ has no recorded reply for this email and prompt ({path.name}). Record one with "
                "DEMO_MODE=false python scripts/record_demo.py (needs ANTHROPIC_API_KEY in .env)."
            )
        raw = json.loads(path.read_text(encoding="utf-8"))
    else:
        cache_dir = Path(cache_dir or CACHE_DIR)
        path = cache_dir / f"{key}.json"
        if path.exists():
            raw = json.loads(path.read_text(encoding="utf-8"))
        else:
            raw = call_api(email_text, client)
            cache_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(raw, indent=2), encoding="utf-8")
    if raw["stop_reason"] not in ("end_turn", "stop_sequence"):
        return {"priority": "needs review", "raw": raw["text"]}, [f"stop_reason {raw['stop_reason']}"], raw
    record, errors = process(raw["text"], email_text)
    return record, errors, raw
