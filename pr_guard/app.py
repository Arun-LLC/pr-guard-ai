"""FastAPI application for PR Guard AI GitHub App & Marketplace webhooks."""

from __future__ import annotations

import html
import json
from dataclasses import replace
from typing import Any

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse

from .analyzer import analyze_pull_request, format_review_markdown
from .billing import BillingStore
from .config import Settings, save_app_credentials
from .github_client import GitHubAppClient
from .security import verify_webhook_signature

_PR_REVIEW_ACTIONS = frozenset({"opened", "synchronize", "reopened"})


def create_app(
    settings: Settings | None = None,
    *,
    billing_store: BillingStore | None = None,
    github_transport: httpx.AsyncBaseTransport | None = None,
    llm_transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    cfg = settings or Settings.from_env()
    store = billing_store or BillingStore(cfg.database_path)

    app = FastAPI(title="PR Guard AI", version="0.1.0")
    app.state.settings = cfg
    app.state.billing = store

    @app.get("/", response_class=HTMLResponse)
    async def root() -> HTMLResponse:
        configured = bool(cfg.github_app_id and cfg.github_private_key)
        status_text = "Connected &amp; Running" if configured else "Awaiting GitHub App Setup"
        return HTMLResponse(
            f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>PR Guard AI — Arun LLC</title>
  <style>
    body {{ margin:0; font:16px/1.65 system-ui,sans-serif; background:#07111c; color:#eef6ff; }}
    .wrap {{ max-width:760px; margin:48px auto; padding:0 20px; }}
    .card {{ background:#0f2033; border:1px solid rgba(125,211,252,.2); border-radius:14px; padding:24px; }}
    a {{ color:#64e2cb; text-decoration:none; }} a:hover {{ text-decoration:underline; }}
    .pill {{ display:inline-block; padding:4px 12px; border-radius:999px; background:rgba(100,226,203,.15); color:#64e2cb; font-size:14px; font-weight:600; }}
    ul {{ color:#c8daec; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <span class="pill">{status_text}</span>
      <h1 style="margin:14px 0 8px;">PR Guard AI by Arun LLC</h1>
      <p style="color:#c8daec;">Automated GitHub Pull Request security scanning, secret-leak detection, bug checks, and AI code review.</p>
      <ul>
        <li><a href="https://github.com/apps/pr-guard-ai-by-arun-llc/installations/new">Install GitHub App</a></li>
        <li><a href="https://arun-llc.github.io/">Product Homepage &amp; Pricing</a></li>
        <li><a href="https://arun-llc.github.io/support.html">Support</a> &middot; <a href="https://arun-llc.github.io/privacy.html">Privacy Policy</a> &middot; <a href="https://arun-llc.github.io/terms.html">Terms of Service</a></li>
        <li><a href="/health">Health Check JSON (<code>/health</code>)</a></li>
      </ul>
    </div>
  </div>
</body>
</html>""",
            status_code=200,
        )

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "configured": bool(cfg.github_app_id and cfg.github_private_key),
        }

    @app.get("/manifest/callback", response_class=HTMLResponse)
    async def manifest_callback(request: Request, code: str = "") -> HTMLResponse:
        nonlocal cfg
        if not code.strip():
            raise HTTPException(status_code=400, detail="Missing manifest code")
        if cfg.github_app_id and cfg.github_private_key:
            return HTMLResponse(
                "<h2>PR Guard AI is already configured.</h2>"
                "<p>Existing credentials are locked and cannot be overwritten via callback.</p>",
                status_code=409,
            )

        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "pr-guard-ai",
        }
        async with httpx.AsyncClient(timeout=15.0, transport=github_transport) as client:
            resp = await client.post(
                f"{cfg.github_api_base}/app-manifests/{code.strip()}/conversions",
                headers=headers,
            )
        if resp.status_code >= 400:
            raise HTTPException(
                status_code=502,
                detail=f"GitHub manifest conversion failed ({resp.status_code}): {resp.text[:300]}",
            )

        data = resp.json()
        app_id = str(data.get("id") or "")
        pem = str(data.get("pem") or "")
        webhook_secret = str(data.get("webhook_secret") or cfg.github_webhook_secret)
        slug = str(data.get("slug") or "")
        html_url = str(data.get("html_url") or "")
        owner_login = str(((data.get("owner") or {}).get("login")) or "")

        if not app_id or not pem:
            raise HTTPException(status_code=502, detail="GitHub response missing app id or private key")
        if cfg.expected_app_owner and owner_login.lower() != cfg.expected_app_owner.lower():
            raise HTTPException(status_code=403, detail=f"Unexpected app owner: {owner_login}")

        if cfg.app_credentials_path:
            save_app_credentials(
                cfg.app_credentials_path,
                {
                    "app_id": app_id,
                    "private_key": pem,
                    "webhook_secret": webhook_secret,
                    "slug": slug,
                    "html_url": html_url,
                    "owner": owner_login,
                },
            )

        cfg = replace(
            cfg,
            github_app_id=app_id,
            github_private_key=pem,
            github_webhook_secret=webhook_secret,
        )
        app.state.settings = cfg

        base_url = str(request.base_url).rstrip("/")
        safe_slug = html.escape(slug or "pr-guard-ai")
        safe_id = html.escape(app_id)
        safe_owner = html.escape(owner_login or "Arun-LLC")
        safe_settings_url = html.escape(
            html_url or f"https://github.com/organizations/{safe_owner}/settings/apps/{safe_slug}"
        )
        safe_install_url = html.escape(f"https://github.com/apps/{slug}/installations/new" if slug else safe_settings_url)
        safe_security_url = html.escape(f"https://github.com/organizations/{owner_login or 'Arun-LLC'}/settings/security")
        safe_webhook_url = html.escape(f"{base_url}/webhook")

        return HTMLResponse(
            f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>PR Guard AI Configured</title>
<style>body{{font:16px/1.6 system-ui,sans-serif;background:#07111c;color:#eef6ff;max-width:760px;margin:40px auto;padding:0 20px}}a{{color:#64e2cb}}code{{background:#0f2033;padding:2px 6px;border-radius:6px}}</style>
</head>
<body>
  <h1>PR Guard AI is connected and live!</h1>
  <p>GitHub App <strong>{safe_slug}</strong> (App ID: <code>{safe_id}</code>) has been created in <strong>{safe_owner}</strong> and its App ID, Private Key, and Webhook Secret have been saved directly to your backend.</p>
  <ol>
    <li><a href="{safe_install_url}">Install PR Guard AI on repositories</a> to test automated PR reviews immediately.</li>
    <li>Complete <a href="{safe_security_url}">Organization 2FA &amp; Publisher Verification</a> for <strong>{safe_owner}</strong>.</li>
    <li>In <a href="{safe_settings_url}">GitHub App Settings → Marketplace</a>, set the Marketplace webhook URL to <code>{safe_webhook_url}</code> and attach Privacy (<code>https://arun-llc.github.io/privacy.html</code>), Terms (<code>https://arun-llc.github.io/terms.html</code>), and Support (<code>https://arun-llc.github.io/support.html</code>).</li>
  </ol>
</body>
</html>""",
            status_code=200,
        )

    @app.get("/api/plan/{account_id}")
    async def get_plan(account_id: int) -> dict[str, Any]:
        sub = store.get_subscription(account_id)
        return {
            "account_id": sub.account_id,
            "account_login": sub.account_login,
            "plan_slug": sub.plan_slug,
            "tier": sub.tier,
            "unit_count": sub.unit_count,
            "monthly_limit": sub.monthly_limit,
            "used_this_month": sub.used_this_month,
            "ai_enabled": sub.ai_enabled,
            "status": sub.status,
        }

    @app.post("/webhook")
    async def webhook(
        request: Request,
        x_github_event: str = Header(default=""),
        x_hub_signature_256: str | None = Header(default=None),
    ) -> dict[str, Any]:
        raw_body = await request.body()
        if not verify_webhook_signature(raw_body, x_hub_signature_256, cfg.github_webhook_secret):
            raise HTTPException(status_code=401, detail="Invalid webhook signature")

        try:
            payload: dict[str, Any] = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=400, detail="Malformed JSON payload") from exc

        if x_github_event == "ping":
            return {"ok": True, "event": "ping"}

        if x_github_event == "marketplace_purchase":
            sub = store.apply_marketplace_event(payload)
            return {
                "ok": True,
                "event": "marketplace_purchase",
                "action": payload.get("action"),
                "account_id": sub.account_id,
                "tier": sub.tier,
                "monthly_limit": sub.monthly_limit,
            }

        if x_github_event == "pull_request":
            action = str(payload.get("action", ""))
            if action not in _PR_REVIEW_ACTIONS:
                return {"ok": True, "ignored": action}

            repo = payload.get("repository") or {}
            owner = repo.get("owner") or {}
            account_id = int(owner.get("id") or 0)
            account_login = str(owner.get("login") or "")
            allowed, sub = store.consume_quota(account_id, account_login)
            if not allowed:
                return {
                    "ok": False,
                    "reason": "monthly_quota_exceeded",
                    "account_id": sub.account_id,
                    "plan_slug": sub.plan_slug,
                    "monthly_limit": sub.monthly_limit,
                }

            pr = payload.get("pull_request") or {}
            pr_number = int(pr.get("number") or payload.get("number") or 0)
            head_sha = str((pr.get("head") or {}).get("sha") or "")
            repo_full_name = str(repo.get("full_name") or "")
            installation_id = int((payload.get("installation") or {}).get("id") or 0)

            gh = GitHubAppClient(
                app_id=cfg.github_app_id,
                private_key_pem=cfg.github_private_key,
                api_base=cfg.github_api_base,
                transport=github_transport,
            )
            token = await gh.get_installation_token(installation_id)
            diff_text = await gh.fetch_pr_diff(token, repo_full_name, pr_number)
            report = await analyze_pull_request(
                diff_text,
                enable_ai=sub.ai_enabled,
                llm_api_key=cfg.llm_api_key,
                llm_base_url=cfg.llm_base_url,
                llm_model=cfg.llm_model,
                transport=llm_transport,
            )
            markdown = format_review_markdown(
                report,
                plan_slug=sub.plan_slug,
                used=sub.used_this_month,
                limit=sub.monthly_limit,
            )
            await gh.post_pr_comment(token, repo_full_name, pr_number, markdown)
            if head_sha:
                await gh.create_check_run(
                    token,
                    repo_full_name,
                    head_sha=head_sha,
                    conclusion=report.conclusion,
                    title=f"PR Guard AI ({len(report.findings)} findings)",
                    summary=markdown,
                )
            return {
                "ok": True,
                "event": "pull_request",
                "findings": len(report.findings),
                "conclusion": report.conclusion,
                "tier": sub.tier,
                "ai_enabled": sub.ai_enabled,
            }

        return {"ok": True, "ignored": x_github_event}

    return app


app = create_app()
