import asyncio
import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import quote

from config import settings


def _url_with_token(base_url: str, token: str) -> str:
    separator = "&" if "?" in base_url else "?"
    return f"{base_url}{separator}token={quote(token, safe='')}"


def _send_email(to_email: str, subject: str, text: str, html: str) -> None:
    email = settings.email

    if not email.enabled:
        raise RuntimeError("SMTP is disabled")
    if not email.host:
        raise RuntimeError("SMTP host is not configured")

    from_email = email.from_email or email.username
    if not from_email:
        raise RuntimeError("SMTP from_email or username is not configured")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = f"{email.from_name} <{from_email}>"
    message["To"] = to_email
    message.set_content(text)
    message.add_alternative(html, subtype="html")

    context = ssl.create_default_context()
    smtp_class = smtplib.SMTP_SSL if email.use_ssl else smtplib.SMTP

    with smtp_class(email.host, email.port, timeout=15) as server:
        if email.use_tls and not email.use_ssl:
            server.starttls(context=context)
        if email.username:
            server.login(email.username, email.password)
        server.send_message(message)


async def send_verification_email(to_email: str, token: str) -> None:
    verification_url = _url_with_token(
        f"{settings.app.frontend_url.rstrip('/')}/verify-email", token
    )
    text = (
        "Подтвердите ваш email для регистрации в ChefKitty:\n"
        f"{verification_url}\n\n"
        "Если это были не вы, просто проигнорируйте письмо."
    )
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto">
      <h2>Подтверждение регистрации</h2>
      <p>Для подтверждения email нажмите кнопку ниже:</p>
      <p>
        <a href="{verification_url}"
           style="display:inline-block;padding:12px 20px;background:#2563eb;color:white;
                  text-decoration:none;border-radius:6px">
          Подтвердить email
        </a>
      </p>
      <p>Если кнопка не работает, откройте ссылку:</p>
      <p><a href="{verification_url}">{verification_url}</a></p>
    </div>
    """
    await asyncio.to_thread(
        _send_email,
        to_email,
        "ChefKitty — подтвердите регистрацию",
        text,
        html,
    )


async def send_password_reset_email(to_email: str, token: str) -> None:
    reset_url = _url_with_token(
        f"{settings.app.frontend_url.rstrip('/')}/reset-password", token
    )
    text = (
        "Для сброса пароля ChefKitty откройте ссылку:\n"
        f"{reset_url}\n\n"
        "Если это были не вы, просто проигнорируйте письмо."
    )
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto">
      <h2>Сброс пароля</h2>
      <p><a href="{reset_url}"
            style="display:inline-block;padding:12px 20px;background:#2563eb;color:white;
                  text-decoration:none;border-radius:6px">Установить новый пароль</a></p>
      <p>Ссылка: <a href="{reset_url}">{reset_url}</a></p>
    </div>
    """
    await asyncio.to_thread(
        _send_email,
        to_email,
        "ChefKitty — сброс пароля",
        text,
        html,
    )
