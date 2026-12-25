"""Send one test email with the same SMTP settings as the app.

Usage:
    python -m app.send_test_email you@example.com

If SMTP is not configured, the app uses DEV MODE and prints the email
to the console instead of sending it.
"""

import logging
import smtplib
import sys

from app.core.config import settings
from app.services.invoice_service import send_email

logger = logging.getLogger("academia_iq")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")

SUBJECT = "AcademiaIQ SMTP test"


def main(argv) -> int:
    if len(argv) != 2 or "@" not in argv[1].strip():
        print("Usage: python -m app.send_test_email you@example.com")
        return 2

    to_email = argv[1].strip()
    body = (
        "This is a test email from AcademiaIQ.\n\n"
        f"SMTP host: {settings.SMTP_HOST.strip() or '(not set)'}\n"
        f"SMTP port: {settings.SMTP_PORT}\n"
        f"From: {settings.smtp_from_address or '(not set)'}\n"
    )

    try:
        send_email(to_email, SUBJECT, body)
    except smtplib.SMTPAuthenticationError as exc:
        print(f"SMTP login failed: {exc}")
        return 1
    except Exception as exc:
        print(f"Could not send the test email: {type(exc).__name__}: {exc}")
        return 1

    if settings.smtp_configured:
        print(f"Test email sent to {to_email}.")
    else:
        print("DEV MODE: SMTP is not configured. The email was printed above and was not sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
