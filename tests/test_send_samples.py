import pytest

import send_samples


@pytest.mark.parametrize("address, password", [("", ""), ("your-test-inbox@gmail.com", "your-app-password")])
def test_without_gmail_settings_it_skips_and_never_connects(monkeypatch, capsys, address, password):
    monkeypatch.setattr("sys.argv", ["send_samples.py"])
    monkeypatch.setenv("TEST_GMAIL_ADDRESS", address)
    monkeypatch.setenv("TEST_GMAIL_APP_PASSWORD", password)
    monkeypatch.setenv("SENDER_GMAIL_ADDRESS", "")
    monkeypatch.setenv("SENDER_GMAIL_APP_PASSWORD", "")
    monkeypatch.setattr(send_samples.smtplib, "SMTP_SSL", lambda *a: pytest.fail("connected to Gmail"))
    send_samples.main()
    assert "Skipped, nothing sent" in capsys.readouterr().out
