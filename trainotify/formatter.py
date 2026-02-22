"""
Email body formatters.

The active formatter is controlled by `set_formatter()`.
To write a custom formatter, define a function with this signature:

    def my_formatter(metrics: dict, call_count: int, total: int | None) -> tuple[str, str]:
        ...
        return subject, body

Then register it:

    from trainotify import set_formatter
    set_formatter(my_formatter)
"""

from datetime import timedelta
from typing import Callable


def plain_text(metrics: dict, call_count: int, total: int | None) -> tuple[str, str]:
    """Default plain-text formatter."""
    epoch = metrics.get("epoch", call_count)
    total_str = f"/{total}" if total is not None else ""
    subject = f"[trainotify] Training update — epoch {epoch}{total_str}"

    lines = [
        "Training Update",
        "=" * 40,
        f"Notification #{call_count}",
        "",
        "Metrics",
        "-" * 40,
    ]

    for key, value in metrics.items():
        if key == "elapsed":
            lines.append(f"  {key:<20} {timedelta(seconds=int(value))}")
        elif isinstance(value, float):
            lines.append(f"  {key:<20} {value:.6f}")
        else:
            lines.append(f"  {key:<20} {value}")

    lines += ["", "=" * 40, "Sent by trainotify"]
    body = "\n".join(lines)
    return subject, body


# The active formatter — swap this to change email format globally
_active_formatter: Callable = plain_text


def set_formatter(formatter: Callable) -> None:
    """
    Register a custom formatter function.

    Args:
        formatter: callable(metrics, call_count, total) -> (subject, body)
    """
    global _active_formatter
    _active_formatter = formatter
