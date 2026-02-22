"""
trainotify — Training progress notifications via email.

Quickstart:
    import trainotify

    trainotify.configure(
        sender_email="you@gmail.com",
        sender_password="your_app_password",
    )

    for epoch in range(100):
        loss = train()
        trainotify.notify(
            metrics={"epoch": epoch, "loss": loss},
            every=10,
            total=100,
        )
"""

from .notifier import notify, reset, send, session
from .mailer import configure
from .formatter import set_formatter

__all__ = ["configure", "notify", "reset", "send", "session", "set_formatter"]
__version__ = "0.1.0"
