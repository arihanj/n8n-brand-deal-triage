# n8n run report

21 sample emails sent through the workflow in local n8n on 22 Dec 2026. The rows and Slack texts went to a local file (kept as `first_run_deals.jsonl`), not to Google Sheets or Slack.

| Check | Result |
| --- | --- |
| Deal emails that reached the local file | 18/18 |
| Non-deal emails kept out of the local file | 3/3 |
| Brand and budget both right (emails 01-17) | 17/17 |
| Scam emails with a red flag | 3/3 |
| Average seconds from send to local file row | 1.7 |
| Rows marked needs review | 0 |
| Rows not matched to a sample | 0 |
| Rows whose Slack channel matches their priority | 18/18 |
| Seconds per email, sent to written: median / slowest | 1.8 / 2.1 |

## Per-field accuracy (18 deal emails)

| Field | Correct |
| --- | --- |
| brand | 18/18 |
| creator_requested | 18/18 |
| contact_name | 18/18 |
| contact_email | 18/18 |
| budget_usd | 18/18 |
| currency_original | 18/18 |
| deadline | 18/18 |
| platforms | 18/18 |
| red_flags | 17/18 |
| priority | 17/18 |

## Mistakes

- 06 red_flags: expected [], got ['excessive_usage_rights']
- 06 priority: expected 'high', got 'low'
