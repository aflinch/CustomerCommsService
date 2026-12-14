"""Provider protocol and result type shared by all adapters."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class SendResult:
    """Outcome of a single provider send attempt."""

    ok: bool
    provider: str
    message_id: str | None = None
    error: str | None = None


class Provider(Protocol):
    """Interface implemented by every delivery provider adapter."""

    name: str

    def send(self, *, to: str, subject: str | None, body: str) -> SendResult:
        ...
