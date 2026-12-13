from __future__ import annotations

from app.providers.base import SendResult


class PushProvider:
    """Push adapter placeholder for APNs / FCM."""

    name = "push"

    def send(self, *, to: str, subject: str | None, body: str) -> SendResult:
        raise NotImplementedError("Wire up APNs/FCM in PushProvider.send")
