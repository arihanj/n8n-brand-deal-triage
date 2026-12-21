# Progress

Status: **first draft published.** The pipeline runs end to end in local n8n. Google Sheets, Slack and Gmail are built but not connected.

| Phase | Status |
| --- | --- |
| 0. Machine setup | done |
| 1. Scope and plan | done: PLAN.md |
| 2. GitHub repo setup | done: MIT license, gitleaks pre-commit hook, one issue per phase |
| 3. Local n8n with Docker | done: docker-compose.yml (n8n 3.6.8), `scripts/setup_n8n.py` |
| 4. Fake emails and answer key | done: 21 emails, `expected.json`, `send_samples.py` |
| 5. Prompt, schema, offline eval | done: `results/extraction_report.md` |
| 6. n8n workflow | runs in n8n with a webhook in and a local file out. Sheets, Slack and Gmail nodes not connected |
| 7. Sheet and Slack look | setup guides written; screenshots wait for the connection |
| 8. Export checker, CI | done |
| 9. End-to-end run and results | done in n8n with the local file: `results/n8n_run/report.md`. Not yet with Sheets, Slack or Gmail |
| 10. README and publishing | first draft done; demo GIF waits for the connection |

## Decisions that differ from the first plan

- No `temperature`: Haiku 5.5 rejects it. Structured outputs, thinking off and effort low instead.
- The keyword filter uses stems (`sponsor|collab|campaign|brand deal|partner|paid post|rates`); exact words miss emails 02, 07, 10 and 16.
- The model gives `budget_original` and the currency; code converts to `budget_usd` and computes the priority.
- `excessive_usage_rights` only stands below $500, checked in code. Added after the first n8n run, where the model flagged a fair $2,700 offer.
- Nodes without a login are switched off in the workflow file: n8n 3.6 will not publish a workflow with an enabled node that has no credential, even an unwired one.
- Samples sent through Gmail go as forwards, because Gmail rewrites the From line.

## Next

- [ ] Connect Google Sheets and Slack: Part B of [workflow/BUILD_GUIDE.md](workflow/BUILD_GUIDE.md), then the 3-email test
- [ ] Screenshots of the sheet and #deals-urgent, then a demo GIF for the README
- [ ] Connect Gmail (Part C), delete the sample webhook, and score a full run with `scripts/score_live_run.py`

## Known limits

- Forward trust compares the From and To domains, which means nothing on gmail.com, where every account shares the domain. A real setup should compare against a configured agency domain.
- The injection check in code is a short list of phrases. Other wording depends on the model flagging it.
- `record_demo.py` never removes old recordings: clear `demo_cache/` before re-recording.
