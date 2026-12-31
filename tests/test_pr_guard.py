"""Offline tests for PR Guard AI webhooks, Marketplace billing, diff scanning, and GitHub App client."""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path

import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from pr_guard.analyzer import scan_unified_diff
from pr_guard.app import create_app
from pr_guard.billing import BillingStore
from pr_guard.config import Settings


def _generate_test_rsa_pem() -> str:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return pem.decode("utf-8")


def _sign(body: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def test_webhook_rejects_invalid_signature(tmp_path: Path) -> None:
    cfg = Settings(
        github_app_id="123",
        github_private_key=_generate_test_rsa_pem(),
        github_webhook_secret="top-secret",
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    client = TestClient(create_app(cfg))
    resp = client.post("/webhook", content=b"{}", headers={"X-GitHub-Event": "ping", "X-Hub-Signature-256": "sha256=bad"})
    assert resp.status_code == 401


def test_marketplace_purchase_lifecycle(tmp_path: Path) -> None:
    secret = "wh-secret"
    cfg = Settings(
        github_app_id="123",
        github_private_key=_generate_test_rsa_pem(),
        github_webhook_secret=secret,
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    client = TestClient(create_app(cfg))

    def send(action: str, plan_slug: str, unit_count: int = 1) -> dict:
        payload = json.dumps(
            {
                "action": action,
                "marketplace_purchase": {
                    "account": {"id": 42, "login": "acme-org"},
                    "plan": {"id": 7, "slug": plan_slug},
                    "unit_count": unit_count,
                    "billing_cycle": "monthly",
                },
            }
        ).encode("utf-8")
        r = client.post(
            "/webhook",
            content=payload,
            headers={"X-GitHub-Event": "marketplace_purchase", "X-Hub-Signature-256": _sign(payload, secret)},
        )
        assert r.status_code == 200
        return r.json()

    res = send("purchased", "pro-monthly")
    assert res["tier"] == "pro"
    assert res["monthly_limit"] == 500
    assert client.get("/api/plan/42").json()["ai_enabled"] is True

    res = send("changed", "team-per-seat", unit_count=3)
    assert res["tier"] == "team"
    assert res["monthly_limit"] == 3500

    res = send("cancelled", "team-per-seat")
    assert res["tier"] == "free"
    assert res["monthly_limit"] == 50
    assert client.get("/api/plan/42").json()["ai_enabled"] is False


def test_scan_unified_diff_catches_secret_and_bugs() -> None:
    fake_aws_key = "AKIA" + "1234567890ABCDEF"
    diff = "\n".join(
        [
            "diff --git a/app.py b/app.py",
            "+++ b/app.py",
            f'+API_KEY = "{fake_aws_key}"',
            "+def f(items=[]):",
            "+    return eval('1+1')",
        ]
    )
    findings = scan_unified_diff(diff)
    titles = {f.title for f in findings}
    assert "Possible AWS Access Key exposed in diff" in titles
    assert "Mutable Python default argument" in titles
    assert "Dynamic code execution" in titles
    assert any(f.severity == "critical" for f in findings)


def test_pull_request_end_to_end_with_ai_and_quota(tmp_path: Path) -> None:
    secret = "wh-secret"
    posted_comments: list[dict] = []
    posted_checks: list[dict] = []

    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/app/installations/99/access_tokens":
            return httpx.Response(201, json={"token": "inst-tok"})
        if request.url.path == "/repos/acme/demo/pulls/5":
            return httpx.Response(200, text="+++ b/main.py\n+subprocess.run(cmd, shell=True)\n")
        if request.url.path == "/repos/acme/demo/issues/5/comments":
            body = json.loads(request.content)
            posted_comments.append(body)
            return httpx.Response(201, json={"id": 1})
        if request.url.path == "/repos/acme/demo/check-runs":
            body = json.loads(request.content)
            posted_checks.append(body)
            return httpx.Response(201, json={"id": 2})
        return httpx.Response(404)

    def llm_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "- Avoid `shell=True` in `main.py`."}}]},
        )

    store = BillingStore(tmp_path / "db.sqlite")
    store.apply_marketplace_event(
        {
            "action": "purchased",
            "marketplace_purchase": {
                "account": {"id": 100, "login": "acme"},
                "plan": {"id": 2, "slug": "pro"},
                "unit_count": 1,
            },
        }
    )

    cfg = Settings(
        github_app_id="555",
        github_private_key=_generate_test_rsa_pem(),
        github_webhook_secret=secret,
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="test-llm-key",
        llm_base_url="https://llm.invalid/v1",
        llm_model="gpt-4o-mini",
    )
    app = create_app(
        cfg,
        billing_store=store,
        github_transport=httpx.MockTransport(gh_handler),
        llm_transport=httpx.MockTransport(llm_handler),
    )
    client = TestClient(app)

    pr_payload = json.dumps(
        {
            "action": "opened",
            "installation": {"id": 99},
            "repository": {"full_name": "acme/demo", "owner": {"id": 100, "login": "acme"}},
            "pull_request": {"number": 5, "head": {"sha": "abc123"}},
        }
    ).encode("utf-8")
    resp = client.post(
        "/webhook",
        content=pr_payload,
        headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": _sign(pr_payload, secret)},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["findings"] == 1
    assert data["ai_enabled"] is True
    assert len(posted_comments) == 1
    assert "Shell injection risk" in posted_comments[0]["body"]
    assert "Avoid `shell=True`" in posted_comments[0]["body"]
    assert len(posted_checks) == 1
    assert posted_checks[0]["conclusion"] == "success"


def test_critical_secret_sets_action_required_and_quota_blocks(tmp_path: Path) -> None:
    secret = "wh-secret"
    posted_checks: list[dict] = []
    fake_gh_token = "ghp_" + "A" * 36

    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/app/installations/11/access_tokens":
            return httpx.Response(201, json={"token": "inst-tok"})
        if request.url.path == "/repos/acme/demo/pulls/9":
            return httpx.Response(200, text=f"+++ b/cfg.py\n+TOKEN = '{fake_gh_token}'\n")
        if request.url.path == "/repos/acme/demo/issues/9/comments":
            return httpx.Response(201, json={"id": 1})
        if request.url.path == "/repos/acme/demo/check-runs":
            posted_checks.append(json.loads(request.content))
            return httpx.Response(201, json={"id": 2})
        return httpx.Response(404)

    store = BillingStore(tmp_path / "db.sqlite")
    cfg = Settings(
        github_app_id="555",
        github_private_key=_generate_test_rsa_pem(),
        github_webhook_secret=secret,
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    client = TestClient(create_app(cfg, billing_store=store, github_transport=httpx.MockTransport(gh_handler)))

    pr_payload = json.dumps(
        {
            "action": "opened",
            "installation": {"id": 11},
            "repository": {"full_name": "acme/demo", "owner": {"id": 77, "login": "free-user"}},
            "pull_request": {"number": 9, "head": {"sha": "deadbeef"}},
        }
    ).encode("utf-8")
    r = client.post(
        "/webhook",
        content=pr_payload,
        headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": _sign(pr_payload, secret)},
    )
    assert r.status_code == 200
    assert r.json()["conclusion"] == "action_required"
    assert posted_checks[0]["conclusion"] == "action_required"

    # Exhaust remaining 49 free quota slots cleanly and confirm 51st is blocked
    for _ in range(49):
        ok, _ = store.consume_quota(77, "free-user")
        assert ok is True
    r2 = client.post(
        "/webhook",
        content=pr_payload,
        headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": _sign(pr_payload, secret)},
    )
    assert r2.status_code == 200
    assert r2.json()["ok"] is False
    assert r2.json()["reason"] == "monthly_quota_exceeded"


def test_manifest_callback_persists_credentials_and_locks_overwrite(tmp_path: Path, monkeypatch) -> None:
    generated_pem = _generate_test_rsa_pem()
    creds_file = tmp_path / "app_credentials.json"

    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/app-manifests/demo-code-123/conversions":
            return httpx.Response(
                201,
                json={
                    "id": 987654,
                    "slug": "pr-guard-ai-by-arun-llc",
                    "pem": generated_pem,
                    "webhook_secret": "manifest-secret-xyz",
                    "html_url": "https://github.com/organizations/Arun-LLC/settings/apps/pr-guard-ai-by-arun-llc",
                    "owner": {"login": "Arun-LLC"},
                },
            )
        return httpx.Response(404)

    cfg = Settings(
        github_app_id="",
        github_private_key="",
        github_webhook_secret="initial-placeholder",
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
        app_credentials_path=str(creds_file),
        expected_app_owner="Arun-LLC",
    )
    client = TestClient(create_app(cfg, github_transport=httpx.MockTransport(gh_handler)))
    assert client.get("/health").json()["configured"] is False

    resp = client.get("/manifest/callback?code=demo-code-123")
    assert resp.status_code == 200
    assert "987654" in resp.text
    assert client.get("/health").json()["configured"] is True

    # New webhook secret works immediately without restart.
    ping_body = b'{"zen":"keep it simple"}'
    ping = client.post(
        "/webhook",
        content=ping_body,
        headers={"X-GitHub-Event": "ping", "X-Hub-Signature-256": _sign(ping_body, "manifest-secret-xyz")},
    )
    assert ping.status_code == 200
    assert ping.json()["ok"] is True

    # Second callback cannot overwrite existing credentials.
    resp2 = client.get("/manifest/callback?code=demo-code-123")
    assert resp2.status_code == 409

    # Restarting from env loads saved credentials automatically even if GITHUB_APP_ID is blank.
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "db.sqlite"))
    monkeypatch.setenv("APP_CREDENTIALS_PATH", str(creds_file))
    monkeypatch.setenv("GITHUB_APP_ID", "")
    monkeypatch.setenv("GITHUB_PRIVATE_KEY", "")
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", "initial-placeholder")
    reloaded = Settings.from_env()
    assert reloaded.github_app_id == "987654"
    assert reloaded.github_private_key == generated_pem
    assert reloaded.github_webhook_secret == "manifest-secret-xyz"


def test_manifest_callback_rejects_unexpected_owner(tmp_path: Path) -> None:
    def gh_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            201,
            json={
                "id": 111,
                "slug": "other-app",
                "pem": _generate_test_rsa_pem(),
                "webhook_secret": "sec",
                "owner": {"login": "attacker-org"},
            },
        )

    cfg = Settings(
        github_app_id="",
        github_private_key="",
        github_webhook_secret="",
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
        app_credentials_path=str(tmp_path / "creds.json"),
        expected_app_owner="Arun-LLC",
    )
    client = TestClient(create_app(cfg, github_transport=httpx.MockTransport(gh_handler)))
    resp = client.get("/manifest/callback?code=abc")
    assert resp.status_code == 403
    assert not (tmp_path / "creds.json").exists()


def test_root_landing_page(tmp_path: Path) -> None:
    cfg = Settings(
        github_app_id="123",
        github_private_key=_generate_test_rsa_pem(),
        github_webhook_secret="sec",
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    client = TestClient(create_app(cfg))
    for path in ("/", "/index.html"):
        resp = client.get(path)
        assert resp.status_code == 200
        assert "PR Guard AI" in resp.text
        assert "Connected &amp; Running" in resp.text
        assert "backdrop-filter: blur(" in resp.text


def test_all_glass_pages_render(tmp_path: Path) -> None:
    cfg = Settings(
        github_app_id="",
        github_private_key="",
        github_webhook_secret="sec",
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    client = TestClient(create_app(cfg))
    expected_snippets = {
        "/setup": "Create GitHub App in Arun-LLC",
        "/setup.html": "https://mcp.arunkhatua.me",
        "/support": "khatua462@gmail.com",
        "/support.html": "installBanner",
        "/privacy": "Privacy Policy",
        "/privacy.html": "Privacy Policy",
        "/terms": "Terms of Service",
        "/terms.html": "Terms of Service",
    }
    for path, snippet in expected_snippets.items():
        resp = client.get(path)
        assert resp.status_code == 200, path
        assert snippet in resp.text, path
        assert "glass-card" in resp.text, path



