"""Email providers. One adapter is active at a time, chosen by configuration."""

from functools import lru_cache

from app.services.email.base import (DeliveryEvent, EmailError, EmailProvider, InboundEmail,
                                     OutboundEmail, SendResult, is_auto_response, strip_quoted_reply)
from app.services.email.resend_provider import ResendProvider

__all__ = ["DeliveryEvent", "EmailError", "EmailProvider", "InboundEmail", "OutboundEmail",
           "SendResult", "get_provider", "is_auto_response", "strip_quoted_reply"]


@lru_cache(maxsize=1)
def get_provider() -> EmailProvider:
    """The configured provider.

    Only Resend exists today. A second vendor, or a tenant sending through their
    own mailbox, becomes another adapter and a branch here — nothing in the
    recovery workflow needs to know which one answered.
    """
    return ResendProvider()
