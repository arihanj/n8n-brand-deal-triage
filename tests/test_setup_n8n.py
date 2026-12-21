from subprocess import CompletedProcess

import pytest

import setup_n8n

KEY = "not-a-real-key"


@pytest.fixture
def docker(monkeypatch, tmp_path):
    """Stands in for `docker compose`: records each call and answers with the given output."""
    calls, answer = [], {"stdout": "", "code": 0}

    def compose(*args, **kwargs):
        calls.append((args, kwargs.get("input")))
        return CompletedProcess(args, answer["code"] if "import:credentials" in args[-1] else 0, answer["stdout"], "")
    monkeypatch.setattr(setup_n8n, "compose", compose)
    monkeypatch.setattr(setup_n8n, "wait_for", lambda *args: None)
    monkeypatch.setattr(setup_n8n, "load_dotenv", lambda path: None)
    monkeypatch.setattr(setup_n8n, "ROOT", tmp_path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    return calls, answer


def test_the_key_reaches_n8n_through_the_pipe_only(docker, capsys):
    calls, _ = docker
    setup_n8n.main()
    assert [stdin for _, stdin in calls if stdin and KEY in stdin] and "import:workflow" in calls[-1][0][-1]
    assert KEY not in str([args for args, _ in calls]) and KEY not in capsys.readouterr().out


def test_a_workflow_already_in_n8n_is_not_overwritten(docker):
    calls, answer = docker
    answer["stdout"] = f"{setup_n8n.WORKFLOW_ID}|Brand deal triage"
    setup_n8n.main()
    assert not [args for args, _ in calls if "import" in args[-1]]


def test_an_n8n_error_is_shown_without_the_key(docker):
    _, answer = docker
    answer.update(stdout=f"bad credential {KEY}", code=1)
    with pytest.raises(SystemExit) as stop:
        setup_n8n.main()
    assert "bad credential [key]" in str(stop.value) and KEY not in str(stop.value)
