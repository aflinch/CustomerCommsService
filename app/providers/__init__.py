from app.providers.base import Provider
from app.providers.console import ConsoleProvider
from app.providers.email import EmailProvider
from app.providers.push import PushProvider
from app.providers.sms import SmsProvider

_EXTERNAL_PROVIDERS: dict[str, type] = {
    "email": EmailProvider,
    "sms": SmsProvider,
    "push": PushProvider,
}


def get_provider(channel: str) -> Provider:
    """Return the configured provider for a channel.

    ``console`` mode (default) uses the mock provider; ``external`` mode wires
    the real adapters (SES/SendGrid, Twilio, etc.).
    """
    from app.config import get_settings

    settings = get_settings()
    if settings.provider_mode == "console":
        return ConsoleProvider(channel)

    provider_cls = _EXTERNAL_PROVIDERS.get(channel)
    if provider_cls is None:
        raise ValueError(f"Unsupported channel: {channel}")
    return provider_cls()
