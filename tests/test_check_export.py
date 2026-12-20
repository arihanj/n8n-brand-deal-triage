import json

import pytest

from check_export import main

# Fake secrets are glued together at runtime so the gitleaks pre-commit hook never sees a whole one.
SECRETS = [
    ("Anthropic API key", "sk-" + "ant-api03-" + "A1b2" * 10),
    ("OpenAI-style sk- key", "sk-" + "proj-" + "Z9y8" * 10),
    ("Slack token", "xo" + "xb-" + "1234567890-" + "abcd" * 6),
    ("GitHub token", "gh" + "p_" + "Q" * 36),
    ("GitHub token", "github" + "_pat_" + "R" * 40),
    ("Google API key", "AI" + "za" + "S" * 35),
    ("Google OAuth client secret", "GOC" + "SPX-" + "T" * 28),
    ("JWT", ".".join(["ey" + "J" + "h" * 20, "ey" + "J" + "p" * 20, "s" * 20])),
    ("AWS access key", "AK" + "IA" + "U" * 16),
]


def export(js="return items;", **params):
    """A minimal n8n export: the credential is referenced by id and name, as n8n does it."""
    return {
        "nodes": [
            {"name": "Call Claude", "type": "n8n-nodes-base.httpRequest",
             "parameters": {"headerParameters": {"parameters": [{"name": "anthropic-version", "value": "2026-10-21"}]}},
             "credentials": {"httpHeaderAuth": {"id": "Xy12ab34Cd56ef78", "name": "Anthropic API key"}}},
            {"name": "Build request", "type": "n8n-nodes-base.code", "parameters": {"jsCode": js, **params}},
        ],
        "meta": {"instanceId": "0123456789abcdef" * 4},
    }


def run(tmp_path, capsys, data):
    path = tmp_path / "export.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    code = main([str(path)])
    out = capsys.readouterr()
    return code, out.out + out.err


def test_clean_export_passes(tmp_path, capsys):
    # sample-domain address, the prompt's fake webmail example, and an empty token are all fine
    js = "// From: priya.raman@lumoraskin.com, few-shot: priya.k@gmail.com, To: sam@agency.example"
    code, out = run(tmp_path, capsys, export(js, token=""))
    assert code == 0 and out.startswith("OK")


@pytest.mark.parametrize("what, secret", SECRETS)
def test_each_secret_type_fails_and_is_redacted(tmp_path, capsys, what, secret):
    code, out = run(tmp_path, capsys, export(f'const key = "{secret}";'))
    assert code == 1 and f"LEAK: {what} at $.nodes[1](Build request).parameters.jsCode" in out
    assert secret not in out


@pytest.mark.parametrize("params, what", [
    ({"password": "hunter2"}, 'non-empty "password"'),
    ({"clientSecret": "x"}, 'non-empty "clientSecret"'),
    ({"slackBotToken": "Zm9vYmFyYmF6" * 4}, 'long base64/hex blob in "slackBotToken"'),
])
def test_secret_named_keys_fail(tmp_path, capsys, params, what):
    code, out = run(tmp_path, capsys, export(**params))
    assert code == 1 and what in out


def test_gmail_address_fails(tmp_path, capsys):
    code, out = run(tmp_path, capsys, export("// ask real.person@gmail.com"))
    assert code == 1 and "email address" in out and "r***@gmail.com" in out and "real.person" not in out


def test_example_address_passes(tmp_path, capsys):
    assert run(tmp_path, capsys, export("// ask anyone@brand.example or ops@example.com"))[0] == 0


def test_missing_file_fails(tmp_path, capsys):
    assert main([str(tmp_path / "nope.json")]) == 1 and "not found" in capsys.readouterr().err
