# PR Guard AI — GitHub Marketplace App

Automated pull-request secret scanner, bug detector, and optional AI diff reviewer built for **Arun LLC** (`https://arun-llc.github.io/`).

## Features
- **Webhook security:** Constant-time HMAC-SHA256 verification (`X-Hub-Signature-256`).
- **GitHub Marketplace billing:** Handles `marketplace_purchase` events (`purchased`, `changed`, `pending_change`, `cancelled`, `pending_change_cancelled`) with per-plan monthly quotas (`free`: 50, `pro`: 500, `team`: 2,500+ seat-scaled) stored in SQLite.
- **Static + AI review:** Catches exposed API keys/tokens and common Python/shell/deserialization bugs on every PR diff, with optional OpenAI-compatible AI diff summarization on `pro`/`team` tiers.
- **GitHub Check Runs + PR comments:** Reports findings via both PR comments and Check Run status.

## Local test

```bash
pip install -e ".[dev]"
ruff check .
pytest -v
```

## Deploy & List on GitHub Marketplace

1. Deploy this service (e.g. Render via `render.yaml`, Fly.io, or Docker) to get an HTTPS URL.
2. Register the GitHub App in `Arun-LLC` using the 1-click manifest page: https://arun-llc.github.io/setup.html
3. Set `GITHUB_APP_ID`, `GITHUB_PRIVATE_KEY`, and `GITHUB_WEBHOOK_SECRET` (plus optional `LLM_API_KEY`) on your deployed service.
4. In `Arun-LLC` Organization Settings, complete Publisher Verification & 2FA, attach Marketplace pricing plans, and submit for GitHub review.
