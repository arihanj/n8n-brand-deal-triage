# Build and connection guide

**Where things stand.** The workflow runs end to end in a local n8n, with sample emails coming in through a webhook and results going to a local file. The Google Sheets, Slack and Gmail nodes are in the workflow with their settings, but they are switched off and unwired.

- **[Part A](#part-a-run-it-locally):** run it locally. No Google or Slack account needed.
- **[Part B](#part-b-connect-google-sheets-and-slack):** connect Google Sheets and Slack.
- **[Part C](#part-c-connect-gmail):** connect Gmail, so real emails start the workflow.
- **[Node reference](#node-reference):** every node's settings, if you want to build or check it by hand.

The workflow never replies to or sends any email.

## Part A. Run it locally

You need Docker Desktop running, the Python packages from the [README](../README.md#run-the-tests-no-api-key-no-docker), and your Anthropic API key in `.env` (copy `.env.example` first). From the repo's top folder:

```text
.venv/bin/python scripts/setup_n8n.py          (Windows: .venv\Scripts\python scripts/setup_n8n.py)
.venv/bin/python scripts/run_n8n_samples.py    (Windows: .venv\Scripts\python scripts/run_n8n_samples.py)
```

`setup_n8n.py` starts n8n, stores your key as the credential `Anthropic API key`, then imports and publishes the workflow. If the workflow is already in n8n, the script changes nothing, so your edits are safe. To go back to the repo's version, delete the workflow in n8n and run the script again.

`run_n8n_samples.py` sends the 21 sample emails one at a time, scores what the workflow wrote to `n8n_output/deals.jsonl`, and saves the report and a copy of that file in `results/n8n_run/`.

To see the workflow, open http://localhost:5678. The first time, n8n asks you to create an owner login. It exists only in your local n8n, and the imported workflow and credential are already in that account.

`docker compose down` stops n8n and keeps your data. Adding `-v` deletes the workflow, the credentials and the login.

## Part B. Connect Google Sheets and Slack

Do Part A first. Set aside about 30 minutes, most of it for the Google and Slack settings pages.

### B1. Create the sheet

Follow [docs/sheet_setup.md](../docs/sheet_setup.md), steps 1 to 5. Use a **test** Google account, not a personal or work one.

### B2. Google login client

A self-hosted n8n needs its own Google OAuth client. Do this once, signed in to [Google Cloud Console](https://console.cloud.google.com) **with the test Google account**.

1. Create a project (for example `deal-triage-test`) and make sure it is selected in the top bar.
2. Go to **APIs & Services > Library** and enable the **Google Sheets API** and the **Google Drive API** (n8n needs Drive to list your sheets). Enable the **Gmail API** too if you plan to do Part C.
3. Go to **APIs & Services > OAuth consent screen** > **Get started**.
   - App name: `Deal Triage (test)`. Support email: the test address.
   - Audience: **External**.
   - Contact email: the test address. Agree and **Create**.
   - Leave **Authorized domains** empty. A local n8n does not need one.
4. Open **Audience** > **Test users** > **Add users**, and add the test account's address.
5. Go to **Credentials** > **+ Create credentials** > **OAuth client ID**.
   - Application type: **Web application**.
   - Under **Authorized redirect URIs**, add the **OAuth Redirect URL** that n8n shows in its Google credential window (step B3). For a local n8n it is `http://localhost:5678/rest/oauth2-credential/callback`.
   - Click **Create**. Copy the **Client ID** and **Client secret** into n8n, and save the secret in a password manager if you plan to do Part C later: Google shows it only once.

The app stays in **Testing** mode. Google ends test-mode sign-ins after 7 days. When a Google node then fails with an auth error, open the credential in n8n and click **Sign in with Google** again.

### B3. Google Sheets credential

1. In n8n, open the workflow and double-click **Add to Deal Pipeline**.
2. Under **Credential to connect with**, choose **Create new credential**. Paste the **Client ID** and **Client Secret** from B2.
3. Click **Sign in with Google** and pick the **test** account. On "Google hasn't verified this app", click **Continue**, tick every permission in the list, then continue.
4. Name the credential `Google Sheets (test)` (click its name at the top left of the window) and save.
5. Back in the node, set **Document** to From list > `Deal Pipeline`. Leave **Sheet** as **By Name** `Deals`. Then check that the 18 fields under **Values to Send** are still filled: changing the Document or the Sheet later can clear them.

### B4. Slack app and credential

Create two **public** channels, `#deals-urgent` and `#deals-inbox`, in a Slack workspace where you can install apps. Then:

1. Go to https://api.slack.com/apps > **Create New App** > **From scratch**. Name it `Deal Triage`, pick your workspace, and click **Create App**.
2. Open **OAuth & Permissions** > **Scopes** > **Bot Token Scopes** and add:
   - `chat:write` to post messages
   - `channels:read` so n8n can list channels
3. At the top of the same page, click **Install to Workspace** > **Allow**. Copy the **Bot User OAuth Token** (it starts with `xoxb-`).
4. Open **Basic Information** > **App Credentials** > **Signing Secret** > **Show**, and copy it. n8n 3.x requires it on Slack credentials.
5. In n8n, open **Post to #deals-urgent** > **Create new credential**. Paste the token into **Access Token** and the signing secret into **Signature Secret**. Name it `Slack (deal triage bot)` and save.
6. Open **Post to #deals-inbox** and choose the same credential.
7. In Slack, the bot can only post in channels it belongs to. In both channels, send the message `/invite @Deal Triage`.

Keep tokens and secrets in n8n only. Never put them in the workflow file, a screenshot or a chat message.

### B5. Switch on and wire

1. Select **Add to Deal Pipeline**, **Post to #deals-urgent** and **Post to #deals-inbox**, and press **D** to enable each one.
2. Draw three wires by dragging from the output dot of the first node to the input dot of the second:

   | From | To |
   | --- | --- |
   | Validate | Add to Deal Pipeline |
   | High priority? (**true**) | Post to #deals-urgent |
   | High priority? (**false**) | Post to #deals-inbox |

   Keep **Add to Deal Pipeline** above the main row. n8n runs the upper branch first, so the deal is in the sheet even if Slack then fails.

3. Leave the existing wires in place. The local file then keeps a copy of every deal, which helps while testing. You can delete the four local nodes later (`Local: urgent`, `Local: inbox`, `Line to file data`, `Append to local file`).
4. Click **Publish** at the top right, or press **Shift+P**. Edits go live only after you publish, so do this again after every later change. If n8n refuses, the message names the node that still misses a setting.

### B6. Test

```text
.venv/bin/python scripts/run_n8n_samples.py --only 01,13,18    (Windows: .venv\Scripts\python scripts/run_n8n_samples.py --only 01,13,18)
```

| Sample | What it is | Sheet | Slack |
| --- | --- | --- | --- |
| 01 | Lumora Skincare offers $3,500 for a Reel and 3 Stories | new row, Priority `high` | card in `#deals-urgent` |
| 13 | Dewdrop Labs offers only free product | new row, Priority `low`, Red flags `product_only_payment` | two lines in `#deals-inbox` |
| 18 | Creator Economy Weekly newsletter | **no row** | nothing |

Sample 18 passes the keyword filter (its subject says "brand deal rates"). Claude then marks it as not a deal, and Validate drops it. "Open the email" links lead nowhere for these samples, because they never went through Gmail.

In n8n, **Executions** shows each run and the data at every node.

## Part C. Connect Gmail

Use a **fresh test Gmail account**. Never connect a personal inbox: the workflow reads every new unread email in it.

### C1. Labels

n8n can only choose labels that already exist. In the test Gmail account:

1. Click the gear > **See all settings** > **Labels** > **Create new label**. Name it `Deals` and click Create.
2. Click **Create new label** again. Name it `High`, tick **Nest label under**, choose `Deals`, and click Create.
3. Repeat step 2 for `Medium`, `Low` and `Needs review`.

### C2. Credential and nodes

1. Open **Gmail Trigger** > **Create new credential**. Reuse the Client ID and Client Secret from B2 (secret lost? Open the client in Google Cloud and click **Add Secret**), sign in with the test account, name it `Gmail (test inbox)` and save.
2. Open each of the four label nodes, choose that credential, and pick the matching label under **Label Names or IDs**.
3. Enable the Gmail Trigger and the four label nodes (select, press **D**).
4. Draw three wires: Gmail Trigger → Deal keywords, Post to #deals-urgent → Label by priority, Post to #deals-inbox → Label by priority.
5. Delete **Sample webhook** and **Unwrap sample**. The webhook has no login, so it should not stay in a workflow that is in real use. Delete the four local nodes too, or every real deal is also written to a file on this computer. `run_n8n_samples.py` stops working after this; use C3 instead.
6. **Publish**.

### C3. Test through Gmail

`scripts/send_samples.py` sends the sample emails to the test inbox as forwards, 10 seconds apart. In `.env`, set `TEST_GMAIL_ADDRESS` and `TEST_GMAIL_APP_PASSWORD` (a Gmail [app password](https://support.google.com/accounts/answer/185833) for the test account, which needs 2-Step Verification turned on first). While they are empty, the script sends nothing.

```text
.venv/bin/python scripts/send_samples.py --only 01,13,18    (Windows: .venv\Scripts\python scripts/send_samples.py --only 01,13,18)
```

Wait up to 2 minutes, because Gmail is checked once a minute. You should see the same rows and messages as in B6, plus the labels `Deals/High` and `Deals/Low`.

**Unread caveat.** By default the script sends from the test account to itself. Gmail can mark such mail as read, and the trigger only picks up **unread** mail. If nothing happens, either set `SENDER_GMAIL_ADDRESS` and `SENDER_GMAIL_APP_PASSWORD` in `.env` to a second test account, or, for the test only, set the Gmail Trigger's **Read Status** to **Unread and read emails** and publish again.

To score a full run, delete the earlier test rows from the sheet, send all 21, export the sheet to `results/live_sheet.csv`, and run `scripts/score_live_run.py`.

## Node reference

```text
Sample webhook -> Unwrap sample -> Deal keywords -> Build request -> Call Claude -> Validate -> High priority?
  -> Local: urgent / Local: inbox -> Line to file data -> Append to local file

Off and unwired: Gmail Trigger, Add to Deal Pipeline, Post to #deals-urgent, Post to #deals-inbox,
                 Label by priority -> Label Deals/High | Medium | Low | Needs review
```

Later nodes refer to `Build request` and `Validate` by name, so keep those names. To type an expression (anything with `{{ }}`), switch the field from **Fixed** to **Expression**.

### Sample webhook and Unwrap sample (Webhook, Edit Fields)

The webhook takes a **POST** at path `brand-deal-samples` and responds **When Last Node Finishes** with no data, so the sample script can time the whole run. `Unwrap sample` is in **JSON** mode with `{{ $json.body }}`: it passes on the email itself, with the same fields the Gmail Trigger gives (`id`, `subject`, `text`, `from.text`, `to.text`, `date`, `headers.date`).

### Deal keywords (Filter)

Keeps only emails that mention a deal keyword in the subject or body. Add two conditions and switch the word between them from **AND** to **OR**:

| Value 1 | Operator | Value 2 |
| --- | --- | --- |
| `{{ $json.subject ?? '' }}` | String > **matches regex** | the pattern below |
| `{{ $json.text ?? '' }}` | String > **matches regex** | the pattern below |

```text
sponsor|collab|campaign|brand deal|partner|paid post|rates
```

The pattern uses word stems, so "sponsored", "collaboration" and "partnering" also match. Leave **Options > Ignore Case** on (the default). `?? ''` keeps an email without a plain-text body from causing a type error.

### Build request (Code)

Language JavaScript, mode **Run Once for All Items**. It puts From, To, Subject, Date and the plain-text body into one `email_text`, wraps it in `<email>` tags the same way `scripts/extract.py` does, and builds the Claude request: model `claude-haiku-5-5`, 500 max tokens, thinking off, effort low, the prompt from `prompts/extract.md` and the schema from `prompts/schema.json`. Its outputs are `email_text`, `message_id`, `subject`, `received` and `body` (the request).

The prompt and schema are copied into this node. If you change `prompts/extract.md` or `prompts/schema.json`, update this node too; a test fails until you do. To change the model, edit the name at the top of the code: the `ANTHROPIC_MODEL` line in `.env` only affects the Python scripts.

### Call Claude (HTTP Request)

| Setting | Value |
| --- | --- |
| Method | **POST** |
| URL | `https://api.anthropic.com/v1/messages` |
| Authentication | **Generic Credential Type** |
| Generic Auth Type | **Header Auth** |
| Header Auth | `Anthropic API key` |
| Send Headers | On, **Using Fields Below**. Add `anthropic-version` = `2026-10-21` and `content-type` = `application/json` |
| Send Body | On |
| Body Content Type | **JSON** |
| Specify Body | **Using JSON** |
| JSON | Expression: `{{ JSON.stringify($json.body) }}` |

Then open the node's **Settings** tab and set **On Error** to **Continue**. A failed call (wrong key, rate limit, outage) then reaches the Validate node, which turns it into a `needs review` row instead of stopping the whole run.

### Validate (Code)

Language JavaScript, mode **Run Once for All Items**, code: the whole of `workflow/code_node.js`. It checks Claude's answer, converts the budget to USD and sets the priority itself, so the text of an email cannot talk its way to "high". It outputs the 18 sheet columns (named exactly like the headers), `priority`, `message_id` and `slack_text`. Emails that Claude says are not deals produce no output.

### High priority? (IF)

`{{ $('Validate').item.json.priority }}` **is equal to** `high`.

### Local file nodes (Edit Fields, Convert to File, Read/Write Files from Disk)

`Local: urgent` and `Local: inbox` each build one JSON line holding the channel, the sheet row and the Slack text. `Line to file data` turns it into a file, and `Append to local file` adds it to `/home/node/.n8n-files/deals.jsonl`, which `docker-compose.yml` maps to `n8n_output/deals.jsonl`. That folder is git-ignored.

### Gmail Trigger (off)

Poll Times **Every Minute**, Event **Message Received**, Simplify **Off** (the full message is needed for the body), Read Status **Unread emails only**.

### Add to Deal Pipeline (Google Sheets, off)

| Setting | Value |
| --- | --- |
| Resource | **Sheet Within Document** |
| Operation | **Append Row** |
| Document | From list > `Deal Pipeline` |
| Sheet | By Name > `Deals` |
| Mapping Column Mode | **Map Each Column Manually** |
| Options > Cell Format | **Let n8n format**. Values are written as they are, so text such as `=HYPERLINK(...)` from an email never becomes a formula. |

The imported node has all 18 columns filled in, each with the field of the same name:

| Column | Expression |
| --- | --- |
| Received | `{{ $json['Received'] }}` |
| Processed | `{{ $json['Processed'] }}` |
| Subject | `{{ $json['Subject'] }}` |
| Brand | `{{ $json['Brand'] }}` |
| Creator | `{{ $json['Creator'] }}` |
| Contact name | `{{ $json['Contact name'] }}` |
| Contact email | `{{ $json['Contact email'] }}` |
| Budget (USD) | `{{ $json['Budget (USD)'] }}` |
| Budget (original) | `{{ $json['Budget (original)'] }}` |
| Currency | `{{ $json['Currency'] }}` |
| Deadline | `{{ $json['Deadline'] }}` |
| Deliverables | `{{ $json['Deliverables'] }}` |
| Platforms | `{{ $json['Platforms'] }}` |
| Usage rights | `{{ $json['Usage rights'] }}` |
| Priority | `{{ $json['Priority'] }}` |
| Red flags | `{{ $json['Red flags'] }}` |
| Summary | `{{ $json['Summary'] }}` |
| Gmail link | `{{ $json['Gmail link'] }}` |

Shortcut with the same result: set Mapping Column Mode to **Map Automatically**, then under Options set **Handling extra fields in input** to **Ignore Them**, so `slack_text` and the other helper fields are not added as columns.

### Post to #deals-urgent and Post to #deals-inbox (Slack, off)

Resource **Message**, Operation **Send**, Send Message To **Channel**, Channel **By Name**, Message Type **Simple Text Message**, Message Text `{{ $('Validate').item.json.slack_text }}`, and **Include Link to Workflow** off. Both message templates are in [docs/slack_messages.md](../docs/slack_messages.md).

### Label by priority and the four label nodes (Switch, Gmail, off)

The Switch has four rules on `{{ $('Validate').item.json.priority }}`: `high`, `medium`, `low`, `needs review`. Each output goes to a Gmail node with Resource **Message**, Operation **Add Label** and Message ID `{{ $('Validate').item.json.message_id }}`.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| `cannot reach n8n`, or 404 "webhook is not registered" | Is Docker running? Is the workflow published? Wait a few seconds after publishing. |
| `n8n answered 500 for email 01` | A node failed. In n8n, open **Executions**, click the failed run and read the error on the red node. |
| "Open the email" opens the wrong mailbox | The link uses the first Google account signed in to your browser. Sign in with the inbox's account first. |
| n8n will not publish | The message names the node. Every enabled node needs its credential and required fields; press **D** to switch off a node you are not using. |
| Row with Priority `needs review` and "API request failed" | The `Anthropic API key` credential: the Name must be `x-api-key` and the Value your key. Open the Call Claude node's output for the error message. |
| Slack error `not_in_channel` | Invite the bot to the channel: `/invite @Deal Triage`. |
| Slack error `channel_not_found` | The channel name in the Slack node must match exactly, including `#`. |
| Columns empty or in the wrong place in the sheet | Row 1 must match `templates/deal_pipeline_header.csv` exactly. If the node's column fields are empty (changing the Document or the Sheet can clear them), fill them in again from the table above. |
| Google "Access blocked" or `access_denied` | Add the test account under **Audience > Test users** (B2). |
| A Google node fails after a week | Test-mode sign-ins expire after 7 days. Open the credential and **Sign in with Google** again. |
| Label list is empty in a Gmail node | Create the labels first (C1), then reopen the node. |

## Version notes

Part A was run on n8n 3.6.8, the version set in `docker-compose.yml`. Parts B and C were written from n8n's documentation and source code and have not been tested with live accounts yet, so go by what n8n shows if a screen differs.

- n8n 2.0 replaced the **Active** toggle with **Publish**.
- n8n 3.x runs only in Docker and requires a **Signature Secret** on Slack credentials.
- n8n 3.0's Gmail Trigger skips drafts, scheduled mail, and sent mail that is not in the inbox.
