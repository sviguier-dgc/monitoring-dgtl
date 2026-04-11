import logging
import os
import smtplib
from email.message import EmailMessage
from functools import lru_cache
from importlib import import_module
from pathlib import Path

import markdown
from justhtml import JustHTML

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _load_email_css() -> str:
    """Load reusable email CSS from a sidecar file."""
    css_path = Path(__file__).resolve().parent / "assets" / "email_styles.css"
    if not css_path.exists():
        return ""
    return css_path.read_text(encoding="utf-8")


def _apply_email_style(content_html: str) -> str:
    """Wrap HTML content with embedded CSS, then inline styles for email clients."""
    css = _load_email_css()
    if not css:
        return content_html

    # Keep a class-based fallback while inlining declarations for Gmail compatibility.
    html_document = (
        f'<html><head><style>{css}</style></head><body><div class="report-container">{content_html}</div></body></html>'
    )
    try:
        premailer = import_module("premailer")
        return premailer.Premailer(html_document, remove_classes=False).transform()
    except Exception:
        return html_document


def _markdown_to_safe_html(markdown_body: str) -> str:
    """Convert Markdown to sanitized HTML suitable for email."""
    html = markdown.markdown(markdown_body, extensions=["tables"])
    safe_html = JustHTML(html).to_html()
    return _apply_email_style(safe_html)


def _send_html_email(gmail_user: str, gmail_password: str, recipient: str, subject: str, safe_html: str) -> None:
    """Send one HTML email through Gmail SMTP."""
    msg = EmailMessage()
    msg.set_content("This email contains an HTML report. Please use an HTML-capable email client.")
    msg.add_alternative(safe_html, subtype="html")
    msg["Subject"] = subject
    msg["From"] = gmail_user
    msg["To"] = recipient

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(gmail_user, gmail_password)
        smtp.send_message(msg)


def send_markdown_email(recipient: str, subject: str, body: str):
    """
    Send an email using Gmail's SMTP server. This function requires the sender's email and an app password
    to be set as environment variables.

    Args:
        recipient (str): The email address of the recipient.
        subject (str): The subject of the email.
        body (str): The body content of the email in Markdown format.
    """
    logger.info(f"Attempting to send email to {recipient} with subject '{subject}'")

    recipient = recipient.strip()
    subject = subject.strip()
    body = body.strip()

    if not body:
        logger.error("SMTP Error: body is empty; refusing to send blank email.")
        return "SMTP Error: body is empty; refusing to send blank email."

    safe_html = _markdown_to_safe_html(body)

    if not recipient:
        logger.error("SMTP Error: recipient is required.")
        return "SMTP Error: recipient is required."
    if not subject:
        logger.error("SMTP Error: subject is required.")
        return "SMTP Error: subject is required."
    if not safe_html.strip():
        logger.error("SMTP Error: generated HTML body is empty; refusing to send blank email.")
        return "SMTP Error: generated HTML body is empty; refusing to send blank email."

    gmail_user = (os.getenv("GMAIL_USER") or "").strip()
    gmail_password = (os.getenv("GMAIL_PASSWORD") or "").strip()
    if not gmail_user or not gmail_password:
        logger.error("SMTP Error: missing GMAIL_USER or GMAIL_PASSWORD.")
        return "SMTP Error: missing GMAIL_USER or GMAIL_PASSWORD."

    try:
        _send_html_email(gmail_user, gmail_password, recipient, subject, safe_html)
        logger.info(f"Successfully sent email to {recipient}")
        return f"Successfully sent email to {recipient}"
    except Exception as e:
        logger.error(f"SMTP Error: {str(e)}", exc_info=True)
        return f"SMTP Error: {str(e)}"
