"""
Tell the SMS gateway phone where to send the texts it receives.

STOP replies to booking texts reach the platform only this way: in SMSGate
Cloud mode the phone itself POSTs an `sms:received` webhook to the registered
URL. Run this once per environment (re-running replaces the registration), with
the same SMSGATE_* settings and PUBLIC_BASE_URL the API uses. It talks to
SMSGate only; no database is touched.

    cd backend
    .venv/Scripts/python scripts/register_sms_webhook.py            # register
    .venv/Scripts/python scripts/register_sms_webhook.py --list     # show what is registered
    .venv/Scripts/python scripts/register_sms_webhook.py --delete   # remove ours

Then copy the signing key from the app (Settings -> Webhooks -> Signing Key)
into SMSGATE_WEBHOOK_SIGNING_KEY on the API, or every webhook is refused.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings  # noqa: E402
from app.services import sms_gateway  # noqa: E402

PATH = "/api/v1/webhooks/sms/received"


async def main(args: argparse.Namespace) -> int:
    if not settings.sms_configured:
        print("FAIL: SMSGATE_ENABLED, SMSGATE_USERNAME and SMSGATE_PASSWORD must be set.")
        return 1
    if not settings.smsgate_device_id:
        print("FAIL: SMSGATE_DEVICE_ID must name the tested gateway phone.")
        return 1
    try:
        if args.list:
            for hook in await sms_gateway.list_webhooks():
                print(f"{hook.get('id')}  {hook.get('event')}  device={hook.get('deviceId') or 'any'}  {hook.get('url')}")
            return 0
        if args.delete:
            await sms_gateway.delete_webhook()
            print(f"OK: removed webhook {sms_gateway.WEBHOOK_ID}")
            return 0
        url = args.url or settings.public_base_url.rstrip("/") + PATH
        if not url.startswith("https://"):
            print(f"FAIL: the phone only delivers to HTTPS; got {url}")
            return 1
        await sms_gateway.register_received_webhook(url)
        print(f"OK: sms:received from device {settings.smsgate_device_id} -> {url}")
        if not settings.smsgate_webhook_signing_key:
            print("NEXT: set SMSGATE_WEBHOOK_SIGNING_KEY on the API to the app's Settings -> Webhooks -> Signing Key.")
        return 0
    except sms_gateway.SmsGatewayError as exc:
        print(f"FAIL: {exc}")
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", action="store_true", help="list registered webhooks")
    parser.add_argument("--delete", action="store_true", help="remove this platform's webhook")
    parser.add_argument("--url", help=f"deliver to this URL instead of PUBLIC_BASE_URL{PATH}")
    sys.exit(asyncio.run(main(parser.parse_args())))
