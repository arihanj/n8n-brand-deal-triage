"""Record demo_cache/ from one live run on the 21 fake sample emails. Needs ANTHROPIC_API_KEY in .env.

Re-run after changing prompts/extract.md or prompts/schema.json, then commit demo_cache/.
"""
import os

os.environ["DEMO_MODE"] = "false"  # set before extract.py reads .env (load_dotenv never overrides it)

from eval_extraction import load_emails  # noqa: E402
from extract import DEMO_DIR, extract  # noqa: E402

for email_id, text in load_emails().items():
    record, errors, _ = extract(text, cache_dir=DEMO_DIR)
    print(email_id, record.get("priority"), errors or "")
print(f"Saved to {DEMO_DIR}")
