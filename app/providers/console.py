from __future__ import annotations

import logging
import uuid

from app.providers.base import SendResult

logger = logging.getLogger(__name__)


class ConsoleProvider:
    """Mock provider that logs messages instead of calling an external API."""

    def __init__(self, channel: str) -> None:
        self.channel = channel
        self.name = f"console-{channel}"

    def send(self, *, to: str, subject: str | None, body: str) -> SendResult:
        message_id = f"console-{uuid.uuid4()}"
        logger.info(
            "[%s] to=%s subject=%s body=%s message_id=%s",
            self.channel,
            to,
            subject,
            body,
            message_id,
        )
        return SendResult(ok=True, provider=self.name, message_id=message_id)


def build_console_provider(channel: str) -> ConsoleProvider:
    """Construct a mock provider bound to a specific channel."""
    return ConsoleProvider(channel)
