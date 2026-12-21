# Slack messages

> **Not connected yet.** The Slack nodes are built and configured but switched off, so nothing posts to Slack yet. This page describes how it works once you connect it: [BUILD_GUIDE.md](../workflow/BUILD_GUIDE.md).

Once connected, the workflow posts one Slack message per brand deal. Until then, the same text is saved as `slack_text` in the local file ([sample run](../results/n8n_run/deals.jsonl)).

| Priority | Channel | Message |
| --- | --- | --- |
| high | `#deals-urgent` | Full card, 5 lines |
| medium, low, needs review | `#deals-inbox` | Two lines |

Emails that turn out not to be deals (newsletters, receipts) get no message.

## How they look in Slack

The examples below are built from the answer key for the fake sample emails (`sample_data/expected.json`), so the model's wording in a real run differs a little. "Open the email" is a link to the email in Gmail.

**#deals-urgent** (sample 01):

```text
New high-priority deal: Lumora Skincare for Maya Chen
Budget: $3,500 | Deadline: 2027-01-15
Deliverables: 1 Instagram Reel (30-60 s), 3 Instagram Stories with link sticker
Red flags: none
Open the email
```

A budget in another currency shows the original amount too (sample 06): `Budget: $2,700 (2,500 EUR) | Deadline: 2027-02-14`.

**#deals-inbox**, medium (sample 02):

```text
Medium-priority deal: Kettle & Crumb for Nadia, budget $1,200, red flags: none
Kettle & Crumb offers $1,200 for one TikTok recipe video from Nadia, live by 20 Jan. Open the email
```

**#deals-inbox**, low with a red flag (sample 13):

```text
Low-priority deal: Dewdrop Labs for Maya, budget none, red flags: product_only_payment
Dewdrop Labs offers only a $180 product set for a Reel and 2 Stories from Maya, no cash. Open the email
```

**#deals-inbox**, when the model's answer could not be used (API error, invalid reply):

```text
Needs review: could not read the deal in "Fwd: Paid partnership proposal: Lumora Skincare x Maya Chen"
Open the email
```

## Where the text comes from

The **Validate** Code node ([workflow/code_node.js](../workflow/code_node.js), function `slackText`) builds the finished message and outputs it as the field `slack_text`. Both Slack nodes use the same Message Text expression:

```text
{{ $('Validate').item.json.slack_text }}
```

`$('Validate').item` is used instead of `$json` so the text still comes from Validate if you later put another node (for example Google Sheets) in between.

Slack node settings: Resource **Message**, Operation **Send**, Send Message To **Channel**, Channel **By Name** `#deals-urgent` (or `#deals-inbox`), Message Type **Simple Text Message**, and under Options set **Include Link to Workflow** to off (it is on by default and adds an extra line).

`slack_text` also escapes `<`, `>` and `&` in everything that came from the email or the model. Without that, a sender could write `<!channel>` or a disguised link into the brand name and Slack would act on it. That is why the workflow uses `slack_text` and not a template built in the Slack node.

## Building the same text by hand

If you build the Slack nodes yourself and want to see or change the template in n8n, these expressions give nearly the same layout from the Validate node's sheet fields (see the notes below for the differences). They do **not** escape `<`, `>` and `&`, so use them for a test inbox only, or keep `slack_text` and change `slackText` in `workflow/code_node.js` instead.

**#deals-urgent** (Message Text):

```text
New high-priority deal: {{ $('Validate').item.json.Brand }} for {{ $('Validate').item.json.Creator }}
Budget: {{ $('Validate').item.json['Budget (USD)'] ? '$' + $('Validate').item.json['Budget (USD)'].toLocaleString('en-US') : 'none' }} | Deadline: {{ $('Validate').item.json.Deadline || 'none' }}
Deliverables: {{ $('Validate').item.json.Deliverables || 'not specified' }}
Red flags: {{ $('Validate').item.json['Red flags'] || 'none' }}
<{{ $('Validate').item.json['Gmail link'] }}|Open the email>
```

**#deals-inbox** (Message Text):

```text
{{ $('Validate').item.json.Priority }}-priority deal: {{ $('Validate').item.json.Brand }} for {{ $('Validate').item.json.Creator }}, budget {{ $('Validate').item.json['Budget (USD)'] ? '$' + $('Validate').item.json['Budget (USD)'].toLocaleString('en-US') : 'none' }}, red flags: {{ $('Validate').item.json['Red flags'] || 'none' }}
{{ $('Validate').item.json.Summary }} <{{ $('Validate').item.json['Gmail link'] }}|Open the email>
```

Notes:

- Field names with spaces or brackets need the `['...']` form: `['Budget (USD)']`, `['Red flags']`, `['Gmail link']`.
- `<link|text>` is Slack's link format. It works because the Slack node's **Use Markdown?** option is on by default.
- The hand-built budget line shows US dollars only. `slack_text` also shows the original currency.
- The hand-built #deals-inbox line starts with the lower-case priority ("medium-priority deal"), and a needs-review row gets the same two lines instead of the short "Needs review" message.
