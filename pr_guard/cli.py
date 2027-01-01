"""Zero-key standalone CLI and pre-commit scanner for PR Guard AI."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .analyzer import PrGuardConfig, detect_pr_signals, scan_unified_diff_with_stats


def _read_git_diff(staged: bool, base_ref: str | None) -> str:
    cmd = ["git", "diff", "--unified=3"]
    if staged:
        cmd.append("--cached")
    elif base_ref:
        cmd.append(f"{base_ref}...HEAD")
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return proc.stdout if proc.returncode == 0 else ""


def run_cli(argv: list[str] | None = None) -> int:
    """Scan local git diffs or patch files using PR Guard AI's 47 deterministic & AST rules."""
    parser = argparse.ArgumentParser(
        prog="pr-guard",
        description="PR Guard AI — fast offline secret, security, IaC, and Python AST scanner",
    )
    sub = parser.add_subparsers(dest="command")

    scan_cmd = sub.add_parser("scan", help="Scan staged, unstaged, or branch git diff")
    scan_cmd.add_argument("--staged", action="store_true", help="Scan staged changes (git diff --cached)")
    scan_cmd.add_argument("--base", default=None, help="Compare base ref..HEAD (e.g. origin/main)")
    scan_cmd.add_argument("--diff-file", default=None, help="Read unified diff from a file path")
    scan_cmd.add_argument("--config", default=".prguard.yml", help="Optional .prguard.yml path")
    scan_cmd.add_argument("--strict", action="store_true", help="Exit 1 on warnings as well as critical secrets")
    scan_cmd.add_argument("--json", action="store_true", help="Output findings as JSON")

    args = parser.parse_args(argv)
    if args.command not in {"scan", None}:
        parser.print_help()
        return 2

    staged = getattr(args, "staged", False)
    base_ref = getattr(args, "base", None)
    diff_file = getattr(args, "diff_file", None)
    cfg_path = Path(getattr(args, "config", ".prguard.yml"))
    strict = getattr(args, "strict", False)
    as_json = getattr(args, "json", False)

    if diff_file:
        diff_text = Path(diff_file).read_text(encoding="utf-8")
    else:
        diff_text = _read_git_diff(staged=staged, base_ref=base_ref)
        if not staged and not base_ref and not diff_text.strip():
            diff_text = _read_git_diff(staged=True, base_ref=None)

    raw_cfg = cfg_path.read_text(encoding="utf-8") if cfg_path.exists() else None
    repo_cfg = PrGuardConfig.from_yaml(raw_cfg)
    findings, stats = scan_unified_diff_with_stats(diff_text, config=repo_cfg)
    signals = detect_pr_signals(stats)

    if as_json:
        payload = {
            "files_changed": stats.files_changed,
            "additions": stats.additions,
            "size_label": signals.size_label,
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
                for f in findings
            ],
        }
        print(json.dumps(payload, indent=2))
    else:
        print(
            f"PR Guard AI: scanned {stats.files_changed} file(s), "
            f"+{stats.additions}/-{stats.deletions} ({signals.size_label}) -> {len(findings)} finding(s)"
        )
        for item in findings:
            loc = f"{item.file}:{item.line}" if item.line else item.file
            print(f"[{item.severity.upper()}] {loc} — {item.title}: {item.recommendation}")

    has_critical = any(f.severity == "critical" for f in findings)
    if has_critical or (strict and findings):
        return 1
    return 0


def main() -> None:
    """Entry point for console script."""
    raise SystemExit(run_cli())


if __name__ == "__main__":
    main()
