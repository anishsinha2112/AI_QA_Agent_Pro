import os
import smtplib
from email.message import EmailMessage


def send_verification_email(to_email: str, verification_link: str) -> None:
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    if not smtp_host:
        raise RuntimeError("SMTP_HOST is not configured")

    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    smtp_from = os.getenv("SMTP_FROM_EMAIL", smtp_username or "no-reply@aiqaagentpro.com")
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in {"1", "true", "yes"}

    message = EmailMessage()
    message["Subject"] = "Verify your AI QA Agent Pro email"
    message["From"] = smtp_from
    message["To"] = to_email
    message.set_content(
        "Verify your AI QA Agent Pro email by opening this link:\n\n"
        f"{verification_link}\n\n"
        "This link expires in 24 hours. If you did not create this account, ignore this email."
    )
    message.add_alternative(
        """
        <html>
          <body style="font-family: Arial, sans-serif; color: #172554;">
            <h2>Verify your email</h2>
            <p>Confirm your email address to activate your AI QA Agent Pro account.</p>
            <p style="margin: 24px 0;">
              <a href="{verification_link}" style="background:#BE6C11;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:bold;">
                Verify Email
              </a>
            </p>
            <p>This link expires in 24 hours.</p>
            <p>If you did not create this account, you can safely ignore this email.</p>
          </body>
        </html>
        """.format(verification_link=verification_link),
        subtype="html",
    )

    if smtp_port == 465:
        with smtplib.SMTP_SSL(smtp_host, smtp_port) as smtp:
            if smtp_username:
                smtp.login(smtp_username, smtp_password)
            smtp.send_message(message)
        return

    with smtplib.SMTP(smtp_host, smtp_port) as smtp:
        if use_tls:
            smtp.starttls()
        if smtp_username:
            smtp.login(smtp_username, smtp_password)
        smtp.send_message(message)


def send_password_reset_email(to_email: str, reset_link: str) -> None:
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    if not smtp_host:
        raise RuntimeError("SMTP_HOST is not configured")

    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    smtp_from = os.getenv("SMTP_FROM_EMAIL", smtp_username or "no-reply@aiqaagentpro.com")
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in {"1", "true", "yes"}

    message = EmailMessage()
    message["Subject"] = "Reset your AI QA Agent Pro password"
    message["From"] = smtp_from
    message["To"] = to_email
    message.set_content(
        "Reset your AI QA Agent Pro password by opening this link:\n\n"
        f"{reset_link}\n\n"
        "This link expires in 30 minutes. If you did not request it, ignore this email."
    )
    message.add_alternative(
        """
        <html>
          <body style="font-family: Arial, sans-serif; color: #172554;">
            <h2>Reset your password</h2>
            <p>Use the button below to reset your AI QA Agent Pro password.</p>
            <p style="margin: 24px 0;">
              <a href="{reset_link}" style="background:#BE6C11;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:bold;">
                Reset Password
              </a>
            </p>
            <p>This link expires in 30 minutes.</p>
            <p>If you did not request a reset, you can safely ignore this email.</p>
          </body>
        </html>
        """.format(reset_link=reset_link),
        subtype="html",
    )

    if smtp_port == 465:
        with smtplib.SMTP_SSL(smtp_host, smtp_port) as smtp:
            if smtp_username:
                smtp.login(smtp_username, smtp_password)
            smtp.send_message(message)
        return

    with smtplib.SMTP(smtp_host, smtp_port) as smtp:
        if use_tls:
            smtp.starttls()
        if smtp_username:
            smtp.login(smtp_username, smtp_password)
        smtp.send_message(message)
