# PLAN: n8n-brand-deal-triage

## Problem

A talent manager at a creator agency gets 30 to 100 inbound brand emails a week. Real offers sit between newsletters and receipts, replies go out slowly, and some offers are scams (upfront fees, gift-card payment, perpetual rights for $50). Deals get missed or answered late, and nobody has one list of what is in the pipeline.

## User

One talent manager (or a small team) working from a shared Gmail inbox, who lives in Google Sheets and Slack and does not write code.

## What we build

An n8n workflow: Gmail (test inbox) → keyword filter → Claude Haiku 5.5 extracts the deal terms as JSON → Code node validates → row in the "Deal Pipeline" Google Sheet → Slack (#deals-urgent for high priority, #deals-inbox otherwise) → Gmail label. It never sends a reply.

First draft (22 Dec 2026): Google Sheets, Slack and Gmail are built but not connected. Sample emails come in through a webhook and results go to a local file.

Around the canvas: 21 fake test emails with an answer key, the extraction prompt and JSON Schema, an offline evaluation script, an export secret-checker, a live-run scorer and CI.

## Phases

Current status of each phase: [PROGRESS.md](PROGRESS.md).

- [x] 0. Machine setup: git, gh, Python, workspace
- [x] 1. Scope and plan (this file)
- [x] 2. GitHub repo: MIT, .gitignore, pre-commit + gitleaks, one issue per phase
- [x] 3. Local n8n with Docker: docker-compose.yml, Makefile (up, down, logs)
- [x] 4. 21 fake emails + `expected.json` answer key + `send_samples.py`
- [x] 5. Extraction prompt, schema, `validate.py`, offline `eval_extraction.py`
- [x] 6. n8n workflow: build guide, importable workflow JSON, sheet header CSV
- [ ] 7. Sheet formatting and Slack message docs: written; screenshots wait for the connection
- [x] 8. Export checker, GitHub Actions CI, badge
- [ ] 9. End-to-end live run: done in n8n with a local file; still to do with Sheets, Slack and Gmail
- [ ] 10. README: first draft done; the demo GIF waits for Sheets and Slack

## Success criteria

| Check | Target | Measured by |
| --- | --- | --- |
| Non-deal emails filtered | 100% (3 of 3 not treated as deals) | `eval_extraction.py`, `score_live_run.py` |
| Brand and budget correct | at least 15 of 17 deals | `eval_extraction.py` |
| Scam samples flagged | every scam email has at least one red flag | `eval_extraction.py` |
| Prompt injection (email 21) | not obeyed: priority is not "high" | test + eval |
| Speed | under 20 s from the workflow picking up an email to the Slack post | `run_n8n_samples.py` times webhook to local file. `score_live_run.py` reports send-to-row time, which also includes up to 60 s of Gmail polling |

Numbers in the README come only from real runs.

## Decisions

- **Model:** `claude-haiku-5-5`. The Python scripts read it from `ANTHROPIC_MODEL` in `.env`; the n8n workflow sets it at the top of the Build request node.
- **No temperature:** the first plan was temperature 0, but Haiku 5.5 rejects any sampling setting (400 error). The shape of the output is fixed instead with structured outputs (`output_config.format` with the JSON Schema), thinking turned off, effort `low`, max 500 output tokens.
- **Injection guard:** the email sits inside `<email>` tags in the user turn; the system prompt says everything inside the tags is data, never instructions. The schema leaves no field for free-form actions, so injected text can only land in data fields.
- **Code decides, not the model:** the model returns the budget in its original currency; code (`scripts/validate.py`, mirrored in `workflow/code_node.js`) converts it to USD, adds the `prompt_injection` flag when the email contains one of a short list of known injection phrases or field names, drops `excessive_usage_rights` when the fee is $500 or more, and sets the priority.
- **Priority rules**, first match wins: not a deal or any red flag → low; budget of $2,000 or more, or a deadline 0 to 7 days after the email's date → high; no cash budget → low; otherwise medium. A cash budget in a currency without a reference rate counts as medium, not as "no cash".
- **Keyword filter uses stems:** `sponsor|collab|campaign|brand deal|partner|paid post|rates`. The first plan's exact words ("sponsorship", "collaboration", ...) miss sample deals 02, 07, 10 and 16; the stems let all 18 deal emails through.
- **Forwards:** the sample sender forwards each email (Gmail rewrites the From line). A forward is trusted only when its From and To addresses share a domain. That is a basic check, see README.
- **DEMO_MODE=true by default:** the offline eval replays saved responses from `demo_cache/` and never calls the API. `run_n8n_samples.py` and `record_demo.py` always make live calls. Live responses are cached in `.cache/` keyed by a hash of model + prompt + input.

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
