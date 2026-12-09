from email.message import EmailMessage
from unittest.mock import Mock

import pytest

import authentication.email as email_service
from config import settings


def test_url_with_token_appends_and_encodes_token() -> None:
    assert (
        email_service._url_with_token(
            "https://example.test/verify",
            "token/value +",
        )
        == "https://example.test/verify?token=token%2Fvalue%20%2B"
    )
    assert (
        email_service._url_with_token(
            "https://example.test/verify?next=login",
            "abc",
        )
        == "https://example.test/verify?next=login&token=abc"
    )


@pytest.mark.asyncio
async def test_verification_and_password_reset_emails_build_expected_messages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    send_email = Mock()
    monkeypatch.setattr(email_service, "_send_email", send_email)
    monkeypatch.setattr(
        settings.email,
        "verification_url",
        "https://example.test/verify",
    )
    monkeypatch.setattr(
        settings.email,
        "reset_password_url",
        "https://example.test/reset",
    )

    await email_service.send_verification_email("user@example.test", "verify-token")
    await email_service.send_password_reset_email("user@example.test", "reset-token")

    assert send_email.call_count == 2
    verification_call = send_email.call_args_list[0].args
    reset_call = send_email.call_args_list[1].args
    assert verification_call[0] == "user@example.test"
    assert "https://example.test/verify?token=verify-token" in verification_call[2]
    assert reset_call[0] == "user@example.test"
    assert "https://example.test/reset?token=reset-token" in reset_call[2]


@pytest.mark.parametrize(
    ("enabled", "host", "from_email", "username", "expected_error"),
    [
        (False, "", "", "", "SMTP is disabled"),
        (True, "", "sender@example.test", "", "SMTP host is not configured"),
        (
            True,
            "smtp.example.test",
            "",
            "",
            "SMTP from_email or username is not configured",
        ),
    ],
)
def test_send_email_reports_missing_configuration(
    monkeypatch: pytest.MonkeyPatch,
    enabled: bool,
    host: str,
    from_email: str,
    username: str,
    expected_error: str,
) -> None:
    monkeypatch.setattr(settings.email, "enabled", enabled)
    monkeypatch.setattr(settings.email, "host", host)
    monkeypatch.setattr(settings.email, "from_email", from_email)
    monkeypatch.setattr(settings.email, "username", username)

    with pytest.raises(RuntimeError, match=expected_error):
        email_service._send_email(
            "user@example.test",
            "Subject",
            "Text",
            "<p>HTML</p>",
        )


@pytest.mark.parametrize(
    ("use_ssl", "use_tls", "username", "expected_transport"),
    [
        (False, True, "sender@example.test", "starttls"),
        (True, False, "", "ssl"),
    ],
)
def test_send_email_uses_configured_smtp_transport(
    monkeypatch: pytest.MonkeyPatch,
    use_ssl: bool,
    use_tls: bool,
    username: str,
    expected_transport: str,
) -> None:
    class FakeSMTP:
        def __init__(self) -> None:
            self.started_tls = False
            self.login_args: tuple[str, str] | None = None
            self.message: EmailMessage | None = None

        def __enter__(self) -> "FakeSMTP":
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def starttls(self, *, context: object) -> None:
            self.started_tls = True

        def login(self, username: str, password: str) -> None:
            self.login_args = (username, password)

        def send_message(self, message: EmailMessage) -> None:
            self.message = message

    server = FakeSMTP()
    smtp_calls: list[tuple[tuple[object, ...], dict[str, object]]] = []

    def smtp_factory(*args: object, **kwargs: object) -> FakeSMTP:
        smtp_calls.append((args, kwargs))
        return server

    monkeypatch.setattr(settings.email, "enabled", True)
    monkeypatch.setattr(settings.email, "host", "smtp.example.test")
    monkeypatch.setattr(settings.email, "port", 2525)
    monkeypatch.setattr(settings.email, "from_email", "sender@example.test")
    monkeypatch.setattr(settings.email, "from_name", "Test sender")
    monkeypatch.setattr(settings.email, "username", username)
    monkeypatch.setattr(settings.email, "password", "test-password")
    monkeypatch.setattr(settings.email, "use_ssl", use_ssl)
    monkeypatch.setattr(settings.email, "use_tls", use_tls)
    monkeypatch.setattr(email_service.smtplib, "SMTP", smtp_factory)
    monkeypatch.setattr(email_service.smtplib, "SMTP_SSL", smtp_factory)
    monkeypatch.setattr(email_service.ssl, "create_default_context", lambda: object())

    email_service._send_email(
        "recipient@example.test",
        "Subject",
        "Plain text",
        "<p>HTML body</p>",
    )

    assert smtp_calls == [
        (
            ("smtp.example.test", 2525),
            {"timeout": 15},
        )
    ]
    assert server.started_tls is (expected_transport == "starttls")
    assert server.login_args == ((username, "test-password") if username else None)
    assert server.message is not None
    assert server.message["To"] == "recipient@example.test"
    assert server.message["From"] == "Test sender <sender@example.test>"
