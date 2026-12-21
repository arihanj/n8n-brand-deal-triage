# Progress

New Claude Code session: read this first and resume from the first phase that is not "done".

| Phase | Status | Date |
| --- | --- | --- |
| 0. Machine setup | done: git, gh 2.108, Python 3.14, `.venv` with requirements + pre-commit/gitleaks. Docker and make not installed | 2026-12-21 |
| 1. Scope and plan | done: PLAN.md | 2026-12-21 |
| 2. GitHub repo setup | local repo done (LICENSE, .gitignore, gitleaks hook verified on a fake key). Waiting: gh login, then create private repo, 10 issues, push | 2026-12-21 |
| 3. Local n8n with Docker | files done (docker-compose.yml, Makefile); `make up` untested: needs Docker | 2026-12-21 |
| 4. Fake emails and answer key | done: 21 emails, expected.json, send_samples.py (dry-run tested) | 2026-12-21 |
| 5. Prompt, schema, offline eval | code + tests done (prompt v2 after an independent review). Live eval and demo_cache need ANTHROPIC_API_KEY | 2026-12-21 |
| 6. n8n workflow | files done: importable workflow/brand_deal_triage.json, code_node.js (parity-tested vs validate.py under node), BUILD_GUIDE.md, header CSV. Needs you: build/import in n8n and the 3-email test | 2026-12-21 |
| 7. Sheet and Slack docs | done: docs/sheet_setup.md, docs/slack_messages.md. Needs you: screenshots | 2026-12-21 |
| 8. Export checker, CI | done locally: scripts/check_export.py (passes), .github/workflows/ci.yml. Badge + green CI after first push | 2026-12-21 |
| 9. End-to-end run and results | scorer done (scripts/score_live_run.py + tests). Needs the live run | 2026-12-21 |
| 10. README, demo, publishing | final review done 21 Dec 07:05-07:20 (code + docs reviewers; fixes committed). Left: badge after push, results after live run, demo GIF | 2026-12-21 |

## Decisions that differ from the spec

- No `temperature`: Haiku 5.5 rejects it. Structured outputs + thinking off + effort low instead.
- Keyword filter uses stems (`sponsor|collab|campaign|brand deal|partner|paid post|rates`); the exact spec words miss emails 02, 07, 10.
- Model gives `budget_original` + currency; code converts to `budget_usd` and computes priority (scripts/validate.py). Code also adds the `prompt_injection` flag when the email talks to an AI.
- Samples are sent as forwards (Gmail SMTP rewrites From); forwards are trusted only from the same domain as To.
- No API cost reporting (owner's request); reports show tokens only.
- Commits go straight to `main` locally until GitHub is connected.

## Open decisions for you (from the final review)

- Forward trust compares the From and To domains; on a gmail.com test inbox any gmail.com sender passes. Fix later with a configured agency domain.
- Pin the n8n image version in docker-compose.yml once the import works with it.
- `record_demo.py` never prunes old recordings: clear `demo_cache/` before re-recording.

## Waiting on you

- [ ] Approve the GitHub login in the "gh install and login" terminal tab (press Enter, then paste the code in the browser)
- [ ] Confirm the commit name "Arihan Jain" / arihan.v.jain@gmail.com (set for this repo only)
- [ ] Put ANTHROPIC_API_KEY in `.env`, then: `DEMO_MODE=false python scripts/record_demo.py` and `python scripts/eval_extraction.py`
- [ ] Install Docker Desktop to run n8n (`docker compose up -d`)
