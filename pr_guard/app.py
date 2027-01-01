"""FastAPI application for PR Guard AI GitHub App & Marketplace webhooks."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from typing import Any

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .analyzer import (
    REPORT_MARKER,
    PrGuardConfig,
    ReviewReport,
    analyze_pull_request,
    answer_thread_question,
    apply_learnings_to_config,
    build_check_annotations,
    build_inline_comments,
    build_mermaid_diagram,
    compute_pr_labels,
    detect_pr_signals,
    format_explain_markdown,
    format_help_markdown,
    format_review_markdown,
    format_security_markdown,
    format_summary_markdown,
    scan_unified_diff_with_stats,
)
from .billing import BillingStore
from .config import Settings, save_app_credentials
from .github_client import GitHubAppClient
from .security import verify_webhook_signature
from .ui import (
    render_docs_page,
    render_home_page,
    render_manifest_result_page,
    render_privacy_page,
    render_setup_page,
    render_support_page,
    render_terms_page,
)

_PR_REVIEW_ACTIONS = frozenset({"opened", "synchronize", "reopened"})
_COMMAND_TRIGGER_RE = re.compile(
    r"(?i)(?:^|\s)(/review|/security|/summary|/explain|/learnings|/learn|/help|@pr-guard)\b"
)
_PUBLIC_PR_URL_RE = re.compile(
    r"^(?:https?://github\.com/)?([A-Za-z0-9_.-]{1,100})/([A-Za-z0-9_.-]{1,100})/pull/(\d+)(?:[/?#].*)?$"
)
_PUBLIC_SHORT_PR_RE = re.compile(
    r"^([A-Za-z0-9_.-]{1,100})/([A-Za-z0-9_.-]{1,100})#(\d+)$"
)
_PUBLIC_REPO_RE = re.compile(
    r"^(?:https?://github\.com/)?([A-Za-z0-9_.-]{1,100})/([A-Za-z0-9_.-]{1,100})(?:\.git)?/?(?:[?#].*)?$"
)


class DemoScanRequest(BaseModel):
    diff: str = Field(..., min_length=1, max_length=16384)


class PublicPrScanRequest(BaseModel):
    pr_url: str = Field(..., min_length=3, max_length=300)


def _parse_public_pr_ref(raw: str) -> tuple[str, str, int | None]:
    cleaned = raw.strip()
    for pat in (_PUBLIC_PR_URL_RE, _PUBLIC_SHORT_PR_RE):
        m = pat.match(cleaned)
        if m and ".." not in m.group(1) and ".." not in m.group(2):
            return m.group(1), m.group(2), int(m.group(3))
    m_repo = _PUBLIC_REPO_RE.match(cleaned)
    if m_repo and ".." not in m_repo.group(1) and ".." not in m_repo.group(2):
        return m_repo.group(1), m_repo.group(2), None
    raise HTTPException(
        status_code=422,
        detail="Enter a valid public GitHub PR URL (github.com/owner/repo/pull/123) or owner/repo.",
    )


def _normalize_demo_diff(raw_text: str) -> str:
    if "+++ " in raw_text or raw_text.lstrip().startswith("diff --git "):
        return raw_text
    lines = raw_text.splitlines()
    header = f"diff --git a/snippet.py b/snippet.py\n+++ b/snippet.py\n@@ -1,0 +1,{len(lines)} @@"
    body = "\n".join(line if line.startswith("+") else f"+{line}" for line in lines)
    return f"{header}\n{body}"


def create_app(
    settings: Settings | None = None,
    *,
    billing_store: BillingStore | None = None,
    github_transport: httpx.AsyncBaseTransport | None = None,
    llm_transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    cfg = settings or Settings.from_env()
    store = billing_store or BillingStore(cfg.database_path)

    app = FastAPI(title="PR Guard AI", version="0.1.0", docs_url=None, redoc_url=None)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["https://mcp.arunkhatua.me", "https://arun-llc.github.io"],
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )
    app.state.settings = cfg
    app.state.billing = store

    @app.get("/", response_class=HTMLResponse)
    @app.get("/index.html", response_class=HTMLResponse)
    async def root() -> HTMLResponse:
        configured = bool(cfg.github_app_id and cfg.github_private_key)
        return HTMLResponse(render_home_page(configured=configured), status_code=200)

    @app.get("/docs", response_class=HTMLResponse)
    @app.get("/docs.html", response_class=HTMLResponse)
    async def docs_page() -> HTMLResponse:
        return HTMLResponse(render_docs_page(), status_code=200)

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

    def _build_scan_payload(diff_text: str) -> dict[str, Any]:
        findings, stats = scan_unified_diff_with_stats(diff_text)
        signals = detect_pr_signals(stats)
        has_critical = any(f.severity == "critical" for f in findings)
        conclusion = "action_required" if has_critical else "success"
        report = ReviewReport(
            findings=findings,
            ai_summary=None,
            conclusion=conclusion,
            stats=stats,
            signals=signals,
        )
        return {
            "conclusion": conclusion,
            "stats": {
                "files_changed": stats.files_changed,
                "additions": stats.additions,
                "deletions": stats.deletions,
            },
            "labels": compute_pr_labels(report),
            "mermaid": build_mermaid_diagram(report),
            "signals": {
                "size_label": signals.size_label,
                "est_minutes": signals.est_minutes,
                "missing_tests": signals.missing_tests,
                "sensitive_files": list(signals.sensitive_files),
                "changed_symbols": {k: list(v) for k, v in stats.file_symbols.items()},
            },
            "findings": [
                {
                    "severity": f.severity,
                    "category": f.category,
                    "file": f.file,
                    "line": f.line,
                    "title": f.title,
                    "recommendation": f.recommendation,
                    "suggestion": f.suggestion,
                }
                for f in findings[:25]
            ],
        }

    @app.post("/api/demo-scan")
    async def demo_scan(payload: DemoScanRequest) -> dict[str, Any]:
        return _build_scan_payload(_normalize_demo_diff(payload.diff))

    @app.post("/api/scan-public-pr")
    async def scan_public_pr(payload: PublicPrScanRequest) -> dict[str, Any]:
        owner, repo_name, pr_number = _parse_public_pr_ref(payload.pr_url)
        repo_full_name = f"{owner}/{repo_name}"
        headers_json = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "pr-guard-ai-public-scanner",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        headers_diff = {
            "Accept": "application/vnd.github.v3.diff",
            "User-Agent": "pr-guard-ai-public-scanner",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        async with httpx.AsyncClient(timeout=15.0, transport=github_transport) as client:
            if pr_number is None:
                list_resp = await client.get(
                    f"{cfg.github_api_base}/repos/{repo_full_name}/pulls",
                    headers=headers_json,
                    params={"state": "all", "per_page": 1},
                )
                if list_resp.status_code == 404:
                    raise HTTPException(status_code=404, detail=f"Public repository {repo_full_name} not found.")
                if list_resp.status_code >= 400:
                    raise HTTPException(status_code=502, detail=f"GitHub API returned {list_resp.status_code}.")
                prs = list_resp.json()
                if not isinstance(prs, list) or not prs:
                    raise HTTPException(status_code=404, detail=f"No pull requests found in {repo_full_name}.")
                pr_number = int(prs[0]["number"])
                pr_title = str(prs[0].get("title") or "")
            else:
                pr_title = ""

            diff_resp = await client.get(
                f"{cfg.github_api_base}/repos/{repo_full_name}/pulls/{pr_number}",
                headers=headers_diff,
            )
            if diff_resp.status_code == 404:
                raise HTTPException(status_code=404, detail=f"Public PR {repo_full_name}#{pr_number} not found.")
            if diff_resp.status_code >= 400:
                raise HTTPException(status_code=502, detail=f"GitHub API returned {diff_resp.status_code}.")

        raw_diff = diff_resp.text
        result = _build_scan_payload(raw_diff[:200_000])
        result.update(
            {
                "repo": repo_full_name,
                "pr_number": pr_number,
                "pr_title": pr_title,
                "pr_url": f"https://github.com/{repo_full_name}/pull/{pr_number}",
                "diff_preview": raw_diff[:8000],
                "truncated": len(raw_diff) > 200_000,
            }
        )
        return result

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

        def _make_gh_client() -> GitHubAppClient:
            return GitHubAppClient(
                app_id=cfg.github_app_id,
                private_key_pem=cfg.github_private_key,
                api_base=cfg.github_api_base,
                transport=github_transport,
            )

        async def _run_pr_review(
            *,
            event_name: str,
            repo: dict[str, Any],
            pr_number: int,
            head_sha: str,
            installation_id: int,
            mode: str = "review",
        ) -> dict[str, Any]:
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

            repo_full_name = str(repo.get("full_name") or "")
            gh = _make_gh_client()
            token = await gh.get_installation_token(installation_id)
            diff_text = await gh.fetch_pr_diff(token, repo_full_name, pr_number)
            raw_yaml = await gh.fetch_repo_file(
                token, repo_full_name, ".prguard.yml", ref=head_sha or None
            )
            repo_cfg = apply_learnings_to_config(
                PrGuardConfig.from_yaml(raw_yaml),
                store.list_repo_learnings(repo_full_name),
            )

            full_sources: dict[str, str] = {}
            if head_sha:
                py_paths: list[str] = []
                for line in diff_text.splitlines():
                    if line.startswith("+++ b/"):
                        cand = line[6:].strip()
                        if cand.endswith(".py") and cand not in py_paths:
                            py_paths.append(cand)
                            if len(py_paths) >= 6:
                                break
                for py_path in py_paths:
                    try:
                        src = await gh.fetch_repo_file(token, repo_full_name, py_path, ref=head_sha)
                    except httpx.HTTPError:
                        src = None
                    if src and len(src) <= 150_000:
                        full_sources[py_path] = src

            report = await analyze_pull_request(
                diff_text,
                enable_ai=(sub.ai_enabled and mode in {"review", "summary", "explain"}),
                llm_api_key=cfg.llm_api_key,
                llm_base_url=cfg.llm_base_url,
                llm_model=cfg.llm_model,
                config=repo_cfg,
                full_sources=full_sources,
                transport=llm_transport,
            )

            if mode == "security":
                markdown = format_security_markdown(report)
                await gh.post_pr_comment(token, repo_full_name, pr_number, markdown)
            elif mode == "summary":
                markdown = format_summary_markdown(report)
                await gh.post_pr_comment(token, repo_full_name, pr_number, markdown)
            elif mode == "explain":
                markdown = format_explain_markdown(report)
                await gh.post_pr_comment(token, repo_full_name, pr_number, markdown)
            else:
                markdown = format_review_markdown(
                    report,
                    plan_slug=sub.plan_slug,
                    used=sub.used_this_month,
                    limit=sub.monthly_limit,
                )
                await gh.upsert_pr_comment(
                    token,
                    repo_full_name,
                    pr_number,
                    markdown,
                    marker=REPORT_MARKER,
                )

            inline_comments = build_inline_comments(report.findings) if mode == "review" else []
            inline_posted = False
            if inline_comments:
                try:
                    await gh.post_pr_review(
                        token,
                        repo_full_name,
                        pr_number,
                        commit_id=head_sha,
                        body=f"PR Guard AI flagged {len(inline_comments)} inline item(s) with fixes/guidance.",
                        comments=inline_comments,
                    )
                    inline_posted = True
                except httpx.HTTPStatusError:
                    inline_posted = False

            applied_labels: list[str] = []
            if repo_cfg.auto_label and event_name == "pull_request":
                labels = compute_pr_labels(report)
                try:
                    await gh.add_issue_labels(token, repo_full_name, pr_number, labels)
                    applied_labels = labels
                except httpx.HTTPError:
                    applied_labels = []

            if head_sha:
                await gh.create_check_run(
                    token,
                    repo_full_name,
                    head_sha=head_sha,
                    conclusion=report.conclusion,
                    title=f"PR Guard AI ({len(report.findings)} findings · {report.signals.size_label})",
                    summary=markdown,
                    annotations=build_check_annotations(report.findings),
                )
            return {
                "ok": True,
                "event": event_name,
                "mode": mode,
                "findings": len(report.findings),
                "inline_comments": len(inline_comments) if inline_posted else 0,
                "labels": applied_labels,
                "conclusion": report.conclusion,
                "tier": sub.tier,
                "ai_enabled": sub.ai_enabled,
            }

        if x_github_event == "installation":
            action = str(payload.get("action", ""))
            if action == "deleted":
                acct = (payload.get("installation") or {}).get("account") or {}
                if acct.get("id"):
                    store.purge_account(int(acct["id"]))
                return {"ok": True, "event": "installation", "action": "deleted"}
            return {"ok": True, "ignored": action}

        if x_github_event == "pull_request":
            action = str(payload.get("action", ""))
            if action not in _PR_REVIEW_ACTIONS:
                return {"ok": True, "ignored": action}
            pr = payload.get("pull_request") or {}
            return await _run_pr_review(
                event_name="pull_request",
                repo=payload.get("repository") or {},
                pr_number=int(pr.get("number") or payload.get("number") or 0),
                head_sha=str((pr.get("head") or {}).get("sha") or ""),
                installation_id=int((payload.get("installation") or {}).get("id") or 0),
            )

        if x_github_event == "check_run":
            action = str(payload.get("action", ""))
            check_run = payload.get("check_run") or {}
            prs = check_run.get("pull_requests") or []
            if action != "rerequested" or not prs:
                return {"ok": True, "ignored": action}
            pr_ref = prs[0]
            return await _run_pr_review(
                event_name="check_run",
                repo=payload.get("repository") or {},
                pr_number=int(pr_ref.get("number") or 0),
                head_sha=str(check_run.get("head_sha") or (pr_ref.get("head") or {}).get("sha") or ""),
                installation_id=int((payload.get("installation") or {}).get("id") or 0),
            )

        if x_github_event == "pull_request_review_comment":
            action = str(payload.get("action", ""))
            comment = payload.get("comment") or {}
            pr = payload.get("pull_request") or {}
            repo = payload.get("repository") or {}
            if action != "created" or (comment.get("user") or {}).get("type") == "Bot":
                return {"ok": True, "ignored": x_github_event}

            body_text = str(comment.get("body") or "")
            if not re.search(r"(?i)(?:@pr-guard|/explain|/learn|/ignore)\b", body_text):
                return {"ok": True, "ignored": "no_mention"}

            repo_full_name = str(repo.get("full_name") or "")
            owner = repo.get("owner") or {}
            account_id = int(owner.get("id") or 0)
            pr_number = int(pr.get("number") or 0)
            installation_id = int((payload.get("installation") or {}).get("id") or 0)
            reply_target_id = int(comment.get("in_reply_to_id") or comment.get("id") or 0)

            learn_match = re.search(r"(?i)(?:/learn|/ignore)\s+(.+)", body_text)
            if learn_match:
                rule_raw = learn_match.group(1).strip()
                if re.search(r"(?i)/ignore\b", body_text) and not rule_raw.lower().startswith(("ignore ", "disable ")):
                    rule_raw = f"disable {rule_raw}"
                saved = store.add_repo_learning(account_id, repo_full_name, rule_raw)
                reply_body = f"Saved repository learning: `{rule_raw}` ({len(saved)} active rule(s))."
            else:
                sub = store.get_subscription(account_id, str(owner.get("login") or ""))
                reply_body = await answer_thread_question(
                    body_text,
                    str(comment.get("diff_hunk") or ""),
                    "",
                    file_path=str(comment.get("path") or "<file>"),
                    api_key=cfg.llm_api_key if sub.ai_enabled else "",
                    base_url=cfg.llm_base_url,
                    model=cfg.llm_model,
                    custom_instructions="; ".join(store.list_repo_learnings(repo_full_name)),
                    transport=llm_transport,
                )

            gh = _make_gh_client()
            token = await gh.get_installation_token(installation_id)
            await gh.reply_to_review_comment(token, repo_full_name, pr_number, reply_target_id, reply_body)
            return {"ok": True, "event": "pull_request_review_comment", "replied_to": reply_target_id}

        if x_github_event == "issue_comment":
            action = str(payload.get("action", ""))
            issue = payload.get("issue") or {}
            comment_body = str((payload.get("comment") or {}).get("body") or "")
            cmd_match = _COMMAND_TRIGGER_RE.search(comment_body)
            if action != "created" or "pull_request" not in issue or not cmd_match:
                return {"ok": True, "ignored": x_github_event}

            cmd = cmd_match.group(1).lower()
            repo = payload.get("repository") or {}
            repo_full_name = str(repo.get("full_name") or "")
            owner = repo.get("owner") or {}
            account_id = int(owner.get("id") or 0)
            pr_number = int(issue.get("number") or 0)
            installation_id = int((payload.get("installation") or {}).get("id") or 0)

            if cmd == "/help":
                gh = _make_gh_client()
                token = await gh.get_installation_token(installation_id)
                await gh.post_pr_comment(token, repo_full_name, pr_number, format_help_markdown())
                return {"ok": True, "event": "issue_comment", "mode": "help"}

            if cmd in {"/learn", "/learnings"}:
                gh = _make_gh_client()
                token = await gh.get_installation_token(installation_id)
                arg = comment_body[cmd_match.end() :].strip()
                if cmd == "/learnings" and arg.lower().startswith("clear"):
                    removed = store.clear_repo_learnings(repo_full_name)
                    msg = f"Cleared `{removed}` saved learning rule(s) for `{repo_full_name}`."
                elif cmd == "/learn" and arg:
                    saved = store.add_repo_learning(account_id, repo_full_name, arg)
                    msg = f"Saved repository learning `{arg}` ({len(saved)} active rule(s))."
                else:
                    saved = store.list_repo_learnings(repo_full_name)
                    items = "\n".join(f"- {r}" for r in saved) if saved else "- *(none saved yet)*"
                    msg = f"### Active Repository Learnings (`{repo_full_name}`)\n\n{items}"
                await gh.post_pr_comment(token, repo_full_name, pr_number, msg)
                return {"ok": True, "event": "issue_comment", "mode": "learn"}

            mode_map = {
                "/security": "security",
                "/summary": "summary",
                "/explain": "explain",
            }
            mode = mode_map.get(cmd, "review")
            return await _run_pr_review(
                event_name="issue_comment",
                repo=repo,
                pr_number=pr_number,
                head_sha="",
                installation_id=installation_id,
                mode=mode,
            )

        return {"ok": True, "ignored": x_github_event}

    return app


app = create_app()
