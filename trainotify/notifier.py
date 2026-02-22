"""
Core notify() and send() functions.
"""

import time
import threading
import traceback
import contextlib
from . import formatter as _formatter_module
from . import mailer as _mailer


# Internal state — reset with reset()
_state: dict = {
    "call_count": 0,
    "start_time": None,
    "last_sent_time": None,
}


def _dispatch(subject: str, body: str, image_path: str | None, silent: bool, label: str) -> None:
    """Send an email in a background thread so the training loop isn't blocked."""
    def _run():
        try:
            _mailer.send(subject, body, image_path=image_path)
            if not silent:
                print(f"[trainotify] Email sent{label}")
        except Exception as e:
            if not silent:
                print(f"[trainotify] Failed to send email: {e}")

    threading.Thread(target=_run, daemon=True).start()


def notify(
    metrics: dict,
    every: int | None = 1,
    every_minutes: float | None = None,
    total: int | None = None,
    silent: bool = False,
) -> bool:
    """
    Call this inside your training loop. Sends an email based on epoch count,
    elapsed time, or both — whichever triggers first.

    Emails are sent in a background thread so your training loop is never blocked.

    Args:
        metrics:       Dict of metric names to values, e.g. {"epoch": 5, "loss": 0.34}.
        every:         Send every N calls. Set to None to disable count-based sending.
        every_minutes: Send every N minutes. Set alongside every to use both triggers.
        total:         Optional total epochs/steps, shown in the subject line.
        silent:        If True, suppress print output.

    Returns:
        True if an email was dispatched this call, False otherwise.

    Examples:
        # Every 10 epochs:
        trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=10, total=100)

        # Every 15 minutes:
        trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=None, every_minutes=15)

        # Every 10 epochs OR every 15 minutes, whichever comes first:
        trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=10, every_minutes=15)
    """
    if every is not None and every <= 0:
        raise ValueError("every must be a positive integer or None")

    now = time.time()

    if _state["start_time"] is None:
        _state["start_time"] = now

    _state["call_count"] += 1
    count = _state["call_count"]

    by_count = every is not None and count % every == 0
    by_time = (
        every_minutes is not None
        and (
            _state["last_sent_time"] is None
            or now - _state["last_sent_time"] >= every_minutes * 60
        )
    )

    if not by_count and not by_time:
        return False

    enriched = dict(metrics)
    enriched["elapsed"] = now - _state["start_time"]

    subject, body = _formatter_module._active_formatter(enriched, count, total)

    # Update last_sent_time before dispatching so rapid calls don't double-trigger
    _state["last_sent_time"] = now
    _dispatch(subject, body, image_path=None, silent=silent, label=f" (notification #{count})")
    return True


def send(
    message: str,
    subject: str = "[trainotify] Manual update",
    image: str | None = None,
    silent: bool = False,
) -> bool:
    """
    Send a manual email — no formatting, no counters, just your message.
    Optionally attach an image (e.g. a saved matplotlib plot).

    Emails are sent in a background thread so your training loop is never blocked.

    Args:
        message: The email body exactly as you write it.
        subject: Email subject line. Defaults to "[trainotify] Manual update".
        image:   Optional path to an image file to attach (png, jpg, etc.).
        silent:  If True, suppress print output.

    Returns:
        True if the email was dispatched successfully.

    Example:
        trainotify.send(
            subject="Confusion matrix — epoch 50",
            message="Class A recall dropped. Investigate class imbalance.",
            image="confusion_matrix.png",
        )
    """
    _dispatch(subject, message, image_path=image, silent=silent, label=f": {subject!r}")
    return True


@contextlib.contextmanager
def session(silent: bool = False):
    """
    Context manager that sends an email if your training crashes.

    Catches any exception, emails you the error and full traceback,
    then re-raises so the script still fails as normal.

    Example:
        with trainotify.session():
            for epoch in range(100):
                loss = train()
                trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=10)
    """
    try:
        yield
    except Exception as e:
        body = f"Exception: {type(e).__name__}: {e}\n\n{traceback.format_exc()}"
        _dispatch(
            subject="[trainotify] Training CRASHED",
            body=body,
            image_path=None,
            silent=silent,
            label=" (crash report)",
        )
        raise


def reset() -> None:
    """Reset internal state. Useful if running multiple training jobs."""
    global _state
    _state = {"call_count": 0, "start_time": None, "last_sent_time": None}
