"""
SMTP email sending via Gmail.

Credentials are read from (in order of priority):
  1. Arguments passed to configure()
  2. Environment variables: TRAINOTIFY_EMAIL, TRAINOTIFY_PASSWORD, TRAINOTIFY_RECIPIENT
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage

_config: dict = {}


def configure(
    sender_email: str | None = None,
    sender_password: str | None = None,
    recipient_email: str | list[str] | None = None,
) -> None:
    """
    Set Gmail credentials. Call this once before your training loop.

    Args:
        sender_email:    Gmail address used to send emails.
        sender_password: Gmail App Password (not your regular password).
                         Generate one at: myaccount.google.com/apppasswords
        recipient_email: Where to send updates. Accepts a single address or a
                         list of addresses. Defaults to sender_email.
    """
    global _config
    _config = {
        "sender_email": sender_email or os.getenv("TRAINOTIFY_EMAIL"),
        "sender_password": sender_password or os.getenv("TRAINOTIFY_PASSWORD"),
        "recipient_email": recipient_email or os.getenv("TRAINOTIFY_RECIPIENT"),
    }
    if not _config["recipient_email"]:
        _config["recipient_email"] = _config["sender_email"]


def _resolve_credentials() -> tuple[str, str, list[str]]:
    """Return (sender, password, recipients), raising if credentials are missing."""
    sender = _config.get("sender_email") or os.getenv("TRAINOTIFY_EMAIL")
    password = _config.get("sender_password") or os.getenv("TRAINOTIFY_PASSWORD")
    recipient = (
        _config.get("recipient_email")
        or os.getenv("TRAINOTIFY_RECIPIENT")
        or sender
    )
    if not sender or not password:
        raise RuntimeError(
            "trainotify: credentials not set. Call trainotify.configure() or set "
            "TRAINOTIFY_EMAIL and TRAINOTIFY_PASSWORD environment variables."
        )
    # Normalise to a list so the rest of the code always works the same way
    recipients = [recipient] if isinstance(recipient, str) else recipient
    return sender, password, recipients


def send(subject: str, body: str, image_path: str | None = None) -> None:
    """
    Send a plain-text email using Gmail SMTP, with an optional image attachment.

    Args:
        subject:    Email subject line.
        body:       Email body (plain text).
        image_path: Optional path to an image file to attach (png, jpg, etc.).

    Raises:
        RuntimeError: If credentials are not configured.
        FileNotFoundError: If image_path does not exist.
        smtplib.SMTPException: If sending fails.
    """
    sender, password, recipients = _resolve_credentials()

    msg = MIMEMultipart()
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    if image_path is not None:
        with open(image_path, "rb") as f:
            img = MIMEImage(f.read())
        img.add_header(
            "Content-Disposition",
            "attachment",
            filename=os.path.basename(image_path),
        )
        msg.attach(img)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, recipients, msg.as_string())
