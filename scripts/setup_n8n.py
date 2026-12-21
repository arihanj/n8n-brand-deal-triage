"""Start n8n in Docker and load the workflow into it. No Google, Slack or Gmail account needed.

    python scripts/setup_n8n.py

ANTHROPIC_API_KEY goes from .env into n8n's encrypted credential store through a pipe: it is never printed and
never written to a file. Safe to re-run: a workflow that is already in n8n is left as it is, with your changes.
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

from dotenv import load_dotenv

from validate import ROOT

URL = "http://127.0.0.1:5678"
WORKFLOW_ID = json.loads((ROOT / "workflow" / "brand_deal_triage.json").read_text(encoding="utf-8"))["id"]


def compose(*args, **kwargs):
    return subprocess.run(["docker", "compose", *args], cwd=ROOT, text=True, encoding="utf-8", **kwargs)


def n8n(script, key="", **kwargs):
    """Run a shell script inside the n8n container and return its output."""
    result = compose("exec", "-T", "n8n", "sh", "-ec", script, capture_output=True, **kwargs)
    if result.returncode:
        output = result.stdout + result.stderr
        sys.exit("ERROR from n8n:\n" + (output.replace(key, "[key]") if key else output))
    return result.stdout


def wait_for(path, wanted, seconds=120):
    """Poll an n8n address until the answer (an error page counts) contains the wanted text."""
    for _ in range(seconds):
        try:
            with urllib.request.urlopen(URL + path, timeout=2) as reply:
                body = reply.read()
        except urllib.error.HTTPError as error:
            body = error.read()
        except OSError:
            body = b""
        if wanted in body.decode(errors="replace"):
            return
        time.sleep(1)
    sys.exit(f"ERROR: no answer from n8n within {seconds} s. See: docker compose logs n8n")


def main():
    load_dotenv(ROOT / ".env")
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key or key == "your-key-here":
        sys.exit("ERROR: set ANTHROPIC_API_KEY in .env first.")
    output = ROOT / "n8n_output"
    output.mkdir(exist_ok=True)  # or Docker creates it, owned by root on Linux
    output.chmod(0o777)  # n8n runs as another user inside the container and must be able to write here
    compose("up", "-d", check=True)
    wait_for("/healthz/readiness", "ok")
    if WORKFLOW_ID in n8n("n8n list:workflow"):
        print(f"The workflow is already in n8n; left as it is. Editor: {URL}\n"
              "Not running? Open it and press Publish. New API key? Update 'Anthropic API key' under Credentials there.")
        return
    credential = [{"id": "anthropicApiKey1", "name": "Anthropic API key", "type": "httpHeaderAuth",
                   "data": {"name": "x-api-key", "value": key}}]
    n8n(f"""n8n import:credentials --input=/dev/stdin
            n8n import:workflow --input=/workflow/brand_deal_triage.json
            n8n publish:workflow --id={WORKFLOW_ID}""", key, input=json.dumps(credential))
    wait_for("/webhook/brand-deal-samples", "POST request")  # the 404 for a GET names POST once the workflow is live
    print(f"Ready. Next: python scripts/run_n8n_samples.py. Editor: {URL}")


if __name__ == "__main__":
    main()
