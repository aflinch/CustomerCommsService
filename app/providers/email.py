from __future__ import annotations

from app.providers.base import SendResult


class EmailProvider:
    """Email adapter.

    Placeholder for a real integration (AWS SES / SendGrid). Fill in ``send``
    with the provider SDK call and map failures onto ``SendResult``.
    """

    name = "email"

    def send(self, *, to: str, subject: str | None, body: str) -> SendResult:
        raise NotImplementedError("Wire up SES/SendGrid in EmailProvider.send")
