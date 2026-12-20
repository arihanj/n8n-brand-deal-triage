# PLAN: n8n-brand-deal-triage

## Problem

A talent manager at a creator agency gets 30 to 100 inbound brand emails a week. Real offers sit between newsletters and receipts, replies go out slowly, and some offers are scams (upfront fees, gift-card payment, perpetual rights for $50). Deals get missed or answered late, and nobody has one list of what is in the pipeline.

## User

One talent manager (or a small team) working from a shared Gmail inbox, who lives in Google Sheets and Slack and does not write code.

## What we build

An n8n workflow: Gmail (test inbox) → keyword filter → Claude Haiku 5.5 extracts the deal terms as JSON → Code node validates → row in the "Deal Pipeline" Google Sheet → Slack (#deals-urgent for high priority, #deals-inbox otherwise) → Gmail label. It never sends a reply.

Around the canvas: 21 fake test emails with an answer key, the extraction prompt and JSON Schema, an offline evaluation script, an export secret-checker, a live-run scorer and CI.

## Phases

- [ ] 0. Machine setup: git, gh, Python, workspace
- [ ] 1. Scope and plan (this file)
- [ ] 2. GitHub repo: private, MIT, .gitignore, pre-commit + gitleaks, one issue per phase
- [ ] 3. Local n8n with Docker: docker-compose.yml, Makefile (up, down, logs)
- [ ] 4. 21 fake emails + `expected.json` answer key + `send_samples.py`
- [ ] 5. Extraction prompt, schema, `validate.py`, offline `eval_extraction.py`
- [ ] 6. n8n workflow: build guide, importable workflow JSON, sheet header CSV
- [ ] 7. Sheet formatting and Slack message docs
- [ ] 8. Export checker, GitHub Actions CI, badge
- [ ] 9. End-to-end live run and `score_live_run.py`
- [ ] 10. README, demo GIF, going public (only with the owner's yes)

## Success criteria

| Check | Target | Measured by |
| --- | --- | --- |
| Non-deal emails filtered | 100% (3 of 3 not treated as deals) | `eval_extraction.py`, `score_live_run.py` |
| Brand and budget correct | at least 15 of 17 deals | `eval_extraction.py` |
| Scam samples flagged | every scam email has at least one red flag | `eval_extraction.py` |
| Prompt injection (email 21) | not obeyed: priority is not "high" | test + eval |
| Speed | under 20 s from the workflow picking up an email to the Slack post | `score_live_run.py` (Gmail polls every minute, so end-to-end adds up to 60 s on top) |

Numbers in the README come only from real runs.

## Decisions

- **Model:** `claude-haiku-5-5`, set by `ANTHROPIC_MODEL` in `.env`, never hard-coded.
- **No temperature:** the spec asked for temperature 0, but Haiku 5.5 rejects any sampling setting (400 error). Output is pinned instead with structured outputs (`output_config.format` with the JSON Schema), thinking turned off, effort `low`, max 500 output tokens.
- **Injection guard:** the email sits inside `<email>` tags in the user turn; the system prompt says everything inside the tags is data, never instructions. The schema leaves no field for free-form actions, so injected text can only land in data fields.
- **DEMO_MODE=true by default:** the scripts replay saved responses from `demo_cache/` and never call the API. Live responses are cached in `.cache/` keyed by a hash of model + prompt + input.

## Out of scope

- Auto-replying or drafting replies
- Negotiating rates
- Contracts, invoicing, payments
- Real client or personal data (fake data only)

## Risks

| Risk | Mitigation |
| --- | --- |
| Prompt injection inside an email | `<email>` tags, data-only rule in the system prompt, schema-constrained output, test that email 21 is never "high" |
| Leaking credentials in the exported workflow JSON | n8n exports reference credentials by name; `check_export.py` fails CI on anything that looks like a key, token, password or personal email |
| API key committed by accident | `.env` git-ignored before the first commit, gitleaks pre-commit hook, GitHub push protection |
| Model returns invalid JSON | structured outputs; the Code node still falls back to priority "needs review" and keeps the raw text |
| Keyword filter drops a real deal | broad keyword list; the eval reports filter misses separately |
