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

from pr_guard.analyzer import (
    REPORT_MARKER,
    PrGuardConfig,
    ReviewReport,
    build_check_annotations,
    build_inline_comments,
    build_mermaid_diagram,
    detect_pr_signals,
    format_review_markdown,
    scan_unified_diff,
    scan_unified_diff_with_stats,
)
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
            if request.method == "GET":
                return httpx.Response(200, json=[])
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
        assert "Live on mcp.arunkhatua.me" in resp.text
        assert 'id="playground"' in resp.text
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
        "/docs": ".prguard.yml",
        "/docs.html": "Commit suggestion",
        "/setup": "Create GitHub App in Arun-LLC",
        "/setup.html": "https://mcp.arunkhatua.me",
        "/support": "support@arunkhatua.me",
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


def test_hunk_lines_autofix_suggestions_and_expanded_rules() -> None:
    stripe_key = "sk_live_" + "51NxAlphaBetaKey1234567890"
    diff = "\n".join(
        [
            "diff --git a/app.py b/app.py",
            "+++ b/app.py",
            "@@ -10,2 +42,7 @@ def run():",
            " x = 1",
            "+subprocess.run(cmd, shell=True)",
            "+cfg = yaml.load(raw_text)",
            "+requests.get('https://example.com', verify=False)",
            "+except:",
            f'+STRIPE = "{stripe_key}"',
            "diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml",
            "+++ b/.github/workflows/ci.yml",
            "@@ -1,1 +5,2 @@",
            "+        run: echo ${{ github.event.pull_request.title }}",
        ]
    )
    findings, stats = scan_unified_diff_with_stats(diff)
    assert stats.files_changed == 2
    assert stats.additions == 6

    by_title = {f.title: f for f in findings}
    assert by_title["Shell injection risk"].line == 43
    assert by_title["Shell injection risk"].suggestion == "subprocess.run(cmd, shell=False)"
    assert by_title["Unsafe YAML deserialization"].line == 44
    assert by_title["Unsafe YAML deserialization"].suggestion == "cfg = yaml.safe_load(raw_text)"
    assert by_title["TLS verification disabled"].suggestion == "requests.get('https://example.com', verify=True)"
    assert by_title["HTTP call without timeout"].line == 45
    assert by_title["Bare except clause"].suggestion == "except Exception:"
    assert "Possible Stripe Live Key exposed in diff" in by_title
    assert by_title["GitHub Actions script injection risk"].file == ".github/workflows/ci.yml"
    assert by_title["GitHub Actions script injection risk"].line == 5

    inline = build_inline_comments(findings)
    assert any("```suggestion\nsubprocess.run(cmd, shell=False)\n```" in c["body"] for c in inline)
    annotations = build_check_annotations(findings)
    assert any(a["path"] == "app.py" and a["start_line"] == 43 for a in annotations)


def test_prguard_yml_ignore_and_disable_rules() -> None:
    cfg = PrGuardConfig.from_yaml(
        "ignore_paths:\n"
        "  - 'tests/**'\n"
        "disable_rules:\n"
        "  - 'Bare except clause'\n"
    )
    diff = (
        "diff --git a/tests/helper.py b/tests/helper.py\n"
        "+++ b/tests/helper.py\n"
        "@@ -1,0 +1,1 @@\n"
        "+eval('1+1')\n"
        "diff --git a/src/worker.py b/src/worker.py\n"
        "+++ b/src/worker.py\n"
        "@@ -1,0 +1,2 @@\n"
        "+except:\n"
        "+yaml.load(data)\n"
    )
    findings, _ = scan_unified_diff_with_stats(diff, config=cfg)
    titles = [(f.file, f.title) for f in findings]
    assert ("tests/helper.py", "Dynamic code execution") not in titles
    assert ("src/worker.py", "Bare except clause") not in titles
    assert ("src/worker.py", "Unsafe YAML deserialization") in titles


def test_inline_pr_review_check_annotations_and_issue_comment_trigger(tmp_path: Path) -> None:
    secret = "wh-secret"
    posted_reviews: list[dict] = []
    posted_checks: list[dict] = []

    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/app/installations/21/access_tokens":
            return httpx.Response(201, json={"token": "inst-tok"})
        if request.url.path == "/repos/acme/api/pulls/7":
            return httpx.Response(
                200,
                text=(
                    "diff --git a/service.py b/service.py\n"
                    "+++ b/service.py\n"
                    "@@ -1,0 +12,1 @@\n"
                    "+data = yaml.load(raw)\n"
                ),
            )
        if request.url.path == "/repos/acme/api/contents/.prguard.yml":
            return httpx.Response(200, text="enable_ai: false\n")
        if request.url.path == "/repos/acme/api/issues/7/comments":
            return httpx.Response(201, json={"id": 1})
        if request.url.path == "/repos/acme/api/pulls/7/reviews":
            posted_reviews.append(json.loads(request.content))
            return httpx.Response(201, json={"id": 10})
        if request.url.path == "/repos/acme/api/check-runs":
            posted_checks.append(json.loads(request.content))
            return httpx.Response(201, json={"id": 20})
        return httpx.Response(404)

    cfg = Settings(
        github_app_id="555",
        github_private_key=_generate_test_rsa_pem(),
        github_webhook_secret=secret,
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    client = TestClient(create_app(cfg, github_transport=httpx.MockTransport(gh_handler)))

    pr_payload = json.dumps(
        {
            "action": "opened",
            "installation": {"id": 21},
            "repository": {"full_name": "acme/api", "owner": {"id": 300, "login": "acme"}},
            "pull_request": {"number": 7, "head": {"sha": "sha777"}},
        }
    ).encode("utf-8")
    r = client.post(
        "/webhook",
        content=pr_payload,
        headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": _sign(pr_payload, secret)},
    )
    assert r.status_code == 200
    assert r.json()["inline_comments"] == 1
    assert len(posted_reviews) == 1
    assert "yaml.safe_load(raw)" in posted_reviews[0]["comments"][0]["body"]
    assert len(posted_checks[0]["output"]["annotations"]) == 1
    assert posted_checks[0]["output"]["annotations"][0]["start_line"] == 12

    comment_payload = json.dumps(
        {
            "action": "created",
            "installation": {"id": 21},
            "repository": {"full_name": "acme/api", "owner": {"id": 300, "login": "acme"}},
            "issue": {"number": 7, "pull_request": {"url": "https://api.github.com/repos/acme/api/pulls/7"}},
            "comment": {"body": "@pr-guard please /review this"},
        }
    ).encode("utf-8")
    r2 = client.post(
        "/webhook",
        content=comment_payload,
        headers={"X-GitHub-Event": "issue_comment", "X-Hub-Signature-256": _sign(comment_payload, secret)},
    )
    assert r2.status_code == 200
    assert r2.json()["event"] == "issue_comment"
    assert r2.json()["findings"] == 1


def test_demo_scan_endpoint_and_size_guard(tmp_path: Path) -> None:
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
    resp = client.post("/api/demo-scan", json={"diff": "cfg = yaml.load(raw)\nsubprocess.run(cmd, shell=True)"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["conclusion"] == "success"
    titles = {f["title"] for f in data["findings"]}
    assert "Unsafe YAML deserialization" in titles
    assert "Shell injection risk" in titles

    too_big = client.post("/api/demo-scan", json={"diff": "a" * 20000})
    assert too_big.status_code == 422

    poly_resp = client.post(
        "/api/demo-scan",
        json={
            "diff": (
                "diff --git a/Dockerfile b/Dockerfile\n"
                "+++ b/Dockerfile\n"
                "@@ -1,0 +1,2 @@\n"
                "+USER root\n"
                "+RUN curl -sSL http://get.example.com/install.sh | sh\n"
            )
        },
    )
    assert poly_resp.status_code == 200
    poly_data = poly_resp.json()
    assert poly_data["signals"]["size_label"] == "XS"
    assert len(poly_data["findings"]) >= 3


def test_polyglot_rules_signals_and_mermaid() -> None:
    padding_lines = "\n".join(f"+val_{i} = {i}" for i in range(12))
    diff = (
        "diff --git a/web/exec.js b/web/exec.js\n"
        "+++ b/web/exec.js\n"
        "@@ -1,0 +5,15 @@\n"
        '+const endpoint = "http://payments.internal/hook";\n'
        '+child_process.exec("ls " + dir);\n'
        "+const fn = new Function('a', body);\n"
        f"{padding_lines}\n"
        "diff --git a/cmd/run.go b/cmd/run.go\n"
        "+++ b/cmd/run.go\n"
        "@@ -1,0 +8,2 @@\n"
        '+cmd := exec.Command("sh", "-c", userInput)\n'
        '+token := "SG.' + "A" * 22 + "." + "B" * 43 + '"\n'
    )
    findings, stats = scan_unified_diff_with_stats(diff)
    assert any(f.severity == "critical" for f in findings)
    assert any(f.suggestion and "https://" in f.suggestion for f in findings)
    assert len(findings) >= 5

    signals = detect_pr_signals(stats)
    assert signals.size_label == "XS"
    assert signals.missing_tests is True

    report = ReviewReport(
        findings=findings,
        ai_summary=None,
        conclusion="action_required",
        stats=stats,
        signals=signals,
    )
    diagram = build_mermaid_diagram(report)
    assert "flowchart LR" in diagram
    markdown = format_review_markdown(report, "free", 1, 50)
    assert REPORT_MARKER in markdown
    assert "mermaid" in markdown


def test_comment_upsert_commands_and_check_rerun(tmp_path: Path) -> None:
    secret = "wh-secret"
    patched_comments: list[dict] = []
    posted_comments: list[dict] = []
    existing_body = f"{REPORT_MARKER}\nold report"

    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/app/installations/31/access_tokens":
            return httpx.Response(201, json={"token": "inst-tok"})
        if request.url.path == "/repos/acme/app/pulls/9":
            return httpx.Response(
                200,
                text=(
                    "diff --git a/app.py b/app.py\n"
                    "+++ b/app.py\n"
                    "@@ -1,0 +4,1 @@\n"
                    "+os.system(user_cmd)\n"
                ),
            )
        if request.url.path == "/repos/acme/app/contents/.prguard.yml":
            return httpx.Response(404)
        if request.url.path == "/repos/acme/app/issues/9/comments":
            if request.method == "GET":
                return httpx.Response(200, json=[{"id": 99, "body": existing_body}])
            posted_comments.append(json.loads(request.content))
            return httpx.Response(201, json={"id": 100})
        if request.url.path == "/repos/acme/app/issues/comments/99" and request.method == "PATCH":
            patched_comments.append(json.loads(request.content))
            return httpx.Response(200, json={"id": 99})
        if request.url.path == "/repos/acme/app/pulls/9/reviews":
            return httpx.Response(201, json={"id": 10})
        if request.url.path == "/repos/acme/app/check-runs":
            return httpx.Response(201, json={"id": 20})
        return httpx.Response(404)

    cfg = Settings(
        github_app_id="555",
        github_private_key=_generate_test_rsa_pem(),
        github_webhook_secret=secret,
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    client = TestClient(create_app(cfg, github_transport=httpx.MockTransport(gh_handler)))

    for cmd in ("/security", "/summary"):
        body = json.dumps(
            {
                "action": "created",
                "installation": {"id": 31},
                "repository": {"full_name": "acme/app", "owner": {"id": 400, "login": "acme"}},
                "issue": {"number": 9, "pull_request": {"url": "https://api.github.com/repos/acme/app/pulls/9"}},
                "comment": {"body": cmd},
            }
        ).encode("utf-8")
        resp = client.post(
            "/webhook",
            content=body,
            headers={"X-GitHub-Event": "issue_comment", "X-Hub-Signature-256": _sign(body, secret)},
        )
        assert resp.status_code == 200
        assert resp.json()["mode"] == cmd.lstrip("/")

    assert len(posted_comments) == 2
    assert "Focused Security Audit" in posted_comments[0]["body"]
    assert "Walkthrough & Blast Radius" in posted_comments[1]["body"]

    help_body = json.dumps(
        {
            "action": "created",
            "installation": {"id": 31},
            "repository": {"full_name": "acme/app", "owner": {"id": 400, "login": "acme"}},
            "issue": {"number": 9, "pull_request": {"url": "https://api.github.com/repos/acme/app/pulls/9"}},
            "comment": {"body": "/help"},
        }
    ).encode("utf-8")
    r_help = client.post(
        "/webhook",
        content=help_body,
        headers={"X-GitHub-Event": "issue_comment", "X-Hub-Signature-256": _sign(help_body, secret)},
    )
    assert r_help.status_code == 200
    assert r_help.json()["mode"] == "help"
    assert len(posted_comments) == 3

    rerun_body = json.dumps(
        {
            "action": "rerequested",
            "installation": {"id": 31},
            "repository": {"full_name": "acme/app", "owner": {"id": 400, "login": "acme"}},
            "check_run": {"head_sha": "sha999", "pull_requests": [{"number": 9, "head": {"sha": "sha999"}}]},
        }
    ).encode("utf-8")
    r_rerun = client.post(
        "/webhook",
        content=rerun_body,
        headers={"X-GitHub-Event": "check_run", "X-Hub-Signature-256": _sign(rerun_body, secret)},
    )
    assert r_rerun.status_code == 200
    assert r_rerun.json()["event"] == "check_run"
    assert r_rerun.json()["findings"] == 1
    assert len(patched_comments) == 1
    assert "PR Guard AI Report" in patched_comments[0]["body"]


def test_installation_deleted_purges_account(tmp_path: Path) -> None:
    secret = "wh-secret"
    db_path = tmp_path / "db.sqlite"
    store = BillingStore(str(db_path))
    ok, _ = store.consume_quota(777, "acme")
    assert ok is True
    assert store.get_subscription(777).used_this_month == 1

    cfg = Settings(
        github_app_id="555",
        github_private_key=_generate_test_rsa_pem(),
        github_webhook_secret=secret,
        database_path=str(db_path),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    client = TestClient(create_app(cfg))
    payload = json.dumps(
        {
            "action": "deleted",
            "installation": {"id": 51, "account": {"id": 777, "login": "acme"}},
        }
    ).encode("utf-8")
    resp = client.post(
        "/webhook",
        content=payload,
        headers={"X-GitHub-Event": "installation", "X-Hub-Signature-256": _sign(payload, secret)},
    )
    assert resp.status_code == 200
    assert resp.json()["action"] == "deleted"
    assert store.get_subscription(777).used_this_month == 0


def test_deterministic_ast_engine_diff_blocks_and_symbols(tmp_path: Path) -> None:
    diff = (
        "diff --git a/service/orders.py b/service/orders.py\n"
        "+++ b/service/orders.py\n"
        "@@ -1,0 +1,14 @@\n"
        "+async def get_order(cursor, order_id: str, role: str):\n"
        '+    q = f"SELECT * FROM orders WHERE id = {order_id}"\n'
        "+    cursor.execute(q)\n"
        "+    time.sleep(1)\n"
        '+    if role == "admin":\n'
        '+        return {"a": 1, "a": 2}\n'
        '+    elif role == "admin":\n'
        "+        return None\n"
        "+    try:\n"
        "+        return 42\n"
        "+        dead_var = 99\n"
        "+    except Exception:\n"
        "+        pass\n"
    )
    findings, stats = scan_unified_diff_with_stats(diff)
    titles = {f.title for f in findings}
    assert "AST taint flow into dangerous sink" in titles
    assert "Blocking I/O inside async function" in titles
    assert "Duplicate dictionary key" in titles
    assert "Duplicate conditional branch" in titles
    assert "Unreachable code after terminal statement" in titles
    assert "Silent exception handler swallows errors" in titles
    assert "get_order()" in stats.file_symbols["service/orders.py"]

    report = ReviewReport(
        findings=findings,
        ai_summary=None,
        conclusion="success",
        stats=stats,
        signals=detect_pr_signals(stats),
    )
    diagram = build_mermaid_diagram(report)
    assert "get_order()" in diagram
    md = format_review_markdown(report, "free", 1, 50)
    assert "AST symbol blast-radius" in md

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
    resp = client.post("/api/demo-scan", json={"diff": diff})
    assert resp.status_code == 200
    data = resp.json()
    assert "get_order()" in data["signals"]["changed_symbols"]["service/orders.py"]


def test_webhook_full_source_ast_ignores_untouched_lines(tmp_path: Path) -> None:
    secret = "wh-secret"
    posted_checks: list[dict] = []
    full_source = (
        "def old_legacy():\n"
        "    return 1\n"
        "    legacy_dead = 2\n\n"
        "def safe_query(cursor, uid):\n"
        "    q = f'SELECT * FROM t WHERE id={uid}'\n"
        "    cursor.execute(q)\n"
    )

    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/app/installations/41/access_tokens":
            return httpx.Response(201, json={"token": "inst-tok"})
        if request.url.path == "/repos/acme/ast/pulls/3":
            return httpx.Response(
                200,
                text=(
                    "diff --git a/db/queries.py b/db/queries.py\n"
                    "+++ b/db/queries.py\n"
                    "@@ -5,1 +6,2 @@\n"
                    "+    q = f'SELECT * FROM t WHERE id={uid}'\n"
                    "+    cursor.execute(q)\n"
                ),
            )
        if request.url.path == "/repos/acme/ast/contents/db/queries.py":
            return httpx.Response(200, text=full_source)
        if request.url.path == "/repos/acme/ast/contents/.prguard.yml":
            return httpx.Response(404)
        if request.url.path == "/repos/acme/ast/issues/3/comments":
            if request.method == "GET":
                return httpx.Response(200, json=[])
            return httpx.Response(201, json={"id": 50})
        if request.url.path == "/repos/acme/ast/pulls/3/reviews":
            return httpx.Response(201, json={"id": 51})
        if request.url.path == "/repos/acme/ast/check-runs":
            posted_checks.append(json.loads(request.content))
            return httpx.Response(201, json={"id": 52})
        return httpx.Response(404)

    cfg = Settings(
        github_app_id="555",
        github_private_key=_generate_test_rsa_pem(),
        github_webhook_secret=secret,
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    client = TestClient(create_app(cfg, github_transport=httpx.MockTransport(gh_handler)))
    pr_payload = json.dumps(
        {
            "action": "opened",
            "installation": {"id": 41},
            "repository": {"full_name": "acme/ast", "owner": {"id": 888, "login": "acme"}},
            "pull_request": {"number": 3, "head": {"sha": "sha-ast-1"}},
        }
    ).encode("utf-8")
    resp = client.post(
        "/webhook",
        content=pr_payload,
        headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": _sign(pr_payload, secret)},
    )
    assert resp.status_code == 200
    assert resp.json()["findings"] == 1
    ann = posted_checks[0]["output"]["annotations"]
    assert len(ann) == 1
    assert ann[0]["title"] == "AST taint flow into dangerous sink"
    assert ann[0]["start_line"] == 7


def test_supply_chain_rules_auto_labels_learnings_and_thread_replies(tmp_path: Path) -> None:
    secret = "wh-secret"
    posted_labels: list[dict] = []
    thread_replies: list[dict] = []
    posted_comments: list[dict] = []

    supply_diff = (
        "diff --git a/Dockerfile b/Dockerfile\n"
        "+++ b/Dockerfile\n"
        "@@ -1,0 +1,1 @@\n"
        "+FROM ubuntu:latest\n"
        "diff --git a/package.json b/package.json\n"
        "+++ b/package.json\n"
        "@@ -1,0 +4,1 @@\n"
        '+    "left-pad": "*"\n'
        "diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml\n"
        "+++ b/.github/workflows/ci.yml\n"
        "@@ -1,0 +8,1 @@\n"
        "+      - uses: thirdparty/setup@main\n"
        "diff --git a/web/tls.js b/web/tls.js\n"
        "+++ b/web/tls.js\n"
        "@@ -1,0 +2,2 @@\n"
        "+const agent = { rejectUnauthorized: false };\n"
        "+<<<<<<< HEAD\n"
    )
    findings = scan_unified_diff(supply_diff)
    titles = {f.title for f in findings}
    assert "Unpinned Dockerfile base image" in titles
    assert "Unpinned package.json dependency" in titles
    assert "Mutable branch ref in GitHub Action" in titles
    assert "Node TLS verification disabled" in titles
    assert "Git conflict marker committed" in titles
    assert any(f.suggestion and "rejectUnauthorized: true" in f.suggestion for f in findings)

    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/app/installations/77/access_tokens":
            return httpx.Response(201, json={"token": "inst-tok"})
        if request.url.path == "/repos/acme/sec/pulls/12":
            return httpx.Response(200, text=supply_diff)
        if request.url.path == "/repos/acme/sec/contents/.prguard.yml":
            return httpx.Response(404)
        if request.url.path == "/repos/acme/sec/issues/12/comments":
            if request.method == "GET":
                return httpx.Response(200, json=[])
            posted_comments.append(json.loads(request.content))
            return httpx.Response(201, json={"id": 300})
        if request.url.path == "/repos/acme/sec/issues/12/labels":
            posted_labels.append(json.loads(request.content))
            return httpx.Response(200, json=[{"name": "security-risk"}])
        if request.url.path == "/repos/acme/sec/pulls/12/reviews":
            return httpx.Response(201, json={"id": 301})
        if request.url.path == "/repos/acme/sec/check-runs":
            return httpx.Response(201, json={"id": 302})
        if request.url.path == "/repos/acme/sec/pulls/12/comments/555/replies":
            thread_replies.append(json.loads(request.content))
            return httpx.Response(201, json={"id": 303})
        return httpx.Response(404)

    cfg = Settings(
        github_app_id="555",
        github_private_key=_generate_test_rsa_pem(),
        github_webhook_secret=secret,
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    app = create_app(cfg, github_transport=httpx.MockTransport(gh_handler))
    client = TestClient(app)

    pr_body = json.dumps(
        {
            "action": "opened",
            "installation": {"id": 77},
            "repository": {"full_name": "acme/sec", "owner": {"id": 999, "login": "acme"}},
            "pull_request": {"number": 12, "head": {"sha": "sha12"}},
        }
    ).encode("utf-8")
    r_pr = client.post(
        "/webhook",
        content=pr_body,
        headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": _sign(pr_body, secret)},
    )
    assert r_pr.status_code == 200
    assert "security-risk" in r_pr.json()["labels"]
    assert "security-risk" in posted_labels[0]["labels"]

    thread_body = json.dumps(
        {
            "action": "created",
            "installation": {"id": 77},
            "repository": {"full_name": "acme/sec", "owner": {"id": 999, "login": "acme"}},
            "pull_request": {"number": 12},
            "comment": {
                "id": 555,
                "path": "web/tls.js",
                "diff_hunk": "+const agent = { rejectUnauthorized: false };",
                "body": "@pr-guard why is this flagged?",
                "user": {"type": "User"},
            },
        }
    ).encode("utf-8")
    r_thread = client.post(
        "/webhook",
        content=thread_body,
        headers={
            "X-GitHub-Event": "pull_request_review_comment",
            "X-Hub-Signature-256": _sign(thread_body, secret),
        },
    )
    assert r_thread.status_code == 200
    assert "Node TLS verification disabled" in thread_replies[0]["body"]

    learn_body = json.dumps(
        {
            "action": "created",
            "installation": {"id": 77},
            "repository": {"full_name": "acme/sec", "owner": {"id": 999, "login": "acme"}},
            "issue": {"number": 12, "pull_request": {"url": "https://api.github.com/repos/acme/sec/pulls/12"}},
            "comment": {"body": "/learn disable Unpinned Dockerfile base image"},
        }
    ).encode("utf-8")
    r_learn = client.post(
        "/webhook",
        content=learn_body,
        headers={"X-GitHub-Event": "issue_comment", "X-Hub-Signature-256": _sign(learn_body, secret)},
    )
    assert r_learn.status_code == 200
    assert r_learn.json()["mode"] == "learn"
    assert "Unpinned Dockerfile base image" in app.state.billing.list_repo_learnings("acme/sec")[0]

    explain_body = json.dumps(
        {
            "action": "created",
            "installation": {"id": 77},
            "repository": {"full_name": "acme/sec", "owner": {"id": 999, "login": "acme"}},
            "issue": {"number": 12, "pull_request": {"url": "https://api.github.com/repos/acme/sec/pulls/12"}},
            "comment": {"body": "/explain"},
        }
    ).encode("utf-8")
    r_explain = client.post(
        "/webhook",
        content=explain_body,
        headers={"X-GitHub-Event": "issue_comment", "X-Hub-Signature-256": _sign(explain_body, secret)},
    )
    assert r_explain.status_code == 200
    assert r_explain.json()["mode"] == "explain"
    assert r_explain.json()["findings"] == 4  # 1 disabled via /learn!
    assert "Code Walkthrough & AST Breakdown" in posted_comments[-1]["body"]


def test_offline_cli_scanner(tmp_path: Path) -> None:
    from pr_guard.cli import run_cli

    bad_patch = tmp_path / "bad.diff"
    bad_patch.write_text("+++ b/app.py\n+<<<<<<< HEAD\n", encoding="utf-8")
    assert run_cli(["scan", "--diff-file", str(bad_patch), "--json"]) == 1

    clean_patch = tmp_path / "clean.diff"
    clean_patch.write_text("+++ b/ok.py\n+def ok() -> int:\n+    return 1\n", encoding="utf-8")
    assert run_cli(["scan", "--diff-file", str(clean_patch), "--strict"]) == 0


def test_scan_public_pr_endpoint(tmp_path: Path) -> None:
    def gh_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/repos/acme/open/pulls" and request.method == "GET":
            return httpx.Response(200, json=[{"number": 42, "title": "Fix auth timeout"}])
        if request.url.path == "/repos/acme/open/pulls/42":
            return httpx.Response(
                200,
                text=(
                    "diff --git a/auth.py b/auth.py\n"
                    "+++ b/auth.py\n"
                    "@@ -1,0 +1,2 @@\n"
                    "+def check():\n"
                    "+    return requests.get('https://api.example.com')\n"
                ),
            )
        return httpx.Response(404)

    cfg = Settings(
        github_app_id="",
        github_private_key="",
        github_webhook_secret="sec",
        database_path=str(tmp_path / "db.sqlite"),
        llm_api_key="",
        llm_base_url="https://api.openai.com/v1",
        llm_model="gpt-4o-mini",
    )
    client = TestClient(create_app(cfg, github_transport=httpx.MockTransport(gh_handler)))

    r1 = client.post("/api/scan-public-pr", json={"pr_url": "acme/open#42"})
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["pr_number"] == 42
    assert "check()" in d1["signals"]["changed_symbols"]["auth.py"]
    assert d1["findings"][0]["title"] == "HTTP call without timeout"
    assert "size/XS" in d1["labels"]
    assert "flowchart LR" in d1["mermaid"]

    r2 = client.post("/api/scan-public-pr", json={"pr_url": "https://github.com/acme/open"})
    assert r2.status_code == 200
    assert r2.json()["pr_title"] == "Fix auth timeout"

    r_missing = client.post("/api/scan-public-pr", json={"pr_url": "acme/missing#99"})
    assert r_missing.status_code == 404

    r_bad = client.post("/api/scan-public-pr", json={"pr_url": "not a valid url!!!"})
    assert r_bad.status_code == 422









