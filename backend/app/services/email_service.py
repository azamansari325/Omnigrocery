"""
app/services/email_service.py

Sends transactional emails (currently just password-reset codes) via
Gmail SMTP. Requires SMTP_USERNAME and SMTP_PASSWORD (a Gmail App
Password, not the regular account password) set in .env.
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from ..config import settings

logger = logging.getLogger(__name__)


def send_password_reset_email(to_email: str, code: str) -> bool:
    """Returns True if the email was sent successfully, False otherwise."""
    if not settings.SMTP_USERNAME or not settings.SMTP_PASSWORD:
        logger.error("SMTP credentials are not configured -- cannot send email.")
        return False

    message = MIMEMultipart("alternative")
    message["Subject"] = "Your OmniGrocery password reset code"
    message["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_USERNAME}>"
    message["To"] = to_email

    text_body = (
        f"Your OmniGrocery password reset code is: {code}\n\n"
        f"This code expires in 15 minutes. If you didn't request this, "
        f"you can safely ignore this email."
    )
    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 480px; margin: 0 auto;">
        <h2 style="color: #0B61C7;">OmniGrocery Password Reset</h2>
        <p>Use the code below to reset your password:</p>
        <div style="font-size: 32px; font-weight: bold; letter-spacing: 6px;
                    background: #f0f0f0; padding: 16px; text-align: center;
                    border-radius: 8px; margin: 16px 0;">
            {code}
        </div>
        <p style="color: #666;">This code expires in 15 minutes.</p>
        <p style="color: #999; font-size: 12px;">
            If you didn't request this, you can safely ignore this email.
        </p>
    </div>
    """

    message.attach(MIMEText(text_body, "plain"))
    message.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_USERNAME, to_email, message.as_string())
        return True
    except Exception as e:
        logger.error(f"Failed to send password reset email to {to_email}: {e}")
        return False