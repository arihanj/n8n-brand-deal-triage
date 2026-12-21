# Build guide: brand-deal triage in n8n

This workflow reads new emails in a **test** Gmail inbox, asks Claude to pull out the deal terms, and then:

- adds a row to the **Deal Pipeline** Google Sheet
- posts to Slack: `#deals-urgent` for high priority, `#deals-inbox` for everything else
- labels the email in Gmail: `Deals/High`, `Deals/Medium`, `Deals/Low` or `Deals/Needs review`

It never replies to or sends any email.

```text
Gmail Trigger -> Deal keywords (Filter) -> Build request (Code) -> Call Claude (HTTP Request)
  -> Validate (Code) -> Add to Deal Pipeline (Google Sheets) -> High priority? (IF)
  -> Post to #deals-urgent / Post to #deals-inbox (Slack)
  -> Label by priority (Switch) -> Label Deals/High | Medium | Low | Needs review (Gmail)
```

There are two ways to build it:

- **Fast path:** import `workflow/brand_deal_triage.json`, then connect your accounts. About 10 minutes once the credentials exist.
- **Manual path:** build the 14 nodes yourself from the settings below.

Both paths need Steps 1 and 2 first.

## Before you start

- **n8n running locally.** n8n 3.x only runs in Docker. With Docker Desktop installed and running, run `docker compose up -d` in the repo's top folder (where `docker-compose.yml` is), then open http://localhost:5678 and set up the local owner login n8n asks for.
- **A fresh test Gmail account** used only for this project. Never connect a personal inbox: the workflow reads every new unread email in it.
- **The Deal Pipeline sheet** in that test account's Google Drive. Follow [docs/sheet_setup.md](../docs/sheet_setup.md).
- **A Slack workspace where you can install apps**, with two channels: `#deals-urgent` and `#deals-inbox`.
- **Your Anthropic API key.** You paste it into n8n yourself in Step 2E. It never goes into a file in this repo.

## Step 1. Create the Gmail labels

The Gmail nodes can only choose labels that already exist. In the test Gmail account:

1. Click the gear > **See all settings** > **Labels** > **Create new label**. Name it `Deals` and click Create.
2. Click **Create new label** again. Name it `High`, tick **Nest label under**, choose `Deals`, and click Create.
3. Repeat step 2 for `Medium`, `Low` and `Needs review`.

Gmail now shows `Deals/High`, `Deals/Medium`, `Deals/Low` and `Deals/Needs review`.

## Step 2. Create the credentials

n8n keeps credentials encrypted in its own database. The workflow file refers to them only by name, so no secret is ever in the repo.

You need four credentials. Name them exactly as shown so the imported workflow finds them:

| Credential name | n8n credential type | Used by |
| --- | --- | --- |
| `Gmail (test inbox)` | Gmail OAuth2 API | Gmail Trigger and the 4 label nodes |
| `Google Sheets (test)` | Google Sheets OAuth2 API | Add to Deal Pipeline |
| `Slack (deal triage bot)` | Slack API | Both Slack nodes |
| `Anthropic API key` | Header Auth | Call Claude |

The easiest way to create a credential is from inside the node that uses it: open the node, click **Credential to connect with** > **Create new credential**. To rename a credential, click its name at the top left of the credential window.

### 2A. Google OAuth client (shared by Gmail and Google Sheets)

A self-hosted n8n needs its own Google OAuth client. Do this once, signed in to [Google Cloud Console](https://console.cloud.google.com) **with the test Google account**.

1. Create a project (for example `deal-triage-test`) and make sure it is selected in the top bar.
2. Go to **APIs & Services > Library** and enable these three APIs: **Gmail API**, **Google Sheets API** and **Google Drive API**. Google Sheets needs Drive too.
3. Go to **APIs & Services > OAuth consent screen** > **Get started**.
   - App name: `Deal Triage (test)`. Support email: the test address.
   - Audience: **External**.
   - Contact email: the test address. Agree and **Create**.
   - Leave **Authorized domains** empty. A local n8n does not need one.
4. Open **Audience** > **Test users** > **Add users**, and add the test Gmail address.
5. Go to **Credentials** > **+ Create credentials** > **OAuth client ID**.
   - Application type: **Web application**.
   - Under **Authorized redirect URIs**, add the **OAuth Redirect URL** that n8n shows in its Gmail credential window (Step 2B). For a local n8n it is `http://localhost:5678/rest/oauth2-credential/callback`.
   - Click **Create**. Keep the window with the **Client ID** and **Client secret** open, and copy them only into n8n.

The app stays in **Testing** mode. Google ends test-mode sign-ins after 7 days. When a Google node then fails with an auth error, open the credential in n8n and click **Sign in with Google** again.

### 2B. Gmail credential

1. In n8n, open the Gmail Trigger node (or any Gmail node) > **Create new credential** > **Gmail OAuth2 API**.
2. Paste the **Client ID** and **Client Secret** from Step 2A.
3. Click **Sign in with Google** and pick the **test** account. On "Google hasn't verified this app", click **Continue**, then allow access.
4. Name the credential `Gmail (test inbox)` and save.

### 2C. Google Sheets credential

Same as 2B, but choose **Google Sheets OAuth2 API**, reuse the same Client ID and Client Secret, sign in with the same test account, and name it `Google Sheets (test)`.

### 2D. Slack app and credential

1. Go to https://api.slack.com/apps > **Create New App** > **From scratch**. Name it `Deal Triage`, pick your workspace, and click **Create App**.
2. Open **OAuth & Permissions** > **Scopes** > **Bot Token Scopes** and add:
   - `chat:write` to post messages
   - `channels:read` so n8n can list channels
   - `groups:read` as well, only if your two channels are private
3. At the top of the same page, click **Install to Workspace** > **Allow**. Copy the **Bot User OAuth Token** (it starts with `xoxb-`).
4. Open **Basic Information** > **App Credentials** > **Signing Secret** > **Show**, and copy it. n8n 3.x requires it on Slack credentials.
5. In n8n, open a Slack node > **Create new credential** > **Slack API**. Paste the token into **Access Token** and the signing secret into **Signature Secret**. Name it `Slack (deal triage bot)` and save.
6. In Slack, the bot can only post in channels it belongs to. In both `#deals-urgent` and `#deals-inbox`, send the message `/invite @Deal Triage`.

### 2E. Anthropic API key (Header Auth)

1. In n8n, open the **Call Claude** node. Set Authentication to **Generic Credential Type** and Generic Auth Type to **Header Auth**. Then **Header Auth** > **Create new credential**.
2. **Name:** `x-api-key`
3. **Value:** paste your Anthropic API key.
4. Name the credential `Anthropic API key` and save.

Paste the key only into this n8n field. Never put it in the workflow, a file, a screenshot or a chat message. The `ANTHROPIC_API_KEY` line in `.env` is used only by the Python scripts, not by n8n.

## Fast path: import the workflow

1. In n8n, click **Create Workflow**. In the editor, open the three-dots menu at the top right and choose **Import JSON** (called **Import from File...** in older n8n versions). Pick `workflow/brand_deal_triage.json`.
2. Open each node below and set what it needs. A node with a red warning triangle still needs a credential.

   | Node | Set this |
   | --- | --- |
   | Gmail Trigger | Credential: `Gmail (test inbox)` |
   | Call Claude | Credential (Header Auth): `Anthropic API key` |
   | Add to Deal Pipeline | Credential: `Google Sheets (test)`. Document: From list > `Deal Pipeline`. Sheet: leave it as **By Name** `Deals`. Picking the sheet again from the list clears all 18 column mappings. Check that the 18 columns still show their `{{ $json[...] }}` values (see the manual path, node 6). |
   | Post to #deals-urgent | Credential: `Slack (deal triage bot)`. Check the channel is `#deals-urgent`. |
   | Post to #deals-inbox | Credential: `Slack (deal triage bot)`. Check the channel is `#deals-inbox`. |
   | Label Deals/High | Credential: `Gmail (test inbox)`. Label Names or IDs: `Deals/High` |
   | Label Deals/Medium | Same, with `Deals/Medium` |
   | Label Deals/Low | Same, with `Deals/Low` |
   | Label Deals/Needs review | Same, with `Deals/Needs review` |

3. n8n saves as you edit. Click **Publish** at the top right (or press **Shift+P**), then **Publish** in the window that opens. A workflow only runs on its own once it is published. If Publish shows an error, a node still has a red warning triangle.
4. Run the test at the end of this guide.

## Manual path: build node by node

Create a new workflow and add the nodes in this order. To add a node, click **+** on the previous node's right edge and search for the node type. Rename each node exactly as shown (double-click its title), because later nodes refer to earlier ones by name.

To type an expression (anything with `{{ }}`), hover over the field and switch it from **Fixed** to **Expression**, or start typing `{{`.

### 1. Gmail Trigger (`Gmail Trigger`)

| Setting | Value |
| --- | --- |
| Credential | `Gmail (test inbox)` |
| Poll Times | Mode: **Every Minute** |
| Event | **Message Received** |
| Simplify | **Off**. The full message is needed for the email body. |
| Filters > Read Status | **Unread emails only** |

With Simplify off, each email comes out with `subject`, `text` (plain-text body), `from.text`, `to.text`, `date`, `headers` and `id`. Click **Fetch Test Event** to see one.

### 2. Filter (`Deal keywords`)

Keeps only emails that mention a deal keyword in the subject or body. Add two conditions and switch the word between them from **AND** to **OR**:

| Value 1 | Operator | Value 2 |
| --- | --- | --- |
| `{{ $json.subject ?? '' }}` | String > **matches regex** | the pattern below |
| `{{ $json.text ?? '' }}` | String > **matches regex** | the pattern below |

```text
sponsor|collab|campaign|brand deal|partner|paid post|rates
```

The pattern uses word stems, so "sponsored", "collaboration" and "partnering" also match. Leave **Options > Ignore Case** on (the default). `?? ''` keeps an email without a plain-text body from causing a type error.

### 3. Code (`Build request`)

| Setting | Value |
| --- | --- |
| Language | JavaScript |
| Mode | **Run Once for All Items** |
| Code | Copy it from the `Build request` node of `workflow/brand_deal_triage.json` |

To copy the code, import the JSON once into a scratch workflow, open its Build request node, then select all the code and copy it. Alternatively, select the node itself, press Ctrl+C, and paste it into your canvas with Ctrl+V.

This node puts From, To, Subject, Date and the plain-text body into one `email_text`, wraps it in `<email>` tags the same way `scripts/extract.py` does, and builds the Claude request. The request uses model `claude-haiku-5-5`, 500 max tokens, thinking off, effort low, the prompt from `prompts/extract.md`, and the JSON Schema from `prompts/schema.json`. Its outputs are `email_text`, `message_id`, `subject`, `received` and `body` (the request).

The prompt and schema are copied into this node. If you change `prompts/extract.md` or `prompts/schema.json`, update this node too. To change the model, edit the model name at the top of the code: the `ANTHROPIC_MODEL` line in `.env` only affects the Python scripts.

### 4. HTTP Request (`Call Claude`)

| Setting | Value |
| --- | --- |
| Method | **POST** |
| URL | `https://api.anthropic.com/v1/messages` |
| Authentication | **Generic Credential Type** |
| Generic Auth Type | **Header Auth** |
| Header Auth | `Anthropic API key` (Step 2E) |
| Send Headers | On, **Using Fields Below**. Add `anthropic-version` = `2026-10-21` and `content-type` = `application/json` |
| Send Body | On |
| Body Content Type | **JSON** |
| Specify Body | **Using JSON** |
| JSON | Expression: `{{ JSON.stringify($json.body) }}` |

Then open the node's **Settings** tab and set **On Error** to **Continue**. A failed call (wrong key, rate limit, outage) then reaches the Validate node, which turns it into a `needs review` row instead of stopping the whole run.

### 5. Code (`Validate`)

| Setting | Value |
| --- | --- |
| Language | JavaScript |
| Mode | **Run Once for All Items** |
| Code | Paste the whole of `workflow/code_node.js` |

This node checks Claude's answer, converts the budget to USD, and sets the priority itself, so the text of an email cannot talk its way to "high". It reads the email from the node named `Build request`, so keep that name. It outputs:

- the 18 sheet columns, named exactly like the headers
- `priority` (`high`, `medium`, `low` or `needs review`)
- `message_id`
- `slack_text`

Emails that Claude says are not deals produce no output, so they get no row, no Slack post and no label.

### 6. Google Sheets (`Add to Deal Pipeline`)

| Setting | Value |
| --- | --- |
| Credential | `Google Sheets (test)` |
| Resource | **Sheet Within Document** |
| Operation | **Append Row** |
| Document | From list > `Deal Pipeline` |
| Sheet | From list > `Deals` |
| Mapping Column Mode | **Map Each Column Manually** |
| Options > Cell Format | **Let n8n format**. Values are written as they are, so text such as `=HYPERLINK(...)` from an email never becomes a formula. |

After you pick the sheet, n8n lists the 18 columns from the header row. Fill each one with the field of the same name:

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

### 7. IF (`High priority?`)

| Value 1 | Operator | Value 2 |
| --- | --- | --- |
| `{{ $('Validate').item.json.priority }}` | String > **is equal to** | `high` |

Connect the **true** output to node 8 and the **false** output to node 9. The expression uses `$('Validate').item` because this node's input is the Google Sheets result, not the Validate item.

### 8 and 9. Slack (`Post to #deals-urgent`, `Post to #deals-inbox`)

| Setting | Value |
| --- | --- |
| Credential | `Slack (deal triage bot)` |
| Resource | **Message** |
| Operation | **Send** |
| Send Message To | **Channel** |
| Channel | **By Name**: `#deals-urgent` (node 8) or `#deals-inbox` (node 9) |
| Message Type | **Simple Text Message** |
| Message Text | `{{ $('Validate').item.json.slack_text }}` |
| Options > Include Link to Workflow | **Off** |

The Validate node already builds the right text for each channel. Both templates, and the equivalent hand-written expressions, are in [docs/slack_messages.md](../docs/slack_messages.md).

### 10. Switch (`Label by priority`)

Connect the outputs of **both** Slack nodes to this one node.

| Setting | Value |
| --- | --- |
| Mode | **Rules** |
| Routing Rules | Four rules. Each compares `{{ $('Validate').item.json.priority }}` with String > **is equal to**: rule 1 `high`, rule 2 `medium`, rule 3 `low`, rule 4 `needs review`. Turn on **Rename Output** and name the outputs High, Medium, Low and Needs review. |

### 11 to 14. Gmail (`Label Deals/High`, `Label Deals/Medium`, `Label Deals/Low`, `Label Deals/Needs review`)

Add four Gmail nodes and connect the Switch outputs in order: High to `Label Deals/High`, and so on.

| Setting | Value |
| --- | --- |
| Credential | `Gmail (test inbox)` |
| Resource | **Message** |
| Operation | **Add Label** |
| Message ID | `{{ $('Validate').item.json.message_id }}` |
| Label Names or IDs | From the list: `Deals/High`, `Deals/Medium`, `Deals/Low` or `Deals/Needs review` |

Click **Publish** (or press **Shift+P**). n8n saves your edits automatically.

## Test with three samples

`scripts/send_samples.py` sends the fake sample emails to the test inbox as forwards, 10 seconds apart.

1. Copy `.env.example` to `.env` (git-ignored) if you have not yet, and set `TEST_GMAIL_ADDRESS` and `TEST_GMAIL_APP_PASSWORD` (a Gmail app password for the test account).
2. Make sure the workflow is **published**.
3. From the repo folder, using the virtual environment from the README, run:

   ```text
   .venv/bin/python scripts/send_samples.py --only 01,13,18       (macOS/Linux)
   .venv\Scripts\python scripts/send_samples.py --only 01,13,18   (Windows)
   ```

   Add `--dry-run` first if you only want to see what would be sent.
4. Wait up to 2 minutes, because Gmail is checked once a minute. You should see:

   | Sample | What it is | Sheet | Slack | Gmail label |
   | --- | --- | --- | --- | --- |
   | 01 | Lumora Skincare offers $3,500 for a Reel and 3 Stories | new row, Priority `high` (light red) | card in `#deals-urgent` | `Deals/High` |
   | 13 | Dewdrop Labs offers only free product | new row, Priority `low`, Red flags `product_only_payment` (amber) | two lines in `#deals-inbox` | `Deals/Low` |
   | 18 | Creator Economy Weekly newsletter | **no row** | nothing | none |

   Sample 18 passes the keyword filter (its subject says "brand deal rates"). Claude then marks it as not a deal, and the Validate node drops it.
5. In n8n, open **Executions** to see each run and the data at every node.

**Unread caveat.** Without extra settings, `send_samples.py` sends from the test account to itself. Gmail can mark mail you send to yourself as read, and the trigger only picks up **unread** mail, so the samples may never start the workflow. If nothing happens, either:

- set `SENDER_GMAIL_ADDRESS` and `SENDER_GMAIL_APP_PASSWORD` in `.env` to a second test account, so the samples arrive unread, or
- for the test only, set the Gmail Trigger's **Read Status** to **Unread and read emails**.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| Nothing happens | Is the workflow published? Did the email arrive unread (see the caveat above)? Look in **Executions**. |
| Row with Priority `needs review` and "API request failed" | The `Anthropic API key` credential: the Name must be `x-api-key` and the Value your key. Open the Call Claude node's output for the error message. |
| Slack error `not_in_channel` | Invite the bot to the channel: `/invite @Deal Triage`. |
| Slack error `channel_not_found` | The channel name in the Slack node must match exactly, including `#`. |
| Columns empty or in the wrong place in the sheet | Row 1 must match `templates/deal_pipeline_header.csv` exactly (see docs/sheet_setup.md). Open node 6: if the column fields are empty (changing the Sheet clears them), fill them in again as in the manual path, node 6. |
| Google "Access blocked" or `access_denied` | Add the test account under **Audience > Test users** (Step 2A). |
| A Google node fails after a week | Test-mode sign-ins expire after 7 days. Open the credential and **Sign in with Google** again. |
| Label list is empty in a Gmail node | Create the labels first (Step 1), then reopen the node. |

## Version notes

Written in December 2026 for n8n 3.6 (stable), before the workflow was first imported into a live n8n. If a screen differs from this guide, go by what n8n shows. Node versions in the workflow file: Gmail Trigger 1.4, Filter 2.4, Code 2, HTTP Request 4.5, Google Sheets 4.7, IF 2.4, Slack 2.7, Switch 3.5, Gmail 2.2.

Things that differ from older n8n tutorials:

- n8n 2.0 replaced the **Active** toggle with **Publish**.
- n8n 3.0 runs only in Docker (no npm install) and requires a **Signature Secret** on Slack credentials.
- n8n 3.0's Gmail Trigger skips drafts, scheduled mail, and sent mail that is not in the inbox.
