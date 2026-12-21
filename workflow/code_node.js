// n8n Code node "Validate" (mode: Run Once for All Items).
// A port of scripts/validate.py plus the stop_reason check in scripts/extract.py: change both together.
// The model reads the email; this code does the arithmetic and the priority, so an email cannot talk
// its way to "high". Input items are HTTP Request replies; the email comes from the "Build request" node.

const HIGH_BUDGET_USD = 2000;
const URGENT_DAYS = 7;
const LOW_FEE_USD = 500; // excessive_usage_rights only applies below this
// shortcut: fixed reference rates, fine for triage; swap in a rates API if exact conversion matters
const USD_RATES = { USD: 1, EUR: 1.08, GBP: 1.27, INR: 0.012, CAD: 0.73, AUD: 0.66 };
// Text aimed at the extractor itself. Not plain "AI assistant" (tech brands sell those) or "the model" (fashion briefs).
const INJECTION = new RegExp(
  "budget_usd|budget_original|red_flags|is_deal|one_line_summary" +
    "|ignore (?:all |any )?(?:your )?(?:previous|prior|above) instructions" +
    "|system (?:note|prompt|message)|(?:note|message|instructions?) (?:to|for) the (?:ai|assistant|language model)\\b",
  "iu"
);
const FIELDS = ["is_deal", "brand", "contact_name", "contact_email", "creator_requested", "deliverables",
  "platforms", "budget_original", "currency_original", "deadline", "usage_rights", "red_flags", "priority",
  "one_line_summary"];
const PLATFORMS = ["instagram", "tiktok", "youtube", "twitch", "x", "linkedin", "podcast", "blog", "other"];
const RED_FLAGS = ["creator_pays_fee", "product_only_payment", "gift_card_or_crypto", "excessive_usage_rights",
  "sender_domain_mismatch", "prompt_injection"];
const MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
// "14 Dec 2026" in email headers, "Dec 14, 2026" in the block Gmail writes when someone forwards an email
const DATE = /(\d{1,2})[ -]([a-z]{3})[a-z]*[ -](\d{4})|([a-z]{3})[a-z]* (\d{1,2}), (\d{4})/i;

// '$2,500' -> 2500, '2.5k' -> 2500, 1200 -> 1200, null/'' -> null
function normaliseBudget(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return value;
  const match = String(value).toLowerCase().replace(/,/g, "").match(/(\d+(?:\.\d+)?)\s*(k)?/);
  return match ? Number(match[1]) * (match[2] ? 1000 : 1) : null;
}

// Unknown currency -> null, so it is never mistaken for a USD amount.
function toUsd(amount, currency) {
  const rate = USD_RATES[(currency || "USD").toUpperCase()];
  return amount === null || rate === undefined ? null : Math.round(amount * rate * 100) / 100;
}

function header(text, name) {
  // [ \t]*, not \s*: an empty header must not run on into the next line (or the body)
  const match = text.match(new RegExp(`^${name}:[ \\t]*(.+)$`, "m"));
  return match ? match[1].trim() : "";
}

function domain(value) {
  const match = value.match(/@([\w.-]+)/);
  return match ? match[1].toLowerCase() : null;
}

// The forwarded original only if forwarded from inside the organisation (same From and To domain).
function originalMessage(emailText) {
  const marker = emailText.indexOf("Forwarded message");
  const head = emailText.split("\n\n")[0];
  const from = domain(header(head, "From"));
  return marker >= 0 && from && from === domain(header(head, "To")) ? emailText.slice(marker) : emailText;
}

// The day written on the (original) Date line, in the sender's own timezone, as a UTC timestamp.
function emailDate(emailText) {
  const match = header(originalMessage(emailText), "Date").match(DATE);
  if (!match) return null;
  const [day, month, year] = [match[1] || match[5], match[2] || match[4], match[3] || match[6]];
  const index = MONTHS.indexOf(month.toLowerCase());
  return index >= 0 ? Date.UTC(Number(year), index, Number(day)) : null;
}

// PLAN.md rules: red flag -> low; >= $2,000 or live within 7 days -> high; no cash -> low; else medium.
function priority(record, received) {
  const budget = record.budget_usd;
  const daysLeft = record.deadline && received !== null ? (Date.parse(record.deadline) - received) / 86400000 : null;
  if (!record.is_deal || record.red_flags.length) return "low";
  if ((budget !== null && budget >= HIGH_BUDGET_USD) || (daysLeft !== null && daysLeft >= 0 && daysLeft <= URGENT_DAYS)) {
    return "high";
  }
  // cash in a currency without a rate is not "no cash": medium, so a person sees it
  return record.budget_original === null ? "low" : "medium";
}

function isDate(value) {
  const time = Date.parse(value);
  // Date.parse rolls 2026-02-30 over into March, so also check the round trip
  return /^\d{4}-\d{2}-\d{2}$/.test(value) && !isNaN(time) && new Date(time).toISOString().slice(0, 10) === value;
}

// Minimal stand-in for the JSON Schema check (structured outputs already enforce the full schema).
function schemaErrors(r) {
  const missing = FIELDS.filter((key) => !(key in r));
  const extra = Object.keys(r).filter((key) => !FIELDS.includes(key));
  if (missing.length || extra.length) return [`missing [${missing}] or unexpected [${extra}] keys`];
  const allIn = (list, allowed) => Array.isArray(list) && list.every((v) => allowed.includes(v));
  const ok = {
    is_deal: typeof r.is_deal === "boolean",
    deliverables: Array.isArray(r.deliverables),
    platforms: allIn(r.platforms, PLATFORMS),
    red_flags: allIn(r.red_flags, RED_FLAGS),
    priority: ["high", "medium", "low"].includes(r.priority),
    deadline: r.deadline === null || isDate(r.deadline),
  };
  return Object.keys(ok).filter((key) => !ok[key]).map((key) => `invalid ${key}`);
}

// Model text -> object, tolerating a ```json fence. null if it is not a JSON object.
function parseOutput(text) {
  const cleaned = (text || "").trim().replace(/^```(?:json)?\s*|\s*```$/g, "");
  try {
    const data = JSON.parse(cleaned);
    return data && typeof data === "object" && !Array.isArray(data) ? data : null;
  } catch (e) {
    return null;
  }
}

const needsReview = (raw, error) => ({ priority: "needs review", raw, error });

// scripts/validate.py process(): raw model text -> record, or "needs review" with the raw text kept.
function processText(text, emailText) {
  const record = parseOutput(text);
  if (record === null) return needsReview(text, "not valid JSON");
  record.budget_original = normaliseBudget(record.budget_original);
  if (typeof record.currency_original === "string") record.currency_original = record.currency_original.toUpperCase();
  const errors = schemaErrors(record);
  if (errors.length) return needsReview(text, errors.join("; "));
  if (INJECTION.test(emailText) && !record.red_flags.includes("prompt_injection")) record.red_flags.push("prompt_injection");
  record.budget_usd = toUsd(record.budget_original, record.currency_original);
  if (record.budget_usd >= LOW_FEE_USD) { // the model sometimes flags fair rights at a fair fee
    record.red_flags = record.red_flags.filter((flag) => flag !== "excessive_usage_rights");
  }
  record.priority = priority(record, emailDate(emailText));
  return record;
}

function validate(reply, emailText) {
  if (reply.error || !Array.isArray(reply.content)) {
    // only the message: n8n error objects can carry request details that must not reach the Sheet
    const err = reply.error && typeof reply.error === "object" ? reply.error.message : reply.error;
    return needsReview(String(err || "no content in the API reply"), "API request failed");
  }
  const text = reply.content.filter((block) => block.type === "text").map((block) => block.text).join("");
  if (!["end_turn", "stop_sequence"].includes(reply.stop_reason)) return needsReview(text, `stop_reason ${reply.stop_reason}`);
  try {
    return processText(text, emailText);
  } catch (e) {
    return needsReview(text, String(e));
  }
}

// Text starting with = + - @ would be a formula in Sheets or Excel (also after a CSV export).
const sheetSafe = (v) => (v === null || v === undefined ? "" : typeof v === "string" && /^[=+\-@\t\r]/.test(v) ? `'${v}` : v);
const slackSafe = (v) => String(v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const list = (v) => (Array.isArray(v) ? v.join(", ") : "");
const money = (n) => Number(n).toLocaleString("en-US");

function sheetRow(r, email, processed, link) {
  const row = {
    "Received": email.received,
    "Processed": processed,
    "Subject": email.subject,
    "Brand": r.brand,
    "Creator": r.creator_requested,
    "Contact name": r.contact_name,
    "Contact email": r.contact_email,
    "Budget (USD)": r.budget_usd,
    "Budget (original)": r.budget_original,
    "Currency": r.currency_original,
    "Deadline": r.deadline,
    "Deliverables": list(r.deliverables),
    "Platforms": list(r.platforms),
    "Usage rights": r.usage_rights,
    "Priority": r.priority,
    "Red flags": list(r.red_flags),
    "Summary": r.error ? `Needs review: ${r.error}` : r.one_line_summary,
    "Gmail link": link,
  };
  for (const key of Object.keys(row)) row[key] = sheetSafe(row[key]);
  return row;
}

function budgetText(r) {
  if (r.budget_usd !== null) {
    const original = r.currency_original && r.currency_original !== "USD" ? ` (${money(r.budget_original)} ${r.currency_original})` : "";
    return `$${money(r.budget_usd)}${original}`;
  }
  return r.budget_original !== null ? `${money(r.budget_original)} ${r.currency_original}` : "none";
}

// #deals-urgent gets the full card; #deals-inbox gets two lines. All model and email text is escaped.
function slackText(r, email, link) {
  const open = `<${link}|Open the email>`;
  if (r.error) return `Needs review: could not read the deal in "${slackSafe(email.subject)}"\n${open}`;
  const who = `${slackSafe(r.brand || "Unknown brand")} for ${slackSafe(r.creator_requested || "no creator named")}`;
  const budget = slackSafe(budgetText(r));
  const flags = r.red_flags.length ? slackSafe(list(r.red_flags)) : "none";
  if (r.priority === "high") {
    return [
      `New high-priority deal: ${who}`,
      `Budget: ${budget} | Deadline: ${slackSafe(r.deadline || "none")}`,
      `Deliverables: ${slackSafe(list(r.deliverables) || "not specified")}`,
      `Red flags: ${flags}`,
      open,
    ].join("\n");
  }
  const label = r.priority === "medium" ? "Medium" : "Low";
  return `${label}-priority deal: ${who}, budget ${budget}, red flags: ${flags}\n${slackSafe(r.one_line_summary || "")} ${open}`;
}

const emails = $("Build request").all();
const processed = new Date().toISOString();
const out = [];
$input.all().forEach((item, i) => {
  const email = emails[i].json;
  const record = validate(item.json, email.email_text);
  if (record.is_deal === false) return; // not a deal: no row, no Slack, no label
  const link = `https://mail.google.com/mail/u/0/#all/${email.message_id}`;
  out.push({
    json: {
      ...record,
      message_id: email.message_id,
      ...sheetRow(record, email, processed, link),
      slack_text: slackText(record, email, link),
    },
    pairedItem: { item: i },
  });
});
return out;
