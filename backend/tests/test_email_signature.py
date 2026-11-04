from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path

from quilllane.config import settings
from quilllane.services.email import verify_signature

FIXTURE = Path(__file__).parent / "fixtures" / "mail_provider_event.json"


def test_signature_matches_only_the_signed_body() -> None:
    body = json.dumps(json.loads(FIXTURE.read_text())["event"]).encode()
    good = hmac.new(settings.mail_webhook_secret.encode(), body, hashlib.sha256).hexdigest()

    assert verify_signature(body, good)
    assert not verify_signature(body + b" ", good)
