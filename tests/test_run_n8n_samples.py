import json

import run_n8n_samples
from run_n8n_samples import wrong_channel


def test_only_high_priority_belongs_in_urgent():
    def row(i, priority, channel):
        return {"message_id": i, "priority": priority, "slack_channel": channel}
    rows = [row("a", "high", "#deals-urgent"), row("b", "needs review", "#deals-inbox"),
            row("c", "low", "#deals-urgent"), row("d", "high", "#deals-inbox")]
    assert wrong_channel(rows) == ["c", "d"]


def test_real_emails_in_the_local_file_are_never_published(tmp_path, monkeypatch):
    before, after = [{"message_id": "real-1"}, {"message_id": "01"}], [{"message_id": "02"}, {"message_id": "real-2"}]
    output = tmp_path / "deals.jsonl"
    output.write_text("".join(json.dumps(r) + "\n" for r in before), encoding="utf-8", newline="\n")
    start = output.stat().st_size
    with output.open("a", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r) + "\n" for r in after)
    monkeypatch.setattr(run_n8n_samples, "OUTPUT", output)
    lines = run_n8n_samples.sample_lines(start, {"01", "02"})
    assert [json.loads(line)["message_id"] for line in lines] == ["02"]
    assert run_n8n_samples.sample_lines(0, {"x"}) == []
