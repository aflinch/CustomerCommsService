from __future__ import annotations

from app.providers.base import SendResult


class SmsProvider:
    """SMS adapter placeholder for Twilio (or similar)."""

    name = "sms"

    def send(self, *, to: str, subject: str | None, body: str) -> SendResult:
        raise NotImplementedError("Wire up Twilio in SmsProvider.send")
