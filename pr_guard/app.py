"""FastAPI application for PR Guard AI GitHub App & Marketplace webhooks."""

from __future__ import annotations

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
from .ui import (
    render_home_page,
    render_manifest_result_page,
    render_privacy_page,
    render_setup_page,
    render_support_page,
    render_terms_page,
)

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
    @app.get("/index.html", response_class=HTMLResponse)
    async def root() -> HTMLResponse:
        configured = bool(cfg.github_app_id and cfg.github_private_key)
        return HTMLResponse(render_home_page(configured=configured), status_code=200)

    @app.get("/setup", response_class=HTMLResponse)
    @app.get("/setup.html", response_class=HTMLResponse)
    async def setup_page() -> HTMLResponse:
        return HTMLResponse(render_setup_page(), status_code=200)

    @app.get("/support", response_class=HTMLResponse)
    @app.get("/support.html", response_class=HTMLResponse)
    async def support_page() -> HTMLResponse:
        return HTMLResponse(render_support_page(), status_code=200)

    @app.get("/privacy", response_class=HTMLResponse)
    @app.get("/privacy.html", response_class=HTMLResponse)
    async def privacy_page() -> HTMLResponse:
        return HTMLResponse(render_privacy_page(), status_code=200)

    @app.get("/terms", response_class=HTMLResponse)
    @app.get("/terms.html", response_class=HTMLResponse)
    async def terms_page() -> HTMLResponse:
        return HTMLResponse(render_terms_page(), status_code=200)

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
        owner = owner_login or "Arun-LLC"
        settings_url = html_url or f"https://github.com/organizations/{owner}/settings/apps/{slug or 'pr-guard-ai'}"
        install_url = f"https://github.com/apps/{slug}/installations/new" if slug else settings_url
        security_url = f"https://github.com/organizations/{owner}/settings/security"
        return HTMLResponse(
            render_manifest_result_page(
                slug=slug or "pr-guard-ai",
                app_id=app_id,
                owner=owner,
                settings_url=settings_url,
                install_url=install_url,
                security_url=security_url,
                webhook_url=f"{base_url}/webhook",
            ),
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
