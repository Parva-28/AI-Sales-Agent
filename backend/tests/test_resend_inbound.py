"""
Resend's email.received webhook carries only metadata. The adapter must fetch
the body and headers before the reply is classified, or every reply reads as
empty and is handed to a person.
"""

import unittest
from unittest.mock import patch

import httpx

import test_billing_campaign_safety  # noqa: F401  first: points the app at a scratch database

from app.config import settings
from app.services.email import InboundEmail
from app.services.email.resend_provider import ResendProvider

WEBHOOK = {
    "type": "email.received",
    "created_at": "2026-09-25T05:56:53.000Z",
    "data": {"email_id": "recv_123", "from": "Prospect <p@acme.test>", "to": ["reply@x.resend.app"],
             "subject": "Re: About your requirement", "message_id": "<reply@acme.test>"},
}
RECEIVED = {
    "object": "email", "id": "recv_123", "text": "Yes, we may talk at 12:00 PM today",
    "html": "<p>Yes, we may talk at 12:00 PM today</p>",
    "headers": {"in-reply-to": "<first@resend.dev>", "references": "<first@resend.dev>",
                "auto-submitted": "no"},
}


def _client(handler):
    real = httpx.AsyncClient
    return patch("app.services.email.resend_provider.httpx.AsyncClient",
                 side_effect=lambda **kw: real(transport=httpx.MockTransport(handler), **kw))


class CompleteInboundTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        for name, value in (("resend_api_key", "re_test"), ("resend_from_email", "hi@acme.test")):
            patcher = patch.object(settings, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    async def test_the_body_and_threading_headers_are_fetched(self):
        seen = []

        def handler(request):
            seen.append(request)
            return httpx.Response(200, json=RECEIVED)

        provider = ResendProvider()
        message = provider.parse_inbound(WEBHOOK)
        self.assertEqual(message.body_text, "")
        with _client(handler):
            message = await provider.complete_inbound(message)

        self.assertEqual(str(seen[0].url), "https://api.resend.com/emails/receiving/recv_123")
        self.assertEqual(seen[0].headers["authorization"], "Bearer re_test")
        self.assertEqual(message.body_text, "Yes, we may talk at 12:00 PM today")
        self.assertEqual(message.in_reply_to, "<first@resend.dev>")
        self.assertEqual(message.references, ["<first@resend.dev>"])
        self.assertEqual(message.message_id, "<reply@acme.test>")
        self.assertEqual(message.headers["auto-submitted"], "no")

    async def test_a_body_already_present_is_not_fetched_again(self):
        def handler(request):
            raise AssertionError("no request expected")

        message = InboundEmail(from_email="p@acme.test", to_email="r@x.test", subject="Re:",
                               body_text="Call me tomorrow", provider_message_id="recv_123")
        with _client(handler):
            result = await ResendProvider().complete_inbound(message)
        self.assertEqual(result.body_text, "Call me tomorrow")

    async def test_a_failed_fetch_leaves_the_reply_as_it_arrived(self):
        provider = ResendProvider()
        message = provider.parse_inbound(WEBHOOK)
        with _client(lambda request: httpx.Response(500)):
            result = await provider.complete_inbound(message)
        self.assertEqual(result.body_text, "")
        self.assertEqual(result.provider_message_id, "recv_123")


if __name__ == "__main__":
    unittest.main()
