import asyncio
import smtplib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import UTC, datetime
from email.message import EmailMessage
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass(slots=True)
class DispatchedEmail:
    to_email: str
    subject: str
    body: str
    sent_at: datetime


class EmailSender(ABC):
    @abstractmethod
    async def send(self, to_email: str, subject: str, body: str) -> None:
        raise NotImplementedError


class SMTPEmailSender(EmailSender):
    async def send(self, to_email: str, subject: str, body: str) -> None:
        settings = get_settings()
        msg = EmailMessage()
        msg["From"] = settings.smtp_from_email
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)

        def _send_sync() -> None:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
                server.starttls()
                if settings.smtp_user and settings.smtp_password:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)

        await asyncio.to_thread(_send_sync)


class LocalOutboxEmailSender(EmailSender):
    """Usado em desenvolvimento e testes quando SMTP nao esta configurado."""

    outbox: list[DispatchedEmail] = []

    async def send(self, to_email: str, subject: str, body: str) -> None:
        settings = get_settings()
        record = DispatchedEmail(
            to_email=to_email,
            subject=subject,
            body=body,
            sent_at=datetime.now(UTC),
        )
        self.outbox.append(record)
        if not settings.is_testing:
            outbox_dir = Path(settings.storage_dir) / "dev_emails"
            outbox_dir.mkdir(parents=True, exist_ok=True)
            filename = f"{datetime.now(UTC).strftime('%Y%m%d_%H%M%S_%f')}_{to_email.replace('@', '_at_')}.txt"
            (outbox_dir / filename).write_text(
                f"To: {to_email}\nSubject: {subject}\n\n{body}\n",
                encoding="utf-8",
            )
            logger.info(
                "Email gravado na outbox local de desenvolvimento",
                extra={"path": str(outbox_dir / filename)},
            )


def get_email_sender() -> EmailSender:
    settings = get_settings()
    if settings.smtp_host and not settings.is_testing:
        return SMTPEmailSender()
    return LocalOutboxEmailSender()
