# Progress

New Claude Code session: read this first and resume from the first phase that is not "done".

| Phase | Status | Date |
| --- | --- | --- |
| 0. Machine setup | done: git, gh 2.108, Python 3.14, `.venv` with requirements + pre-commit/gitleaks. Docker and make not installed | 2026-12-21 |
| 1. Scope and plan | done: PLAN.md | 2026-12-21 |
| 2. GitHub repo setup | done: private repo arihanj/n8n-brand-deal-triage, topics, 10 issues, gitleaks hook. Secret scanning: see below | 2026-12-21 |
| 3. Local n8n with Docker | files done (docker-compose.yml, Makefile); `make up` untested: needs Docker | 2026-12-21 |
| 4. Fake emails and answer key | done: 21 emails, expected.json, send_samples.py (skips cleanly while the Gmail settings are empty) | 2026-12-21 |
| 5. Prompt, schema, offline eval | done: 21 live replies recorded in demo_cache/, all success criteria met (results/extraction_report.md) | 2026-12-21 |
| 6. n8n workflow | files done: importable workflow/brand_deal_triage.json, code_node.js (parity-tested vs validate.py under node), BUILD_GUIDE.md, header CSV. Needs you: build/import in n8n and the 3-email test | 2026-12-21 |
| 7. Sheet and Slack docs | done: docs/sheet_setup.md, docs/slack_messages.md. Needs you: screenshots | 2026-12-21 |
| 8. Export checker, CI | done: scripts/check_export.py, CI on GitHub (tests, export check, offline eval), README badge | 2026-12-21 |
| 9. End-to-end run and results | scorer done (scripts/score_live_run.py + tests). Needs the live run | 2026-12-21 |
| 10. README, demo, publishing | README has the offline results and badge. Left: live n8n results, screenshots, demo GIF, go-public check | 2026-12-21 |

## Decisions that differ from the spec

- No `temperature`: Haiku 5.5 rejects it. Structured outputs + thinking off + effort low instead.
- Keyword filter uses stems (`sponsor|collab|campaign|brand deal|partner|paid post|rates`); the exact spec words miss emails 02, 07, 10.
- Model gives `budget_original` + currency; code converts to `budget_usd` and computes priority (scripts/validate.py). Code also adds the `prompt_injection` flag when the email talks to an AI.
- Samples are sent as forwards (Gmail SMTP rewrites From); forwards are trusted only from the same domain as To.
- No API cost reporting (owner's request); reports show tokens only.
- Commits go straight to `main`.

## Open decisions for you (from the final review)

- Forward trust compares the From and To domains; on a gmail.com test inbox any gmail.com sender passes. Fix later with a configured agency domain.
- Pin the n8n image version in docker-compose.yml once the import works with it.
- `record_demo.py` never prunes old recordings: clear `demo_cache/` before re-recording.

## Waiting on you

- [x] GitHub login and commit name
- [x] API key in `.env`, 21 replies recorded, eval run
- [ ] Phase 3: install Docker Desktop and start n8n (`docker compose up -d`)
- [ ] Phase 6: import the workflow and connect Gmail, Sheets and Slack (workflow/BUILD_GUIDE.md), then the 3-email test. Needs the test Gmail settings in `.env`
- [ ] Phase 7: screenshots of the Sheet and #deals-urgent
- [ ] Phase 9: full live run, then `python scripts/score_live_run.py`
- [ ] Phase 10: demo GIF, then approve going public. Turn on Secret scanning and Push protection at that point if they are not available while the repo is private
