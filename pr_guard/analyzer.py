"""Static secret/bug scanner and optional OpenAI-compatible AI diff reviewer."""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

_SECRET_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub Token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("OpenAI / Anthropic Key", re.compile(r"\bsk-(?:ant-|proj-|or-v1-)?[A-Za-z0-9_-]{32,}\b")),
    ("Hugging Face Token", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b")),
    ("Slack Token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("Private Key Header", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
)

_BUG_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "Dynamic code execution",
        re.compile(r"\b(?:eval|exec)\s*\("),
        "Avoid eval()/exec() on untrusted input; prefer ast.literal_eval or explicit dispatch.",
    ),
    (
        "Shell injection risk",
        re.compile(r"subprocess\.[A-Za-z_]+\([^)]*shell\s*=\s*True"),
        "Pass an argument list with shell=False instead of shell=True.",
    ),
    (
        "Unsafe pickle deserialization",
        re.compile(r"\bpickle\.loads?\s*\("),
        "Avoid pickle.load/loads on untrusted bytes; use JSON or a safe schema.",
    ),
    (
        "Bare except clause",
        re.compile(r"^\s*except\s*:\s*(?:#.*)?$"),
        "Catch a specific exception (e.g. Exception) instead of swallowing SystemExit/KeyboardInterrupt.",
    ),
    (
        "Mutable Python default argument",
        re.compile(r"^\s*(?:async\s+)?def\s+\w+\([^)]*=\s*(?:\[\s*\]|\{\s*\})"),
        "Use None as the default and allocate inside the function body.",
    ),
)

_PLACEHOLDER_RE = re.compile(r"(?i)(example|placeholder|dummy|your[_-]?key|xxxx{3,}|0000{3,})")


@dataclass(frozen=True)
class Finding:
    severity: str  # "critical" | "warning"
    file: str
    line_preview: str
    title: str
    recommendation: str


@dataclass(frozen=True)
class ReviewReport:
    findings: list[Finding]
    ai_summary: str | None
    conclusion: str  # "action_required" | "success"


def scan_unified_diff(diff_text: str) -> list[Finding]:
    """Scan added lines in a unified diff for secrets and high-signal bug patterns."""
    findings: list[Finding] = []
    current_file = "<unknown>"
    for raw_line in diff_text.splitlines():
        if raw_line.startswith("+++ b/"):
            current_file = raw_line[6:].strip()
            continue
        if not raw_line.startswith("+") or raw_line.startswith("+++"):
            continue
        added = raw_line[1:]
        if not added.strip():
            continue

        for name, pattern in _SECRET_RULES:
            match = pattern.search(added)
            if match and not _PLACEHOLDER_RE.search(match.group(0)):
                findings.append(
                    Finding(
                        severity="critical",
                        file=current_file,
                        line_preview=added.strip()[:120],
                        title=f"Possible {name} exposed in diff",
                        recommendation="Remove the credential from source/history and rotate it immediately.",
                    )
                )

        for title, pattern, advice in _BUG_RULES:
            if pattern.search(added):
                findings.append(
                    Finding(
                        severity="warning",
                        file=current_file,
                        line_preview=added.strip()[:120],
                        title=title,
                        recommendation=advice,
                    )
                )
    return findings


async def summarize_diff_with_llm(
    diff_text: str,
    *,
    api_key: str,
    base_url: str,
    model: str,
    transport: httpx.AsyncBaseTransport | None = None,
) -> str | None:
    """Request a concise AI review summary using an OpenAI-compatible chat endpoint."""
    if not api_key or not diff_text.strip():
        return None
    truncated = diff_text[:12000]
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    body = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 350,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are PR Guard AI. Review the git diff concisely for correctness bugs, "
                    "edge cases, and security risks. Output 3-5 short bullet points."
                ),
            },
            {"role": "user", "content": truncated},
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=20.0, transport=transport) as client:
            resp = await client.post(f"{base_url}/chat/completions", headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                return None
            return str(choices[0].get("message", {}).get("content", "")).strip() or None
    except httpx.HTTPError:
        return None


async def analyze_pull_request(
    diff_text: str,
    *,
    enable_ai: bool,
    llm_api_key: str = "",
    llm_base_url: str = "https://api.openai.com/v1",
    llm_model: str = "gpt-4o-mini",
    transport: httpx.AsyncBaseTransport | None = None,
) -> ReviewReport:
    """Run static secret/bug detection and optional AI diff review."""
    findings = scan_unified_diff(diff_text)
    ai_summary: str | None = None
    if enable_ai and llm_api_key:
        ai_summary = await summarize_diff_with_llm(
            diff_text,
            api_key=llm_api_key,
            base_url=llm_base_url,
            model=llm_model,
            transport=transport,
        )
    has_critical = any(f.severity == "critical" for f in findings)
    return ReviewReport(
        findings=findings,
        ai_summary=ai_summary,
        conclusion="action_required" if has_critical else "success",
    )


def format_review_markdown(report: ReviewReport, plan_slug: str, used: int, limit: int) -> str:
    """Render a clean Markdown PR comment from a ReviewReport."""
    lines = ["### PR Guard AI Report", ""]
    if not report.findings:
        lines.append("- No secret leaks or high-risk bug patterns found in added lines.")
    else:
        for item in report.findings[:20]:
            badge = "CRITICAL" if item.severity == "critical" else "WARNING"
            lines.append(
                f"- **[{badge}]** `{item.file}` — {item.title}: {item.recommendation}"
            )
    if report.ai_summary:
        lines.extend(["", "#### AI Diff Review", report.ai_summary])
    lines.extend(["", f"<sub>Plan: `{plan_slug}` · Monthly checks used: `{used}/{limit}`</sub>"])
    return "\n".join(lines)
