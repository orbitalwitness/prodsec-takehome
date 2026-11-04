#!/usr/bin/env python3
"""Plays the mail provider: signs an inbound email event and posts it to the local app."""

import argparse
import hashlib
import hmac
import json
import os
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument("--sender", required=True)
parser.add_argument("--recipient", default="assistant@mail.quilllane.example")
parser.add_argument("--subject", default="Query")
parser.add_argument("--body", required=True)
parser.add_argument("--dkim", default="pass")
parser.add_argument("--spf", default="pass")
parser.add_argument("--dmarc", default="pass")
args = parser.parse_args()

secret = os.environ.get("MAIL_WEBHOOK_SECRET", "local-mail-webhook-secret")
payload = json.dumps(vars(args)).encode()
request = urllib.request.Request(
    "http://localhost:8000/api/email/inbound",
    data=payload,
    headers={
        "Content-Type": "application/json",
        "X-Mail-Signature": hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest(),
    },
)
with urllib.request.urlopen(request) as response:
    print(response.status, response.read().decode())
