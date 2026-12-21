# Deal Pipeline sheet: setup

> **Not connected yet.** The Google Sheets node is built and configured but switched off, so nothing writes to a sheet yet. This page describes how it works once you connect it: [BUILD_GUIDE.md](../workflow/BUILD_GUIDE.md).

Once connected, the n8n workflow appends one row per brand deal to the **Deals** tab of a Google Sheet called **Deal Pipeline**. Create the sheet in the Google Drive of your **test** Google account (the same one you connect to n8n), not a personal one. It takes about five minutes.

## 1. Create the sheet and the header row

1. Go to [sheets.new](https://sheets.new) while signed in to the test account.
2. Rename the spreadsheet (top left, "Untitled spreadsheet") to `Deal Pipeline`.
3. Rename the tab at the bottom from `Sheet1` to `Deals` (double-click the tab).
4. Add the header row. Pick one way:
   - **Import:** File > Import > Upload > choose `templates/deal_pipeline_header.csv` > Import location: **Replace current sheet** > Import data. Check that the tab is still called `Deals` and rename it if not.
   - **Paste:** open `templates/deal_pipeline_header.csv` in a text editor (Notepad, TextEdit), copy the line, click cell A1, paste, then Data > Split text to columns.

Row 1 must hold these 18 headers, in this order, spelled exactly like this. n8n matches columns by name, and the match is case-sensitive.

| Column | Header | What the workflow writes |
| --- | --- | --- |
| A | Received | When the email arrived (ISO 8601, UTC) |
| B | Processed | When the workflow handled it (ISO 8601, UTC) |
| C | Subject | Email subject (samples sent through Gmail start with "Fwd: ") |
| D | Brand | Company making the offer |
| E | Creator | Creator the brand asked for |
| F | Contact name | Person who wrote the email |
| G | Contact email | Their address |
| H | Budget (USD) | Cash budget converted to US dollars (a number) |
| I | Budget (original) | Cash budget as stated in the email (a number) |
| J | Currency | Currency of the original budget (USD, EUR, INR, ...) |
| K | Deadline | Date the content should be live (YYYY-MM-DD) |
| L | Deliverables | Requested content, comma-separated |
| M | Platforms | instagram, tiktok, youtube, ... comma-separated |
| N | Usage rights | What the brand may do with the content |
| O | Priority | high, medium, low or needs review |
| P | Red flags | Scam and risk flags, comma-separated (empty if none) |
| Q | Summary | One-line summary (or "Needs review: ..." with the reason) |
| R | Gmail link | Opens the email in Gmail (a dead link for samples sent through the webhook) |

Do not leave empty columns between headers, and do not add columns before column R. Extra columns to the right (for example your own "Notes" or "Status") are fine: the workflow leaves them alone.

## 2. Freeze the header

View > Freeze > **1 row**.

## 3. Number formats

- **Budget (USD):** click the column letter **H** > Format > Number > **Currency**. 3500 shows as $3,500.00.
- **Deadline:** click **K** > Format > Number > **Custom date and time**, enter `yyyy-mm-dd`, Apply.

The workflow writes with **Cell Format: Let n8n format** (raw values), so Google Sheets never turns email text into a formula. That has one side effect: the deadline arrives as text that already reads `2027-01-15`. Text in this form sorts in date order, so sorting by Deadline works. The date format above makes deadlines you type in by hand look the same.

A cell that starts with an apostrophe, like `'=HYPERLINK(...)`, is email text that starts like a formula. The workflow adds the apostrophe on purpose, as a second guard in case the sheet is exported to CSV or Excel.

## 4. Conditional formatting

Select columns **A to R** (click A, then Shift-click R), then Format > Conditional formatting. Add three rules. For each one:

1. **Apply to range:** `A2:R`
2. **Format cells if:** Custom formula is
3. Enter the formula, pick the fill colour, Done.

Google Sheets uses the **first** matching rule from the top of the list, so keep this order (drag the rules to reorder them):

| Order | Rule | Custom formula | Fill colour |
| --- | --- | --- | --- |
| 1 | Any red flag: amber row | `=$P2<>""` | light yellow 1 (`#FFD966`) |
| 2 | High priority: light red row | `=$O2="high"` | light red 3 (`#F4CCCC`) |
| 3 | Low priority: grey row | `=$O2="low"` | light gray 2 (`#EFEFEF`) |

The red-flag rule comes first because every flagged deal is also "low": on top, a scam shows amber, not grey. The `$` before the column letter keeps each rule looking at column P or O while it colours the whole row. Medium and needs-review rows keep the default white.

## 5. Filter

Click any cell in row 1 > Data > **Create a filter**. Each header gets a filter button, so you can show only `high` rows, sort by Deadline, and so on.

If filter criteria are set when the workflow adds a row, that row can be hidden until you clear the criteria. Sorting is safe.

## 6. Connect it in n8n

Continue with step B2 of [workflow/BUILD_GUIDE.md](../workflow/BUILD_GUIDE.md#part-b-connect-google-sheets-and-slack).
