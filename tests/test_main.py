import hashlib
import hmac
import json
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_endpoints_do_not_require_ai_key_for_liveness(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(self.client.get("/health/live").status_code, 200)
            self.assertEqual(self.client.get("/health/ready").status_code, 503)

    def test_chat_rejects_blank_message(self):
        response = self.client.post("/api/chat", json={"message": "   "})
        self.assertEqual(response.status_code, 422)

    def test_webhook_rejects_missing_signature(self):
        with patch.dict(os.environ, {"META_APP_SECRET": "test-secret"}, clear=True):
            response = self.client.post("/webhook", json={"object": "page"})
        self.assertEqual(response.status_code, 403)

    def test_webhook_accepts_valid_signature(self):
        secret = "test-secret"
        body = json.dumps({"object": "unknown"}).encode()
        signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        with patch.dict(os.environ, {"META_APP_SECRET": secret}, clear=True):
            response = self.client.post(
                "/webhook",
                content=body,
                headers={"content-type": "application/json", "x-hub-signature-256": signature},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_webhook_fails_closed_without_app_secret(self):
        body = b'{"object":"unknown"}'
        with patch.dict(os.environ, {}, clear=True):
            response = self.client.post("/webhook", content=body)
        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()
