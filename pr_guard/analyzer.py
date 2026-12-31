"""Static secret/bug scanner, 1-click auto-fix suggestions, and AI diff reviewer."""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass, field
from typing import Any

import httpx
import yaml

_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
_PLACEHOLDER_RE = re.compile(r"(?i)(example|placeholder|dummy|your[_-]?key|xxxx{3,}|0000{3,})")

_SECRET_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AWS Access Key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub Token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("OpenAI / Anthropic Key", re.compile(r"\bsk-(?:ant-|proj-|or-v1-)?[A-Za-z0-9_-]{32,}\b")),
    ("Stripe Live Key", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{20,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Hugging Face Token", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b")),
    ("Slack Token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("Private Key Header", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
    (
        "Database Credentials in URI",
        re.compile(r"(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis):\/\/[^:\s\"']+:[^@\s\"']+@[^\s\"']+"),
    ),
    (
        "Hardcoded Secret Assignment",
        re.compile(r"(?i)\b(?:SECRET_KEY|JWT_SECRET|API_SECRET|DB_PASSWORD)\s*=\s*[\"'][A-Za-z0-9_!@#$%^&*+=./-]{16,}[\"']"),
    ),
)


def _suggest_shell_false(line: str) -> str | None:
    updated = re.sub(r"shell\s*=\s*True", "shell=False", line)
    return updated if updated != line else None


def _suggest_yaml_safe_load(line: str) -> str | None:
    if "Loader=" in line:
        return None
    updated = re.sub(r"\byaml\.load\s*\(", "yaml.safe_load(", line)
    return updated if updated != line else None


def _suggest_verify_true(line: str) -> str | None:
    updated = re.sub(r"verify\s*=\s*False", "verify=True", line)
    return updated if updated != line else None


def _suggest_except_exception(line: str) -> str | None:
    updated = re.sub(r"^(\s*)except\s*:\s*(#.*)?$", r"\1except Exception:\2", line)
    return updated if updated != line else None


def _suggest_sha256(line: str) -> str | None:
    updated = re.sub(r"\bhashlib\.(?:md5|sha1)\s*\(", "hashlib.sha256(", line)
    return updated if updated != line else None


@dataclass(frozen=True)
class _BugRule:
    title: str
    pattern: re.Pattern[str]
    recommendation: str
    category: str = "bug"
    severity: str = "warning"
    file_glob: str | None = None
    suggester: Any = None


_BUG_RULES: tuple[_BugRule, ...] = (
    _BugRule(
        title="Dynamic code execution",
        pattern=re.compile(r"\b(?:eval|exec)\s*\("),
        recommendation="Avoid eval()/exec() on untrusted input; prefer ast.literal_eval or explicit dispatch.",
        category="security",
    ),
    _BugRule(
        title="Shell injection risk",
        pattern=re.compile(r"subprocess\.[A-Za-z_]+\([^)]*shell\s*=\s*True"),
        recommendation="Pass an argument list with shell=False instead of shell=True.",
        category="security",
        suggester=_suggest_shell_false,
    ),
    _BugRule(
        title="Unsafe pickle deserialization",
        pattern=re.compile(r"\bpickle\.loads?\s*\("),
        recommendation="Avoid pickle.load/loads on untrusted bytes; use JSON or a safe schema.",
        category="security",
    ),
    _BugRule(
        title="Unsafe YAML deserialization",
        pattern=re.compile(r"\byaml\.load\s*\((?!.*Loader\s*=)"),
        recommendation="Use yaml.safe_load() to prevent arbitrary Python object execution.",
        category="security",
        suggester=_suggest_yaml_safe_load,
    ),
    _BugRule(
        title="TLS verification disabled",
        pattern=re.compile(r"\bverify\s*=\s*False\b"),
        recommendation="Keep TLS certificate verification enabled (verify=True) to prevent MITM attacks.",
        category="security",
        suggester=_suggest_verify_true,
    ),
    _BugRule(
        title="Weak cryptographic hash",
        pattern=re.compile(r"\bhashlib\.(?:md5|sha1)\s*\("),
        recommendation="Prefer SHA-256 or stronger hashes instead of MD5/SHA-1.",
        category="security",
        suggester=_suggest_sha256,
    ),
    _BugRule(
        title="SQL string interpolation risk",
        pattern=re.compile(r"(?i)\.execute\(\s*(?:f[\"']|[\"'][^\"']*[\"']\s*[+%])"),
        recommendation="Use parameterized SQL queries instead of string formatting or concatenation.",
        category="security",
    ),
    _BugRule(
        title="DOM XSS sink",
        pattern=re.compile(r"(?:\.innerHTML\s*=|dangerouslySetInnerHTML)"),
        recommendation="Use textContent or sanitize untrusted HTML before rendering to prevent XSS.",
        category="security",
    ),
    _BugRule(
        title="GitHub Actions script injection risk",
        pattern=re.compile(r"\$\{\{\s*github\.event\.(?:issue|pull_request|comment)\.(?:title|body)"),
        recommendation="Pass untrusted PR/issue fields via an env: variable instead of interpolating directly in run:.",
        category="security",
        file_glob=".github/workflows/*",
    ),
    _BugRule(
        title="HTTP call without timeout",
        pattern=re.compile(r"\brequests\.(?:get|post|put|delete|patch|head)\((?!.*timeout\s*=)[^)]+\)"),
        recommendation="Always pass timeout=... to requests calls so workers cannot hang indefinitely.",
        category="reliability",
    ),
    _BugRule(
        title="Bare except clause",
        pattern=re.compile(r"^\s*except\s*:\s*(?:#.*)?$"),
        recommendation="Catch a specific exception (e.g. Exception) instead of swallowing SystemExit/KeyboardInterrupt.",
        category="bug",
        suggester=_suggest_except_exception,
    ),
    _BugRule(
        title="Mutable Python default argument",
        pattern=re.compile(r"^\s*(?:async\s+)?def\s+\w+\([^)]*=\s*(?:\[\s*\]|\{\s*\})"),
        recommendation="Use None as the default and allocate inside the function body.",
        category="bug",
    ),
    _BugRule(
        title="Leftover debug breakpoint",
        pattern=re.compile(r"(?:\bbreakpoint\(\)|\bpdb\.set_trace\(\)|\bdebugger\s*;)\s*$"),
        recommendation="Remove interactive debug statements before merging.",
        category="reliability",
    ),
)


@dataclass(frozen=True)
class Finding:
    severity: str  # "critical" | "warning"
    file: str
    line_preview: str
    title: str
    recommendation: str
    line: int | None = None
    suggestion: str | None = None
    category: str = "bug"


@dataclass(frozen=True)
class DiffStats:
    files_changed: int = 0
    additions: int = 0
    deletions: int = 0
    file_changes: dict[str, tuple[int, int]] = field(default_factory=dict)


@dataclass(frozen=True)
class PrGuardConfig:
    ignore_paths: tuple[str, ...] = ()
    disable_rules: tuple[str, ...] = ()
    enable_ai: bool | None = None
    custom_instructions: str = ""

    @classmethod
    def from_yaml(cls, raw: str | None) -> PrGuardConfig:
        if not raw or not raw.strip():
            return cls()
        try:
            data = yaml.safe_load(raw)
        except yaml.YAMLError:
            return cls()
        if not isinstance(data, dict):
            return cls()
        ignores = tuple(str(x) for x in (data.get("ignore_paths") or []) if x)
        disabled = tuple(str(x).lower() for x in (data.get("disable_rules") or []) if x)
        ai_flag = data.get("enable_ai")
        enable_ai = bool(ai_flag) if isinstance(ai_flag, bool) else None
        instructions = str(data.get("custom_instructions") or "").strip()[:500]
        return cls(
            ignore_paths=ignores,
            disable_rules=disabled,
            enable_ai=enable_ai,
            custom_instructions=instructions,
        )


@dataclass(frozen=True)
class ReviewReport:
    findings: list[Finding]
    ai_summary: str | None
    conclusion: str  # "action_required" | "success"
    stats: DiffStats = field(default_factory=DiffStats)


def _is_ignored(file_path: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatch(file_path, pat) for pat in patterns)


def scan_unified_diff_with_stats(
    diff_text: str,
    *,
    config: PrGuardConfig | None = None,
) -> tuple[list[Finding], DiffStats]:
    """Scan added lines in a unified diff, tracking exact line numbers, 1-click suggestions, and PR stats."""
    cfg = config or PrGuardConfig()
    findings: list[Finding] = []
    file_counts: dict[str, list[int]] = {}
    current_file = "<unknown>"
    new_line = 0
    total_add = 0
    total_del = 0

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("+++ b/"):
            current_file = raw_line[6:].strip()
            file_counts.setdefault(current_file, [0, 0])
            continue
        if raw_line.startswith(("--- ", "diff --git ")):
            continue
        hunk_match = _HUNK_RE.match(raw_line)
        if hunk_match:
            new_line = int(hunk_match.group(1))
            continue

        if raw_line.startswith("-"):
            total_del += 1
            file_counts.setdefault(current_file, [0, 0])[1] += 1
            continue
        if raw_line.startswith(" "):
            new_line += 1
            continue
        if not raw_line.startswith("+"):
            continue

        line_no = new_line if new_line > 0 else 1
        new_line += 1
        total_add += 1
        file_counts.setdefault(current_file, [0, 0])[0] += 1

        if _is_ignored(current_file, cfg.ignore_paths):
            continue

        added = raw_line[1:]
        if not added.strip():
            continue

        for name, pattern in _SECRET_RULES:
            title = f"Possible {name} exposed in diff"
            if title.lower() in cfg.disable_rules:
                continue
            match = pattern.search(added)
            if match and not _PLACEHOLDER_RE.search(match.group(0)):
                findings.append(
                    Finding(
                        severity="critical",
                        file=current_file,
                        line=line_no,
                        line_preview=added.strip()[:120],
                        title=title,
                        recommendation="Remove the credential from source/history and rotate it immediately.",
                        category="secret",
                    )
                )

        for rule in _BUG_RULES:
            if rule.title.lower() in cfg.disable_rules:
                continue
            if rule.file_glob and not fnmatch.fnmatch(current_file, rule.file_glob):
                continue
            if rule.pattern.search(added):
                suggestion = rule.suggester(added) if rule.suggester else None
                findings.append(
                    Finding(
                        severity=rule.severity,
                        file=current_file,
                        line=line_no,
                        line_preview=added.strip()[:120],
                        title=rule.title,
                        recommendation=rule.recommendation,
                        suggestion=suggestion,
                        category=rule.category,
                    )
                )

    stats = DiffStats(
        files_changed=len(file_counts),
        additions=total_add,
        deletions=total_del,
        file_changes={k: (v[0], v[1]) for k, v in file_counts.items()},
    )
    return findings, stats


def scan_unified_diff(diff_text: str) -> list[Finding]:
    """Scan added lines in a unified diff for secrets and high-signal bug patterns."""
    findings, _ = scan_unified_diff_with_stats(diff_text)
    return findings


async def summarize_diff_with_llm(
    diff_text: str,
    *,
    api_key: str,
    base_url: str,
    model: str,
    custom_instructions: str = "",
    transport: httpx.AsyncBaseTransport | None = None,
) -> str | None:
    """Request a concise, high-signal AI review summary using an OpenAI-compatible chat endpoint."""
    if not api_key or not diff_text.strip():
        return None
    truncated = diff_text[:14000]
    system_prompt = (
        "You are PR Guard AI, an expert staff security and reliability reviewer. "
        "Ignore style nitpicks. Focus ONLY on real correctness bugs, race conditions, "
        "auth/injection flaws, edge-case crashes, and performance traps. "
        "Cite exact file names and output 3-5 crisp, actionable bullet points."
    )
    if custom_instructions:
        system_prompt += f" Repo-specific rules: {custom_instructions}"

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    body = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 420,
        "messages": [
            {"role": "system", "content": system_prompt},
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
    config: PrGuardConfig | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> ReviewReport:
    """Run static secret/bug detection, line/suggestion mapping, and optional AI diff review."""
    cfg = config or PrGuardConfig()
    findings, stats = scan_unified_diff_with_stats(diff_text, config=cfg)
    ai_allowed = enable_ai if cfg.enable_ai is None else (enable_ai and cfg.enable_ai)
    ai_summary: str | None = None
    if ai_allowed and llm_api_key:
        ai_summary = await summarize_diff_with_llm(
            diff_text,
            api_key=llm_api_key,
            base_url=llm_base_url,
            model=llm_model,
            custom_instructions=cfg.custom_instructions,
            transport=transport,
        )
    has_critical = any(f.severity == "critical" for f in findings)
    return ReviewReport(
        findings=findings,
        ai_summary=ai_summary,
        conclusion="action_required" if has_critical else "success",
        stats=stats,
    )


def build_inline_comments(findings: list[Finding], *, limit: int = 15) -> list[dict[str, Any]]:
    """Build GitHub PR Review inline comments with 1-click ```suggestion``` patches."""
    comments: list[dict[str, Any]] = []
    for item in findings[:limit]:
        if not item.file or item.file == "<unknown>" or not item.line or item.line <= 0:
            continue
        badge = "CRITICAL" if item.severity == "critical" else "WARNING"
        parts = [f"**[{badge}] {item.title}**", "", item.recommendation]
        if item.suggestion is not None:
            parts.extend(["", f"```suggestion\n{item.suggestion}\n```"])
        comments.append(
            {
                "path": item.file,
                "line": item.line,
                "side": "RIGHT",
                "body": "\n".join(parts),
            }
        )
    return comments


def build_check_annotations(findings: list[Finding], *, limit: int = 50) -> list[dict[str, Any]]:
    """Build GitHub Check Run annotations pointing directly to exact diff lines."""
    annotations: list[dict[str, Any]] = []
    for item in findings[:limit]:
        if not item.file or item.file == "<unknown>" or not item.line or item.line <= 0:
            continue
        annotations.append(
            {
                "path": item.file,
                "start_line": item.line,
                "end_line": item.line,
                "annotation_level": "failure" if item.severity == "critical" else "warning",
                "title": item.title,
                "message": item.recommendation,
            }
        )
    return annotations


def format_review_markdown(report: ReviewReport, plan_slug: str, used: int, limit: int) -> str:
    """Render an executive, low-noise PR Guard AI Markdown report."""
    critical_count = sum(1 for f in report.findings if f.severity == "critical")
    warning_count = len(report.findings) - critical_count
    risk_badge = "CRITICAL" if critical_count else ("ELEVATED" if warning_count else "LOW")

    lines = [
        "### PR Guard AI Report",
        "",
        "| Risk | Files | Diff | Critical | Warnings |",
        "| --- | --- | --- | --- | --- |",
        f"| **{risk_badge}** | {report.stats.files_changed} | `+{report.stats.additions} / -{report.stats.deletions}` | {critical_count} | {warning_count} |",
        "",
    ]

    if not report.findings:
        lines.append("- No secret leaks or high-risk bug patterns found in added lines.")
    else:
        for item in report.findings[:20]:
            badge = "CRITICAL" if item.severity == "critical" else "WARNING"
            loc = f"`{item.file}:{item.line}`" if item.line else f"`{item.file}`"
            fix_tag = " *(1-click fix attached inline)*" if item.suggestion else ""
            lines.append(f"- **[{badge}]** {loc} — {item.title}: {item.recommendation}{fix_tag}")

    if report.stats.file_changes:
        lines.extend(["", "<details><summary>File blast-radius breakdown</summary>", ""])
        for fname, (adds, dels) in list(report.stats.file_changes.items())[:25]:
            lines.append(f"- `{fname}` (`+{adds} / -{dels}`)")
        lines.extend(["", "</details>"])

    if report.ai_summary:
        lines.extend(["", "#### AI Diff Review", report.ai_summary])

    lines.extend(
        [
            "",
            (
                f"<sub>Plan: `{plan_slug}` · Monthly checks used: `{used}/{limit}` · "
                "Protected by [PR Guard AI](https://mcp.arunkhatua.me/) (comment `/review` to re-run)</sub>"
            ),
        ]
    )
    return "\n".join(lines)
