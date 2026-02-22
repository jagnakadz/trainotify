import pytest
from trainotify import notifier as _notifier
from trainotify import mailer as _mailer


@pytest.fixture(autouse=True)
def sync_dispatch(monkeypatch):
    """
    Replace _dispatch with a synchronous version for all tests.
    Without this, background threads may not finish before assertions run.
    """
    def _sync(subject, body, image_path, silent, label):
        try:
            _mailer.send(subject, body, image_path=image_path)
            if not silent:
                print(f"[trainotify] Email sent{label}")
        except Exception as e:
            if not silent:
                print(f"[trainotify] Failed to send email: {e}")

    monkeypatch.setattr(_notifier, "_dispatch", _sync)
