# PR Guard AI — 1-Click PR Security & Code Review Guard

[![Install PR Guard AI](https://img.shields.io/badge/GitHub%20App-Install%20in%201%20Click-64e2cb?style=for-the-badge&logo=github)](https://github.com/apps/pr-guard-ai-by-arun-llc/installations/new)
[![Website](https://img.shields.io/badge/Live%20Site-mcp.arunkhatua.me-38bdf8?style=for-the-badge)](https://mcp.arunkhatua.me/)
[![Zero Retention](https://img.shields.io/badge/Code%20Storage-Zero%20Retention-34d399?style=for-the-badge)](https://mcp.arunkhatua.me/privacy.html)

**PR Guard AI** is an open-source GitHub App that inspects every Pull Request diff in milliseconds—catching exposed API secrets, dangerous execution sinks, and bugs with **1-click GitHub `suggestion` auto-fixes**, **inline Check Run annotations**, and **optional staff-grade AI diff review**.

Zero GitHub Actions YAML required. **[Install Free in 1 Click →](https://github.com/apps/pr-guard-ai-by-arun-llc/installations/new)**

---

## Why Developers Pick PR Guard AI Over CodeRabbit & Noisy AI Bots

| Capability | PR Guard AI | Generic AI / CodeRabbit |
| --- | --- | --- |
| **No-Key Deterministic AST Engine (6 Rules)** | Built-in Python `ast` taint tracking, async blocking-call detection, dead code, duplicate `elif`/dict keys & silent error catches in `<50ms` | Requires slow ~3-min LLM pipeline |
| **Supply-Chain, Secrets & Conflict Gate (47 Rules)** | 15 secret types + 26 multi-lang/Docker/CI/conflict-marker/floating-dep detectors + 6 AST checks | Paid tiers for security gating |
| **1-Click `Commit suggestion` Auto-Fixes** | Built-in inline patches (`shell=False`, `yaml.safe_load`, `verify=True`, `rejectUnauthorized: true`, `except Exception:`, `sha256`, `https://`) | Mostly prose suggestions |
| **Auto PR Labels & Symbol Blast Radius** | Auto-applies `size/XS..XL`, `security-risk`, `needs-tests` labels + upserts 1 comment with function-level Mermaid diagram | Appends verbose multi-comment noise per push |
| **Thread Replies + Repo `/learn` Memory** | Reply `@pr-guard` inside any inline review thread or run `/learn <rule>` to store repo preferences | Paid seats for interactive workflows |
| **Offline CLI, Pre-Commit & Docker Self-Host** | Run `pr-guard scan --staged`, install via `.pre-commit-hooks.yaml`, or `docker compose up -d` on your own infra | Enterprise-only self-hosting |
| **Free Tier** | **50 PR scans / month** free forever (all 47 static & AST rules) | Limited trial |

---

## What PR Guard AI Catches Automatically (47 Built-In Rules)

### Critical Secret & Hygiene Gates — 16 Critical Triggers (`action_required`)
- AWS Access Keys (`AKIA...`, `ASIA...`) & Private Key Headers (`-----BEGIN ... PRIVATE KEY-----`)
- GitHub Tokens (`ghp_...`, `gho_...`, `ghs_...`, `github_pat_...`)
- OpenAI / Anthropic / OpenRouter Keys (`sk-...`, `sk-ant-...`)
- Stripe Live Keys (`sk_live_...`, `rk_live_...`), SendGrid (`SG....`), Twilio (`SK...`), npm (`npm_...`), PyPI (`pypi-...`)
- Google API Keys (`AIza...`), Hugging Face (`hf_...`), Slack (`xox...`)
- Database Connection URIs with embedded passwords & hardcoded `SECRET_KEY` / `JWT_SECRET` / JWT tokens (`eyJ...`)
- Leftover Git merge conflict markers (`<<<<<<< ...`, `>>>>>>> ...`)

### Deterministic Python AST Rules — 6 Structural Detectors (No LLM Key Needed)
- **AST Taint Flow into Dangerous Sinks**: catches `q = f"..."` or concatenated strings passed into `.execute()`, `os.system()`, or `subprocess.*()` across lines
- **Blocking I/O Inside `async def`**: flags `time.sleep()`, `requests.*()`, `urlopen()`, and `subprocess.*()` inside asyncio coroutines
- **Silent Exception Swallowing**: catches multi-line `except Exception: pass` handlers suppressing errors silently
- **Unreachable Code**: detects dead statements after `return`, `raise`, `break`, or `continue`
- **Duplicate `if` / `elif` Condition**: flags copy-pasted branch predicates that can never execute
- **Duplicate Dictionary Key**: flags literal keys silently overwriting earlier entries

### Multi-Language, Supply-Chain & IaC Rules — 25 Additional Rules (with 1-Click Suggestions)
- `subprocess.*(..., shell=True)` → auto-suggests `shell=False`
- `yaml.load(...)` without `Loader=` → auto-suggests `yaml.safe_load(...)`
- `verify=False` & Node `rejectUnauthorized: false` / `NODE_TLS_REJECT_UNAUTHORIZED=0` → auto-suggests TLS verification enabled
- `hashlib.md5` / `hashlib.sha1` → auto-suggests `hashlib.sha256`
- Bare `except:` → auto-suggests `except Exception:`
- Plain `http://` remote URLs → auto-suggests `https://`
- `eval()` / `exec()`, `os.system()`, `pickle.load()`, JS `child_process.exec` / `new Function`, Go `exec.Command("sh", "-c")`, SQL string concatenation, DOM XSS (`.innerHTML`, `dangerouslySetInnerHTML`)
- Supply-chain & IaC: unpinned `Dockerfile` `FROM ...:latest`, `USER root`, `chmod 777`, `curl | sh`, unpinned `package.json` (`*` / `latest`), GitHub Actions `@main`/`@master` refs & expression injection
- Missing HTTP `timeout=` on `requests.*`, mutable Python defaults (`=[]` / `={}`), leftover `breakpoint()` / `debugger;`

---

## Slash Commands, Thread Replies & `.prguard.yml`

Comment on any PR or reply inline inside a review thread:
- `/review` or `@pr-guard` — Full review with executive report, Mermaid blast radius, inline fixes, auto-labels & optional AI pass
- `/security` — Focused security audit checklist across secrets and execution sinks
- `/summary` — Compact walkthrough & Mermaid blast-radius summary
- `/explain` — File-by-file and AST symbol-by-symbol code walkthrough
- `/learn <rule>` — Persist a repository review preference (or `/learnings clear`)
- `/help` — Lists available PR Guard AI commands and configuration options

Optional `.prguard.yml` at the root of your repository:

```yaml
ignore_paths:
  - "tests/**"
  - "docs/**"
disable_rules:
  - "Bare except clause"
enable_ai: true
auto_label: true
custom_instructions: "Prioritize auth checks, SSRF safety, and input validation."
```

---

## GitHub Action, Pre-Commit Hook, Offline CLI & Docker Self-Hosting

Run **PR Guard AI** in any repository's CI workflow with zero external keys (`action.yml`):

```yaml
# .github/workflows/pr-guard.yml
name: PR Guard AI
on: [pull_request]
permissions:
  contents: read
jobs:
  guard:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: Arun-LLC/pr-guard-ai@main
        with:
          strict: "false"
```

Or run locally via `pre-commit` before committing:

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/Arun-LLC/pr-guard-ai
    rev: main
    hooks:
      - id: pr-guard
```

Or run the CLI directly / self-host with Docker:

```bash
pip install pr-guard-ai   # or pip install -e ".[dev]"
pr-guard scan --staged
docker compose up -d
ruff check .
PYTHONPATH=. pytest -v
```

Self-hosting docs and legal policies: **[mcp.arunkhatua.me/docs.html](https://mcp.arunkhatua.me/docs.html)** · Support: **support@arunkhatua.me**
