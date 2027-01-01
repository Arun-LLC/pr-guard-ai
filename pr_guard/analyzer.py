"""Multi-language secret/security/bug scanner, deterministic Python AST engine, 1-click fixes, and Mermaid graphs."""

from __future__ import annotations

import ast
import fnmatch
import re
import textwrap
from dataclasses import dataclass, field
from typing import Any

import httpx
import yaml

REPORT_MARKER = "<!-- pr-guard-ai-report -->"
_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
_PLACEHOLDER_RE = re.compile(r"(?i)(example|placeholder|dummy|your[_-]?key|xxxx{3,}|0000{3,}|localhost|127\.0\.0\.1)")
_NON_PROD_HTTP_RE = re.compile(r"(?i)http://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|w3\.org|schemas\.|example\.)")
_CODE_EXTS = (".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".rb", ".php")
_TEST_FILE_RE = re.compile(r"(?i)(?:^|/)(?:tests?|__tests__|spec)/|(?:\.|_)(?:test|spec)\.[a-z0-9]+$")
_SENSITIVE_FILE_RE = re.compile(
    r"(?i)(?:^|/)(?:dockerfile|docker-compose.*\.ya?ml|pyproject\.toml|package\.json|requirements.*\.txt|\.env.*)|"
    r"(?:\.sql|migrations/|\.github/workflows/)"
)

_SECRET_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("AWS Access Key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub Token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("OpenAI / Anthropic Key", re.compile(r"\bsk-(?:ant-|proj-|or-v1-)?[A-Za-z0-9_-]{32,}\b")),
    ("Stripe Live Key", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{20,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("SendGrid API Key", re.compile(r"\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b")),
    ("Twilio API Key", re.compile(r"\bSK[0-9a-fA-F]{32}\b")),
    ("npm Access Token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    ("PyPI API Token", re.compile(r"\bpypi-[A-Za-z0-9_-]{50,}\b")),
    ("Hugging Face Token", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b")),
    ("Slack Token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("Hardcoded JWT Token", re.compile(r"\beyJ[A-Za-z0-9_-]{12,}\.eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\b")),
    ("Private Key Header", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
    (
        "Database Credentials in URI",
        re.compile(r"(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis):\/\/[^:\s\"']+:[^@\s\"']+@[^\s\"']+"),
    ),
    (
        "Hardcoded Secret Assignment",
        re.compile(
            r"(?i)\b(?:SECRET_KEY|JWT_SECRET|API_SECRET|DB_PASSWORD)\s*=\s*[\"'][A-Za-z0-9_!@#$%^&*+=./-]{16,}[\"']"
        ),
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


def _suggest_https_url(line: str) -> str | None:
    if _NON_PROD_HTTP_RE.search(line):
        return None
    updated = re.sub(r"http://", "https://", line, count=1)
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
        title="OS command execution via os.system",
        pattern=re.compile(r"\bos\.system\s*\("),
        recommendation="Prefer subprocess.run([...], shell=False) over os.system() to avoid shell injection.",
        category="security",
    ),
    _BugRule(
        title="JS/TS command injection risk",
        pattern=re.compile(r"\b(?:child_process\.)?exec(?:Sync)?\s*\(\s*(?:`[^`]*\$\{|[^)]*\+)"),
        recommendation="Use execFile/spawn with an argument array instead of interpolating into exec().",
        category="security",
    ),
    _BugRule(
        title="Dynamic JS Function constructor",
        pattern=re.compile(r"\bnew\s+Function\s*\("),
        recommendation="Avoid new Function() on dynamic strings; it is equivalent to eval().",
        category="security",
    ),
    _BugRule(
        title="Go shell execution risk",
        pattern=re.compile(r'\bexec\.Command\s*\(\s*"(?:sh|bash)"\s*,\s*"-c"'),
        recommendation="Pass the executable and arguments directly to exec.Command instead of wrapping in sh -c.",
        category="security",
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
        title="Insecure plain HTTP URL",
        pattern=re.compile(r"http://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"),
        recommendation="Use HTTPS instead of unencrypted HTTP for external endpoints.",
        category="security",
        suggester=_suggest_https_url,
    ),
    _BugRule(
        title="GitHub Actions script injection risk",
        pattern=re.compile(r"\$\{\{\s*github\.event\.(?:issue|pull_request|comment)\.(?:title|body)"),
        recommendation="Pass untrusted PR/issue fields via an env: variable instead of interpolating directly in run:.",
        category="security",
        file_glob=".github/workflows/*",
    ),
    _BugRule(
        title="Permissive chmod 777",
        pattern=re.compile(r"\bchmod\s+(?:-R\s+)?777\b"),
        recommendation="Avoid world-writable permissions (777); grant least-privilege modes such as 750 or 640.",
        category="security",
    ),
    _BugRule(
        title="Unverified remote pipe-to-shell",
        pattern=re.compile(r"\b(?:curl|wget)\b[^|\n]+\|\s*(?:sh|bash)\b"),
        recommendation="Download, verify checksum/signature, and inspect scripts rather than piping curl directly into sh.",
        category="security",
    ),
    _BugRule(
        title="Container running as root user",
        pattern=re.compile(r"^\s*USER\s+root\s*$"),
        recommendation="Run container workloads with a non-root USER for defense-in-depth.",
        category="security",
        file_glob="*Dockerfile*",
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
    _BugRule(
        title="Git conflict marker committed",
        pattern=re.compile(r"^(?:<{7}\s+\S+|>{7}\s+\S+)"),
        recommendation="Resolve leftover merge conflict markers before merging.",
        category="bug",
        severity="critical",
    ),
    _BugRule(
        title="Node TLS verification disabled",
        pattern=re.compile(r"(?:NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*[\"']?0\b|rejectUnauthorized\s*:\s*false\b)"),
        recommendation="Keep Node TLS certificate verification enabled to prevent MITM attacks.",
        category="security",
        suggester=lambda ln: re.sub(r"rejectUnauthorized\s*:\s*false", "rejectUnauthorized: true", ln)
        if "rejectUnauthorized" in ln
        else None,
    ),
    _BugRule(
        title="Unpinned Dockerfile base image",
        pattern=re.compile(r"^\s*FROM\s+(?!scratch\b)[^\s:@]+(?::latest)?(?:\s+AS\s+\S+)?\s*$", re.IGNORECASE),
        recommendation="Pin Dockerfile FROM images to a specific version tag or @sha256 digest.",
        category="security",
        file_glob="*Dockerfile*",
    ),
    _BugRule(
        title="Mutable branch ref in GitHub Action",
        pattern=re.compile(r"\buses:\s*[^\s@]+@(?:main|master|HEAD)\b"),
        recommendation="Pin third-party GitHub Actions to a commit SHA or version tag instead of a moving branch.",
        category="security",
        file_glob=".github/workflows/*",
    ),
    _BugRule(
        title="Unpinned package.json dependency",
        pattern=re.compile(r'"[^"]+"\s*:\s*"(?:\*|latest)"'),
        recommendation="Pin package.json dependencies to a specific semver range instead of * or latest.",
        category="reliability",
        file_glob="*package.json",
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
    file_symbols: dict[str, tuple[str, ...]] = field(default_factory=dict)


@dataclass(frozen=True)
class PRSignals:
    size_label: str = "XS"
    est_minutes: int = 1
    missing_tests: bool = False
    sensitive_files: tuple[str, ...] = ()


@dataclass(frozen=True)
class PrGuardConfig:
    ignore_paths: tuple[str, ...] = ()
    disable_rules: tuple[str, ...] = ()
    enable_ai: bool | None = None
    auto_label: bool = True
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
        label_flag = data.get("auto_label")
        auto_label = bool(label_flag) if isinstance(label_flag, bool) else True
        instructions = str(data.get("custom_instructions") or "").strip()[:500]
        return cls(
            ignore_paths=ignores,
            disable_rules=disabled,
            enable_ai=enable_ai,
            auto_label=auto_label,
            custom_instructions=instructions,
        )


@dataclass(frozen=True)
class ReviewReport:
    findings: list[Finding]
    ai_summary: str | None
    conclusion: str  # "action_required" | "success"
    stats: DiffStats = field(default_factory=DiffStats)
    signals: PRSignals = field(default_factory=PRSignals)


def classify_pr_size(additions: int, deletions: int = 0) -> tuple[str, int]:
    """Estimate PR size label (XS..XL) and reviewer time in minutes."""
    churn = additions + deletions
    if churn <= 25:
        return "XS", 2
    if churn <= 100:
        return "S", 5
    if churn <= 300:
        return "M", 12
    if churn <= 700:
        return "L", 25
    return "XL", 40


def detect_pr_signals(stats: DiffStats) -> PRSignals:
    """Compute test-coverage guard and sensitive-ops alerts from diff statistics."""
    size_label, est_minutes = classify_pr_size(stats.additions, stats.deletions)
    prod_additions = 0
    has_test_changes = False
    sensitive: list[str] = []

    for path, (adds, _) in stats.file_changes.items():
        if _SENSITIVE_FILE_RE.search(path):
            sensitive.append(path)
        if _TEST_FILE_RE.search(path):
            has_test_changes = True
        elif path.lower().endswith(_CODE_EXTS):
            prod_additions += adds

    missing_tests = prod_additions >= 15 and not has_test_changes
    return PRSignals(
        size_label=size_label,
        est_minutes=est_minutes,
        missing_tests=missing_tests,
        sensitive_files=tuple(sensitive[:10]),
    )


def _is_ignored(file_path: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatch.fnmatch(file_path, pat) for pat in patterns)


def _is_string_formatted_expr(node: ast.AST) -> bool:
    """Return True when an AST expression builds a string via f-string, +, %, or .format."""
    if isinstance(node, ast.JoinedStr):
        return True
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        left_str = isinstance(node.left, ast.Constant) and isinstance(node.left.value, str)
        right_str = isinstance(node.right, ast.Constant) and isinstance(node.right.value, str)
        return left_str or right_str or isinstance(node.left, ast.JoinedStr)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        val = node.func.value
        return isinstance(val, ast.Constant) and isinstance(val.value, str)
    return False


def _call_dotted_name(node: ast.AST) -> str:
    parts: list[str] = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    return ".".join(reversed(parts))


def _taint_sink_kind(call: ast.Call) -> str | None:
    if isinstance(call.func, ast.Attribute):
        if call.func.attr in {"execute", "executemany"}:
            return "SQL"
        dotted = _call_dotted_name(call.func)
        if dotted == "os.system" or dotted.startswith("subprocess."):
            return "command"
    elif isinstance(call.func, ast.Name) and call.func.id in {"eval", "exec"}:
        return "code"
    return None


def _is_blocking_in_async(dotted_call: str) -> bool:
    if dotted_call in {"time.sleep", "urllib.request.urlopen"}:
        return True
    if dotted_call.startswith("requests.") and dotted_call.split(".", 1)[1] in {
        "get",
        "post",
        "put",
        "delete",
        "patch",
        "head",
        "request",
    }:
        return True
    return dotted_call.startswith("subprocess.") and dotted_call.split(".", 1)[1] in {
        "run",
        "call",
        "check_call",
        "check_output",
        "Popen",
    }


def _analyze_python_ast_tree(
    file_path: str,
    tree: ast.Module,
    line_lookup: list[int],
    source_lines: list[str],
    added_lines: set[int],
    disable_rules: tuple[str, ...],
) -> tuple[list[Finding], list[str]]:
    """Run deterministic AST rules and symbol extraction on a parsed Python AST."""
    findings: list[Finding] = []
    symbols: list[str] = []

    def _real_line(ast_lineno: int) -> int:
        idx = ast_lineno - 1
        if 0 <= idx < len(line_lookup):
            return line_lookup[idx]
        return ast_lineno

    def _preview(ast_lineno: int) -> str:
        idx = ast_lineno - 1
        if 0 <= idx < len(source_lines):
            return source_lines[idx].strip()[:120]
        return ""

    def _emit(
        ast_lineno: int,
        title: str,
        recommendation: str,
        *,
        category: str = "bug",
        severity: str = "warning",
    ) -> None:
        if title.lower() in disable_rules:
            return
        real_line = _real_line(ast_lineno)
        if added_lines and real_line not in added_lines:
            return
        findings.append(
            Finding(
                severity=severity,
                file=file_path,
                line=real_line,
                line_preview=_preview(ast_lineno),
                title=title,
                recommendation=recommendation,
                category=category,
            )
        )

    def _check_stmt_block(stmts: list[ast.stmt]) -> None:
        terminated = False
        for stmt in stmts:
            if terminated:
                _emit(
                    stmt.lineno,
                    "Unreachable code after terminal statement",
                    "Remove dead code after return/raise/break/continue or fix control flow.",
                    category="bug",
                )
                break
            if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                terminated = True

    def _scan_scope(stmts: list[ast.stmt], *, in_async: bool) -> None:
        tainted_vars: set[str] = set()

        def _visit_expr_nodes(root: ast.AST) -> None:
            for sub in ast.walk(root):
                if isinstance(sub, ast.Call):
                    sink = _taint_sink_kind(sub)
                    if sink and sub.args:
                        arg0 = sub.args[0]
                        if isinstance(arg0, ast.Name) and arg0.id in tainted_vars:
                            _emit(
                                sub.lineno,
                                "AST taint flow into dangerous sink",
                                f"Dynamic string variable `{arg0.id}` flows into {sink} sink; parameterize or sanitize inputs.",
                                category="security",
                            )
                    if in_async:
                        dotted = _call_dotted_name(sub.func)
                        if _is_blocking_in_async(dotted):
                            _emit(
                                sub.lineno,
                                "Blocking I/O inside async function",
                                f"`{dotted}()` blocks the asyncio event loop; use an async client or asyncio.to_thread().",
                                category="reliability",
                            )
                elif isinstance(sub, ast.Dict):
                    seen_keys: set[tuple[type[Any], Any]] = set()
                    for key_node in sub.keys:
                        if isinstance(key_node, ast.Constant):
                            sig = (type(key_node.value), key_node.value)
                            if sig in seen_keys:
                                _emit(
                                    key_node.lineno,
                                    "Duplicate dictionary key",
                                    f"Duplicate key {key_node.value!r} silently overwrites earlier entry.",
                                    category="bug",
                                )
                            seen_keys.add(sig)

        def _walk_stmt_list(block: list[ast.stmt]) -> None:
            _check_stmt_block(block)
            for stmt in block:
                if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    start = _real_line(stmt.lineno)
                    end = _real_line(stmt.end_lineno or stmt.lineno)
                    if not added_lines or any(start <= ln <= end for ln in added_lines):
                        prefix = "cls" if isinstance(stmt, ast.ClassDef) else "fn"
                        label = f"{prefix}:{stmt.name}" if isinstance(stmt, ast.ClassDef) else f"{stmt.name}()"
                        if label not in symbols and len(symbols) < 6:
                            symbols.append(label)
                    if isinstance(stmt, ast.ClassDef):
                        _walk_stmt_list(stmt.body)
                    else:
                        _scan_scope(stmt.body, in_async=isinstance(stmt, ast.AsyncFunctionDef))
                    continue

                if isinstance(stmt, ast.Assign):
                    if _is_string_formatted_expr(stmt.value):
                        for target in stmt.targets:
                            if isinstance(target, ast.Name):
                                tainted_vars.add(target.id)
                    else:
                        for target in stmt.targets:
                            if isinstance(target, ast.Name):
                                tainted_vars.discard(target.id)
                    _visit_expr_nodes(stmt.value)
                elif isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name):
                    if _is_string_formatted_expr(stmt.value):
                        tainted_vars.add(stmt.target.id)
                    _visit_expr_nodes(stmt.value)
                elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
                    if isinstance(stmt.target, ast.Name):
                        if _is_string_formatted_expr(stmt.value):
                            tainted_vars.add(stmt.target.id)
                        else:
                            tainted_vars.discard(stmt.target.id)
                    _visit_expr_nodes(stmt.value)
                else:
                    _visit_expr_nodes(stmt)

                if isinstance(stmt, ast.If):
                    seen_conds = {ast.dump(stmt.test, annotate_fields=False)}
                    _walk_stmt_list(stmt.body)
                    cur_else = stmt.orelse
                    while len(cur_else) == 1 and isinstance(cur_else[0], ast.If):
                        elif_node = cur_else[0]
                        cond_dump = ast.dump(elif_node.test, annotate_fields=False)
                        if cond_dump in seen_conds:
                            _emit(
                                elif_node.lineno,
                                "Duplicate conditional branch",
                                "This elif condition matches an earlier branch and can never execute.",
                                category="bug",
                            )
                        seen_conds.add(cond_dump)
                        _walk_stmt_list(elif_node.body)
                        cur_else = elif_node.orelse
                    if cur_else:
                        _walk_stmt_list(cur_else)
                elif isinstance(stmt, (ast.For, ast.AsyncFor, ast.While)):
                    _walk_stmt_list(stmt.body)
                    if stmt.orelse:
                        _walk_stmt_list(stmt.orelse)
                elif isinstance(stmt, (ast.With, ast.AsyncWith)):
                    _walk_stmt_list(stmt.body)
                elif isinstance(stmt, ast.Try):
                    _walk_stmt_list(stmt.body)
                    for handler in stmt.handlers:
                        all_noop = bool(handler.body) and all(
                            isinstance(s, ast.Pass)
                            or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))
                            for s in handler.body
                        )
                        if all_noop and handler.type is not None:
                            _emit(
                                handler.lineno,
                                "Silent exception handler swallows errors",
                                "Log, handle, or re-raise exceptions instead of silently suppressing them.",
                                category="reliability",
                            )
                        _walk_stmt_list(handler.body)
                    if stmt.orelse:
                        _walk_stmt_list(stmt.orelse)
                    if stmt.finalbody:
                        _walk_stmt_list(stmt.finalbody)

        _walk_stmt_list(stmts)

    _scan_scope(tree.body, in_async=False)
    return findings, symbols


def _analyze_python_source(
    file_path: str,
    source_text: str,
    added_lines: set[int],
    *,
    disable_rules: tuple[str, ...] = (),
) -> tuple[list[Finding], list[str]]:
    try:
        tree = ast.parse(source_text)
    except SyntaxError:
        return [], []
    lines = source_text.splitlines()
    lookup = list(range(1, len(lines) + 1))
    return _analyze_python_ast_tree(file_path, tree, lookup, lines, added_lines, disable_rules)


def _analyze_python_diff_blocks(
    file_path: str,
    blocks: list[list[tuple[int, str]]],
    *,
    disable_rules: tuple[str, ...] = (),
) -> tuple[list[Finding], list[str]]:
    all_findings: list[Finding] = []
    all_symbols: list[str] = []
    for block in blocks:
        if not block:
            continue
        raw = "\n".join(line for _, line in block)
        dedented = textwrap.dedent(raw)
        try:
            tree = ast.parse(dedented)
        except SyntaxError:
            continue
        lookup = [ln for ln, _ in block]
        added_set = set(lookup)
        findings, syms = _analyze_python_ast_tree(
            file_path,
            tree,
            lookup,
            dedented.splitlines(),
            added_set,
            disable_rules,
        )
        all_findings.extend(findings)
        for sym in syms:
            if sym not in all_symbols and len(all_symbols) < 6:
                all_symbols.append(sym)
    return all_findings, all_symbols


def scan_unified_diff_with_stats(
    diff_text: str,
    *,
    config: PrGuardConfig | None = None,
    full_sources: dict[str, str] | None = None,
) -> tuple[list[Finding], DiffStats]:
    """Scan added lines in a unified diff, tracking line numbers, 1-click fixes, AST bugs, and symbols."""
    cfg = config or PrGuardConfig()
    findings: list[Finding] = []
    file_counts: dict[str, list[int]] = {}
    py_added_lines: dict[str, set[int]] = {}
    py_blocks: dict[str, list[list[tuple[int, str]]]] = {}
    current_file = "<unknown>"
    new_line = 0
    total_add = 0
    total_del = 0
    in_py_block = False

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("+++ b/"):
            current_file = raw_line[6:].strip()
            file_counts.setdefault(current_file, [0, 0])
            in_py_block = False
            continue
        if raw_line.startswith(("--- ", "diff --git ")):
            in_py_block = False
            continue
        hunk_match = _HUNK_RE.match(raw_line)
        if hunk_match:
            new_line = int(hunk_match.group(1))
            in_py_block = False
            continue

        if raw_line.startswith("-"):
            total_del += 1
            file_counts.setdefault(current_file, [0, 0])[1] += 1
            in_py_block = False
            continue
        if raw_line.startswith(" "):
            new_line += 1
            in_py_block = False
            continue
        if not raw_line.startswith("+"):
            in_py_block = False
            continue

        line_no = new_line if new_line > 0 else 1
        new_line += 1
        total_add += 1
        file_counts.setdefault(current_file, [0, 0])[0] += 1

        if _is_ignored(current_file, cfg.ignore_paths):
            in_py_block = False
            continue

        added = raw_line[1:]
        if current_file.endswith(".py"):
            py_added_lines.setdefault(current_file, set()).add(line_no)
            blocks = py_blocks.setdefault(current_file, [])
            if not in_py_block or not blocks:
                blocks.append([])
                in_py_block = True
            blocks[-1].append((line_no, added))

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

    file_symbols: dict[str, tuple[str, ...]] = {}
    sources_map = full_sources or {}
    for py_file, added_set in py_added_lines.items():
        if py_file in sources_map:
            ast_findings, syms = _analyze_python_source(
                py_file,
                sources_map[py_file],
                added_set,
                disable_rules=cfg.disable_rules,
            )
        else:
            ast_findings, syms = _analyze_python_diff_blocks(
                py_file,
                py_blocks.get(py_file, []),
                disable_rules=cfg.disable_rules,
            )
        findings.extend(ast_findings)
        if syms:
            file_symbols[py_file] = tuple(syms)

    deduped: list[Finding] = []
    seen_keys: set[tuple[str, int | None, str]] = set()
    for item in findings:
        key = (item.file, item.line, item.title)
        if key not in seen_keys:
            seen_keys.add(key)
            deduped.append(item)

    stats = DiffStats(
        files_changed=len(file_counts),
        additions=total_add,
        deletions=total_del,
        file_changes={k: (v[0], v[1]) for k, v in file_counts.items()},
        file_symbols=file_symbols,
    )
    return deduped, stats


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
    full_sources: dict[str, str] | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> ReviewReport:
    """Run static/AST secret & bug detection, line/suggestion mapping, signals, and optional AI review."""
    cfg = config or PrGuardConfig()
    findings, stats = scan_unified_diff_with_stats(diff_text, config=cfg, full_sources=full_sources)
    signals = detect_pr_signals(stats)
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
        signals=signals,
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


def build_mermaid_diagram(report: ReviewReport) -> str:
    """Build a deterministic Mermaid blast-radius diagram of changed files and AST symbols."""
    if not report.stats.file_changes:
        return ""
    lines = ["```mermaid", "flowchart LR", '  PR["Pull Request Diff"]']
    verdict = "Blocked: Secret Found" if report.conclusion == "action_required" else "Guard Passed"
    lines.append(f'  Gate["{verdict}"]')
    for idx, (fname, (adds, dels)) in enumerate(list(report.stats.file_changes.items())[:8]):
        node = f"F{idx}"
        safe_name = fname.replace('"', "'")
        lines.append(f'  {node}["{safe_name} (+{adds}/-{dels})"]')
        lines.append(f"  PR --> {node}")
        syms = report.stats.file_symbols.get(fname, ())
        if syms:
            for s_idx, sym in enumerate(syms[:3]):
                s_node = f"S{idx}_{s_idx}"
                safe_sym = sym.replace('"', "'")
                lines.append(f'  {s_node}["{safe_sym}"]')
                lines.append(f"  {node} --> {s_node}")
                lines.append(f"  {s_node} --> Gate")
        else:
            lines.append(f"  {node} --> Gate")
    lines.append("```")
    return "\n".join(lines)


def format_review_markdown(report: ReviewReport, plan_slug: str, used: int, limit: int) -> str:
    """Render an executive, low-noise PR Guard AI Markdown report with upsert marker and Mermaid graph."""
    critical_count = sum(1 for f in report.findings if f.severity == "critical")
    warning_count = len(report.findings) - critical_count
    risk_badge = "CRITICAL" if critical_count else ("ELEVATED" if warning_count else "LOW")

    lines = [
        REPORT_MARKER,
        "### PR Guard AI Report",
        "",
        "| Risk | Size | Est. Review | Files | Diff | Critical | Warnings |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        (
            f"| **{risk_badge}** | `{report.signals.size_label}` | ~{report.signals.est_minutes} min | "
            f"{report.stats.files_changed} | `+{report.stats.additions} / -{report.stats.deletions}` | "
            f"{critical_count} | {warning_count} |"
        ),
        "",
    ]

    if report.signals.missing_tests:
        lines.append("- **[TESTS]** Production code changed (`>=15` added lines) without matching test file updates.")
    if report.signals.sensitive_files:
        ops_list = ", ".join(f"`{p}`" for p in report.signals.sensitive_files)
        lines.append(f"- **[OPS/CONFIG]** Sensitive infrastructure/dependency file(s) modified: {ops_list}.")

    if not report.findings:
        lines.append("- No secret leaks or high-risk bug patterns found in added lines.")
    else:
        for item in report.findings[:20]:
            badge = "CRITICAL" if item.severity == "critical" else "WARNING"
            loc = f"`{item.file}:{item.line}`" if item.line else f"`{item.file}`"
            fix_tag = " *(1-click fix attached inline)*" if item.suggestion else ""
            lines.append(f"- **[{badge}]** {loc} — {item.title}: {item.recommendation}{fix_tag}")

    if report.stats.file_changes:
        lines.extend(["", "<details><summary>File &amp; AST symbol blast-radius &amp; Mermaid diagram</summary>", ""])
        for fname, (adds, dels) in list(report.stats.file_changes.items())[:25]:
            syms = report.stats.file_symbols.get(fname, ())
            sym_note = f" — symbols: {', '.join(f'`{s}`' for s in syms)}" if syms else ""
            lines.append(f"- `{fname}` (`+{adds} / -{dels}`){sym_note}")
        mermaid = build_mermaid_diagram(report)
        if mermaid:
            lines.extend(["", mermaid])
        lines.extend(["", "</details>"])

    if report.ai_summary:
        lines.extend(["", "#### AI Diff Review", report.ai_summary])

    lines.extend(
        [
            "",
            (
                f"<sub>Plan: `{plan_slug}` · Monthly checks used: `{used}/{limit}` · "
                "Commands: `/review`, `/security`, `/summary`, `/explain`, `/learn <rule>`, `/help` · "
                "[PR Guard AI](https://mcp.arunkhatua.me/)</sub>"
            ),
        ]
    )
    return "\n".join(lines)


def format_security_markdown(report: ReviewReport) -> str:
    """Render a focused security-only report for `/security` triggers."""
    sec = [f for f in report.findings if f.severity == "critical" or f.category in {"secret", "security"}]
    lines = [REPORT_MARKER, "### PR Guard AI — Focused Security Audit", ""]
    if not sec:
        lines.append("- No exposed secrets or security sinks found in added diff lines.")
    else:
        for item in sec[:25]:
            badge = "CRITICAL" if item.severity == "critical" else "SECURITY"
            loc = f"`{item.file}:{item.line}`" if item.line else f"`{item.file}`"
            lines.append(f"- **[{badge}]** {loc} — {item.title}: {item.recommendation}")
    return "\n".join(lines)


def format_summary_markdown(report: ReviewReport) -> str:
    """Render a concise PR walkthrough & Mermaid impact graph for `/summary` triggers."""
    lines = [
        REPORT_MARKER,
        "### PR Guard AI — Walkthrough & Blast Radius",
        "",
        (
            f"- **Size**: `{report.signals.size_label}` (~{report.signals.est_minutes} min review) · "
            f"**Files**: {report.stats.files_changed} (`+{report.stats.additions} / -{report.stats.deletions}`)"
        ),
    ]
    if report.signals.missing_tests:
        lines.append("- **Test Guard**: Production changes detected without test file updates.")
    if report.signals.sensitive_files:
        ops_list = ", ".join(f"`{p}`" for p in report.signals.sensitive_files)
        lines.append(f"- **Sensitive Files**: {ops_list}")
    mermaid = build_mermaid_diagram(report)
    if mermaid:
        lines.extend(["", mermaid])
    if report.ai_summary:
        lines.extend(["", "#### AI Architectural Notes", report.ai_summary])
    return "\n".join(lines)


def format_explain_markdown(report: ReviewReport) -> str:
    """Render a file-by-file, symbol-by-symbol walkthrough for `/explain` triggers."""
    lines = [
        REPORT_MARKER,
        "### PR Guard AI — Code Walkthrough & AST Breakdown",
        "",
        (
            f"Modified **{report.stats.files_changed}** file(s) "
            f"(`+{report.stats.additions} / -{report.stats.deletions}`, size `{report.signals.size_label}`):"
        ),
        "",
    ]
    for fname, (adds, dels) in list(report.stats.file_changes.items())[:20]:
        syms = report.stats.file_symbols.get(fname, ())
        sym_text = f" · Symbols: {', '.join(f'`{s}`' for s in syms)}" if syms else ""
        file_findings = [f for f in report.findings if f.file == fname]
        note = f" · `{len(file_findings)}` check(s)" if file_findings else " · clean"
        lines.append(f"- **`{fname}`** (`+{adds} / -{dels}`){sym_text}{note}")
    if report.ai_summary:
        lines.extend(["", "#### Detailed Explanation", report.ai_summary])
    return "\n".join(lines)


def format_help_markdown() -> str:
    """Render PR Guard AI command & .prguard.yml reference for `/help` triggers."""
    return (
        "### PR Guard AI Commands & Config\n\n"
        "- `/review` or `@pr-guard` — Re-run full security, AST, inline auto-fix, and AI review\n"
        "- `/security` — Run focused secret & security vulnerability audit\n"
        "- `/summary` — Post PR size estimate, test-guard status, and Mermaid impact diagram\n"
        "- `/explain` — Walkthrough of changed files and AST-extracted functions/classes\n"
        "- `/learn <rule>` — Save a persistent repository review preference (or `/learnings clear`)\n"
        "- `/help` — Show this help message\n\n"
        "Configure per repo with `.prguard.yml` "
        "(`ignore_paths`, `disable_rules`, `enable_ai`, `auto_label`, `custom_instructions`). "
        "Docs: https://mcp.arunkhatua.me/docs.html"
    )


def compute_pr_labels(report: ReviewReport) -> list[str]:
    """Compute automatic PR labels from diff size, security severity, and test guard."""
    labels = [f"size/{report.signals.size_label}"]
    if any(f.severity == "critical" or f.category in {"secret", "security"} for f in report.findings):
        labels.append("security-risk")
    if report.signals.missing_tests:
        labels.append("needs-tests")
    return labels


def apply_learnings_to_config(cfg: PrGuardConfig, learnings: list[str]) -> PrGuardConfig:
    """Merge persisted repository learnings into PrGuardConfig rule filters and AI instructions."""
    if not learnings:
        return cfg
    disabled = list(cfg.disable_rules)
    notes: list[str] = [cfg.custom_instructions] if cfg.custom_instructions else []
    for item in learnings:
        lower = item.lower().strip()
        if lower.startswith(("disable ", "ignore ")):
            rule_name = lower.split(" ", 1)[1].strip()
            if rule_name and rule_name not in disabled:
                disabled.append(rule_name)
        else:
            notes.append(item)
    merged_instructions = "; ".join(n for n in notes if n)[:500]
    return PrGuardConfig(
        ignore_paths=cfg.ignore_paths,
        disable_rules=tuple(disabled),
        enable_ai=cfg.enable_ai,
        auto_label=cfg.auto_label,
        custom_instructions=merged_instructions,
    )


async def answer_thread_question(
    question: str,
    diff_hunk: str,
    parent_body: str,
    *,
    file_path: str,
    api_key: str = "",
    base_url: str = "https://api.openai.com/v1",
    model: str = "gpt-4o-mini",
    custom_instructions: str = "",
    transport: httpx.AsyncBaseTransport | None = None,
) -> str:
    """Answer an inline PR review thread reply using LLM when enabled or deterministic guidance."""
    clean_q = " ".join(question.split()).strip()[:500]
    if api_key and (diff_hunk or parent_body):
        prompt = (
            f"File: {file_path}\n"
            f"Original review note: {parent_body[:800]}\n"
            f"Diff hunk:\n{diff_hunk[:2500]}\n\n"
            f"Developer follow-up: {clean_q}"
        )
        llm_answer = await summarize_diff_with_llm(
            prompt,
            api_key=api_key,
            base_url=base_url,
            model=model,
            custom_instructions=custom_instructions,
            transport=transport,
        )
        if llm_answer:
            return llm_answer

    synthetic_diff = f"diff --git a/{file_path} b/{file_path}\n+++ b/{file_path}\n@@ -1,0 +1,1 @@\n"
    hunk_lines = "\n".join(
        line if line.startswith(("+", "-", " ")) else f"+{line}"
        for line in (diff_hunk or "").splitlines()[:40]
    )
    findings = scan_unified_diff(synthetic_diff + hunk_lines)
    if findings:
        top = findings[0]
        fix_hint = f"\n\nSuggested fix:\n```suggestion\n{top.suggestion}\n```" if top.suggestion else ""
        return (
            f"**{top.title}** in `{file_path}`: {top.recommendation}"
            f"{fix_hint}\n\n"
            "Tip: comment `/learn disable <rule name>` to suppress a rule for this repository."
        )
    return (
        f"Checked `{file_path}` for follow-up (`{clean_q[:80]}`). "
        "No static secret or AST risk remains in this hunk. "
        "Use `/learn <preference>` to store a rule for future reviews, or `/review` to re-scan the full PR."
    )
