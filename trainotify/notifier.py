"""
Core notify() and send() functions.
"""

import time
from . import formatter as _formatter_module
from . import mailer as _mailer


# Internal state — reset with reset()
_state: dict = {
    "call_count": 0,
    "start_time": None,
    "last_sent_time": None,
}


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

    Args:
        metrics:       Dict of metric names to values, e.g. {"epoch": 5, "loss": 0.34}.
        every:         Send every N calls. Set to None to disable count-based sending.
        every_minutes: Send every N minutes. Set alongside every to use both triggers.
        total:         Optional total epochs/steps, shown in the subject line.
        silent:        If True, suppress print output.

    Returns:
        True if an email was sent this call, False otherwise.

    Examples:
        # Every 10 epochs:
        trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=10, total=100)

        # Every 15 minutes:
        trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=None, every_minutes=15)

        # Every 10 epochs OR every 15 minutes, whichever comes first:
        trainotify.notify(metrics={"epoch": epoch, "loss": loss}, every=10, every_minutes=15)
    """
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

    try:
        _mailer.send(subject, body)
        _state["last_sent_time"] = now
        if not silent:
            print(f"[trainotify] Email sent (notification #{count})")
        return True
    except Exception as e:
        if not silent:
            print(f"[trainotify] Failed to send email: {e}")
        return False


def send(
    message: str,
    subject: str = "[trainotify] Manual update",
    image: str | None = None,
    silent: bool = False,
) -> bool:
    """
    Send a manual email — no formatting, no counters, just your message.
    Optionally attach an image (e.g. a saved matplotlib plot).

    Args:
        message: The email body exactly as you write it.
        subject: Email subject line. Defaults to "[trainotify] Manual update".
        image:   Optional path to an image file to attach (png, jpg, etc.).
        silent:  If True, suppress print output.

    Returns:
        True if the email was sent successfully.

    Example:
        trainotify.send(
            subject="Confusion matrix — epoch 50",
            message="Class A recall dropped. Investigate class imbalance.",
            image="confusion_matrix.png",
        )
    """
    try:
        _mailer.send(subject, message, image_path=image)
        if not silent:
            print(f"[trainotify] Email sent: {subject!r}")
        return True
    except Exception as e:
        if not silent:
            print(f"[trainotify] Failed to send email: {e}")
        return False


def reset() -> None:
    """Reset internal state. Useful if running multiple training jobs."""
    global _state
    _state = {"call_count": 0, "start_time": None, "last_sent_time": None}
