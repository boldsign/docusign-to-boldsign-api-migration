"""Checks WebhookUtility from the boldsign Python SDK against the scheme in
BoldSign/references/webhooks.md: HMAC-SHA256(secret, t + "." + body), 300 s tolerance.

    pip install -r tests/snippets/python/requirements.txt
    python3 -m unittest tests/webhooks/test_webhook_python.py -v
"""
import hashlib
import hmac
import json
import time
import unittest

from boldsign.webhook_utility import WebhookUtility

SECRET = "test-secret"
BODY = json.dumps({"event": {"eventType": "Completed"}, "data": {"object": "document", "documentId": "D1"}})


def sign(t, body=BODY, secret=SECRET, with_timestamp=True):
    data = f"{t}.{body}" if with_timestamp else body
    return hmac.new(secret.encode(), data.encode(), hashlib.sha256).hexdigest()


class WebhookSignature(unittest.TestCase):
    def accepted(self, header):
        try:
            WebhookUtility.validate_signature(BODY, header, SECRET)
            return True
        except Exception:
            return False

    def test_valid_signature(self):
        t = int(time.time())
        self.assertTrue(self.accepted(f"t={t}, s0={sign(t)}"))

    def test_valid_s1_during_rotation(self):
        t = int(time.time())
        self.assertTrue(self.accepted(f"t={t}, s0={'0' * 64}, s1={sign(t)}"))

    def test_wrong_secret(self):
        t = int(time.time())
        self.assertFalse(self.accepted(f"t={t}, s0={sign(t, secret='other')}"))

    def test_body_hmac_without_timestamp(self):
        t = int(time.time())
        self.assertFalse(self.accepted(f"t={t}, s0={sign(t, with_timestamp=False)}"))

    def test_tampered_body(self):
        t = int(time.time())
        header = f"t={t}, s0={sign(t)}"
        with self.assertRaises(Exception):
            WebhookUtility.validate_signature(BODY.replace("D1", "D2"), header, SECRET)

    def test_expired_signature(self):
        t = int(time.time()) - 3600
        self.assertFalse(self.accepted(f"t={t}, s0={sign(t)}"))

    def test_parse_event(self):
        event = WebhookUtility.parse_event(BODY)
        self.assertEqual(event.event.event_type, "Completed")


if __name__ == "__main__":
    unittest.main()
