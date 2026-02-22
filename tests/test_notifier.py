"""
Tests for trainotify — run with: pytest tests/
"""

import pytest
import trainotify
from trainotify.formatter import plain_text
from trainotify import notifier


def test_plain_text_formatter_output():
    subject, body = plain_text(
        metrics={"epoch": 5, "loss": 0.3421, "accuracy": 0.874},
        call_count=1,
        total=100,
    )
    assert "epoch 5/100" in subject
    assert "loss" in body
    assert "0.342100" in body


def test_notify_respects_every(monkeypatch):
    """notify() should only send on every Nth call."""
    sent = []
    monkeypatch.setattr("trainotify.mailer.send", lambda s, b, image_path=None: sent.append(1))

    notifier.reset()
    for i in range(10):
        trainotify.notify(metrics={"epoch": i, "loss": 0.1 * i}, every=3, silent=True)

    # calls 3, 6, 9 should trigger → 3 emails
    assert len(sent) == 3


def test_notify_returns_true_on_send(monkeypatch):
    monkeypatch.setattr("trainotify.mailer.send", lambda s, b, image_path=None: None)
    notifier.reset()
    result = trainotify.notify(metrics={"epoch": 0}, every=1, silent=True)
    assert result is True


def test_notify_returns_false_when_not_sending(monkeypatch):
    monkeypatch.setattr("trainotify.mailer.send", lambda s, b, image_path=None: None)
    notifier.reset()
    trainotify.notify(metrics={"epoch": 0}, every=5, silent=True)  # call 1
    result = trainotify.notify(metrics={"epoch": 1}, every=5, silent=True)  # call 2
    assert result is False


def test_notify_every_minutes(monkeypatch):
    """notify() should send based on elapsed time when every_minutes is set."""
    sent = []
    monkeypatch.setattr("trainotify.mailer.send", lambda s, b, image_path=None: sent.append(1))

    fake_time = [0.0]
    monkeypatch.setattr("trainotify.notifier.time.time", lambda: fake_time[0])

    notifier.reset()

    # t=0 — first call always sends (last_sent_time is None)
    trainotify.notify(metrics={"epoch": 0}, every=None, every_minutes=15, silent=True)
    assert len(sent) == 1

    # t=5min — not enough time elapsed
    fake_time[0] = 300
    trainotify.notify(metrics={"epoch": 1}, every=None, every_minutes=15, silent=True)
    assert len(sent) == 1

    # t=15min — triggers
    fake_time[0] = 900
    trainotify.notify(metrics={"epoch": 2}, every=None, every_minutes=15, silent=True)
    assert len(sent) == 2


def test_notify_every_and_every_minutes_either_triggers(monkeypatch):
    """When both are set, either condition is enough to send."""
    sent = []
    monkeypatch.setattr("trainotify.mailer.send", lambda s, b, image_path=None: sent.append(1))

    fake_time = [0.0]
    monkeypatch.setattr("trainotify.notifier.time.time", lambda: fake_time[0])

    notifier.reset()

    # call 1, t=0 — first call sends (last_sent_time is None, every_minutes triggers)
    trainotify.notify(metrics={"epoch": 0}, every=5, every_minutes=15, silent=True)
    assert len(sent) == 1

    # call 2, t=1min — neither condition met
    fake_time[0] = 60
    trainotify.notify(metrics={"epoch": 1}, every=5, every_minutes=15, silent=True)
    assert len(sent) == 1

    # call 5, t=2min — every=5 triggers (count-based)
    for i in range(2, 5):
        fake_time[0] = 120
        trainotify.notify(metrics={"epoch": i}, every=5, every_minutes=15, silent=True)
    assert len(sent) == 2


def test_configure_raises_without_credentials():
    trainotify.configure(sender_email=None, sender_password=None)
    with pytest.raises(RuntimeError, match="credentials not set"):
        from trainotify.mailer import send
        send("subject", "body")


def test_send_manual_email(monkeypatch):
    sent = []
    monkeypatch.setattr("trainotify.mailer.send", lambda s, b, image_path=None: sent.append((s, b, image_path)))
    result = trainotify.send(message="Class A recall dropped.", subject="Custom subject", silent=True)
    assert result is True
    assert sent[0][0] == "Custom subject"
    assert sent[0][1] == "Class A recall dropped."
    assert sent[0][2] is None


def test_send_manual_with_image(monkeypatch, tmp_path):
    img_file = tmp_path / "plot.png"
    img_file.write_bytes(b"\x89PNG\r\n")

    sent = []
    monkeypatch.setattr("trainotify.mailer.send", lambda s, b, image_path=None: sent.append(image_path))
    trainotify.send(message="Here is the plot.", image=str(img_file), silent=True)
    assert sent[0] == str(img_file)


def test_custom_formatter(monkeypatch):
    monkeypatch.setattr("trainotify.mailer.send", lambda s, b, image_path=None: None)
    notifier.reset()

    def my_formatter(metrics, call_count, total):
        return "custom subject", "custom body"

    trainotify.set_formatter(my_formatter)

    sent = []
    monkeypatch.setattr(
        "trainotify.mailer.send", lambda s, b, image_path=None: sent.append((s, b))
    )
    trainotify.notify(metrics={"epoch": 0}, every=1, silent=True)
    assert sent[0] == ("custom subject", "custom body")

    # Reset formatter back to default
    trainotify.set_formatter(plain_text)
