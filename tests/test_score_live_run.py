from score_live_run import COLUMNS, _subject, score
from eval_extraction import EXPECTED, load_emails


def _perfect_rows():
    emails = load_emails()
    rows = []
    for i, e in EXPECTED.items():
        if not e["is_deal"]:
            continue
        row = {c: e[f] for f, c in COLUMNS.items()}
        row["Platforms"], row["Red flags"] = ", ".join(e["platforms"]), ", ".join(e["red_flags"])
        row["Budget (USD)"] = "" if e["budget_usd"] is None else f"${e['budget_usd']:,.2f}"
        row = {k: ("" if v is None else str(v)) for k, v in row.items()}
        row["Subject"] = "Fwd: " + _subject(emails[i])
        row["Processed"] = "2026-12-22T10:00:15+00:00"
        rows.append(row)
    return rows


def test_perfect_sheet_scores_perfectly():
    log = [{"id": i, "sent_at_utc": "2026-12-22T10:00:00+00:00"} for i in EXPECTED]
    s = score(_perfect_rows(), log)
    assert s["mistakes"] == [] and s["rows_for_deals"] == s["deals"] == 18
    assert s["non_deals_without_row"] == 3 and s["scams_flagged"] == 3
    assert s["avg_seconds_send_to_row"] == 15.0 and s["unmatched_rows"] == 0 and s["brand_and_budget"] == 17


def test_wrong_cells_are_reported():
    rows = _perfect_rows()
    rows[0]["Priority"], rows[0]["Deadline"] = "low", "15/01/2027"  # date in another format is still read
    s = score(rows, [])
    assert [(m[0], m[1]) for m in s["mistakes"]] == [("01", "priority")]
    assert s["avg_seconds_send_to_row"] is None
