# BolMizan

BolMizan is a multilingual bookkeeping and suspicious-message assistant with a FastAPI chat API and optional WhatsApp, Facebook Messenger, and Instagram messaging integrations.

## Run locally

Python 3.10+ is recommended.

```bash
python -m venv .venv
# Activate the virtual environment, then:
pip install -r requirements.txt
cp .env.example .env  # Set values in your shell or deployment environment; the app does not load .env files itself.
uvicorn main:app --reload
```

The service exposes `GET /`, `GET /health/live`, `GET /health/ready`, `POST /api/chat`, and Meta's `GET/POST /webhook` endpoints. Interactive API documentation is available at `/docs` unless disabled by the deployment.

Example chat request:

```json
{"message":"I owe Amina 25 USD"}
```

## Required configuration

- `GEMINI_API_KEY`: enables chat and AI responses.
- `META_VERIFY_TOKEN`: private token used when subscribing Meta to the webhook.
- `META_APP_SECRET`: required to validate `X-Hub-Signature-256` on every incoming webhook POST. Webhook requests fail closed if this is missing.
- `WHATSAPP_TOKEN` and `WHATSAPP_PHONE_ID`: required for WhatsApp messages and media.
- `PAGE_ACCESS_TOKEN`: required for Facebook/Instagram replies.
- `META_GRAPH_API_VERSION`: configure a Graph API version currently supported by your Meta app. The sample value is illustrative and should be checked against Meta's current platform lifecycle.
- `CORS_ALLOWED_ORIGINS`: comma-separated exact origins for approved browser clients; no wildcard is enabled by default.
- `GEMINI_MODEL`: optional; defaults to `gemini-2.0-flash`.

Keep secrets in your hosting provider's secret/environment-variable manager. Do not commit credentials or expose them in frontend code. Configure webhook subscriptions and permissions in Meta's developer console.

## Operational notes

This repository provides a service foundation, not a complete financial ledger or a guarantee of production readiness. It does not persist bookkeeping records, provide tenant isolation, authenticate browser users, or include durable webhook queues, retries, rate limiting, billing, or audit logs. Add these before using it for sensitive or high-volume commercial workloads. AI responses are suggestions: users must verify amounts and records themselves. Scam analysis is not a guarantee of safety.

Webhook POST bodies are size-limited and signature-checked. Network calls have bounded timeouts, secrets are read from environment at request time, and health endpoints do not reveal secret values. Deploy behind HTTPS and a platform/API gateway that provides authentication, rate limiting, monitoring, and request tracing.

## Tests

Run the standard-library tests with:

```bash
python -m unittest discover -s tests -v
```
