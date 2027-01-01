# PR Guard AI — 1-Click PR Security & Code Review Guard

[![Install PR Guard AI](https://img.shields.io/badge/GitHub%20App-Install%20in%201%20Click-64e2cb?style=for-the-badge&logo=github)](https://github.com/apps/pr-guard-ai-by-arun-llc/installations/new)
[![Website](https://img.shields.io/badge/Live%20Site-mcp.arunkhatua.me-38bdf8?style=for-the-badge)](https://mcp.arunkhatua.me/)
[![Zero Retention](https://img.shields.io/badge/Code%20Storage-Zero%20Retention-34d399?style=for-the-badge)](https://mcp.arunkhatua.me/privacy.html)

**PR Guard AI** is an open-source GitHub App that inspects every Pull Request diff in milliseconds—catching exposed API secrets, dangerous execution sinks, and bugs with **1-click GitHub `suggestion` auto-fixes**, **inline Check Run annotations**, and **optional staff-grade AI diff review**.

Zero GitHub Actions YAML required. **[Install Free in 1 Click →](https://github.com/apps/pr-guard-ai-by-arun-llc/installations/new)**

---

## Why Developers Pick PR Guard AI Over Noisy AI Reviewers

| Capability | PR Guard AI | Generic AI PR Bots |
| --- | --- | --- |
| **1-Click `Commit suggestion` Auto-Fixes** | Built-in inline patches (`shell=False`, `yaml.safe_load`, `verify=True`, `except Exception:`, `sha256`) | Mostly prose suggestions |
| **Deterministic Secret Blocking** | Sub-second regex + placeholder filtering sets Check Run `action_required` | Slow / prone to LLM false negatives |
| **Inline Check Run Annotations** | Highlights exact diff lines inside **Files changed** | Summary walls of text |
| **Code Privacy** | Strict in-memory diff scanning, zero code retention, never trains models | External multi-step indexing |
| **Per-Repo `.prguard.yml` + `/review`** | Native ignore globs, rule toggles, custom AI prompt & comment triggers | Complex web dashboards |
| **Free Tier** | **50 PR scans / month** free forever | Limited trial |

---

## What PR Guard AI Catches Automatically

### Critical Secret Leak Rules (Marks Check Run `action_required`)
- AWS Access Keys (`AKIA...`, `ASIA...`)
- GitHub Tokens (`ghp_...`, `gho_...`, `ghs_...`, `github_pat_...`)
- OpenAI / Anthropic / OpenRouter Keys (`sk-...`, `sk-ant-...`)
- Stripe Live Keys (`sk_live_...`, `rk_live_...`)
- Google API Keys (`AIza...`), Hugging Face (`hf_...`), Slack (`xox...`)
- Private Key Headers (`-----BEGIN ... PRIVATE KEY-----`)
- Database Connection URIs with embedded passwords & hardcoded `SECRET_KEY` / `JWT_SECRET`

### Security, Reliability & Bug Rules (with 1-Click Inline Suggestions)
- `subprocess.*(..., shell=True)` → auto-suggests `shell=False`
- `yaml.load(...)` without `Loader=` → auto-suggests `yaml.safe_load(...)`
- `verify=False` TLS bypass → auto-suggests `verify=True`
- `hashlib.md5` / `hashlib.sha1` → auto-suggests `hashlib.sha256`
- Bare `except:` → auto-suggests `except Exception:`
- `eval()` / `exec()`, `pickle.load()`, SQL string concatenation, DOM XSS (`.innerHTML`, `dangerouslySetInnerHTML`)
- GitHub Actions expression injection in `.github/workflows/*`
- Missing HTTP `timeout=` on `requests.*`, mutable Python defaults (`=[]` / `={}`), leftover `breakpoint()` / `debugger;`

---

## Quick Configuration (`.prguard.yml`)

Drop an optional `.prguard.yml` at the root of your repository:

```yaml
ignore_paths:
  - "tests/**"
  - "docs/**"
disable_rules:
  - "Bare except clause"
enable_ai: true
custom_instructions: "Prioritize auth checks, SSRF safety, and input validation."
```

Comment **`/review`** or **`@pr-guard`** on any PR to re-run analysis on demand.

---

## Local Development & Testing

```bash
pip install -e ".[dev]"
ruff check .
PYTHONPATH=. pytest -v
```

Self-hosting docs and legal policies: **[mcp.arunkhatua.me/docs.html](https://mcp.arunkhatua.me/docs.html)** · Support: **support@arunkhatua.me**
