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
| **1-Click `Commit suggestion` Auto-Fixes** | Built-in inline patches (`shell=False`, `yaml.safe_load`, `verify=True`, `except Exception:`, `sha256`, `https://`) | Mostly prose suggestions |
| **Deterministic Secret Gate (15 Types)** | Sub-second regex + placeholder filtering sets Check Run `action_required` | Slow / prone to LLM false negatives |
| **Multi-Language & IaC Rules (21 Rules)** | Catches Python, JS/TS (`child_process.exec`, `new Function`), Go (`exec.Command`), GitHub Actions, and Dockerfile (`USER root`, `chmod 777`, `curl \| sh`) risks | Requires heavy cloud indexing |
| **Symbol Blast Radius + Zero-Spam Upsert** | Updates one PR report comment in place with a function/class Mermaid blast-radius diagram, PR size badge, and test-coverage guard | Appends verbose multi-comment noise per push |
| **Code Privacy** | Strict in-memory diff scanning, zero code retention, never trains models | External multi-step indexing |
| **Slash Commands & `.prguard.yml`** | Native `/review`, `/security`, `/summary`, `/help`, Check Run re-runs, ignore globs & rule toggles | Complex web dashboards |
| **Free Tier** | **50 PR scans / month** free forever (all 42 static & AST rules) | Limited trial |

---

## What PR Guard AI Catches Automatically (42 Built-In Rules)

### Critical Secret Leak Rules — 15 Detectors (Marks Check Run `action_required`)
- AWS Access Keys (`AKIA...`, `ASIA...`) & Private Key Headers (`-----BEGIN ... PRIVATE KEY-----`)
- GitHub Tokens (`ghp_...`, `gho_...`, `ghs_...`, `github_pat_...`)
- OpenAI / Anthropic / OpenRouter Keys (`sk-...`, `sk-ant-...`)
- Stripe Live Keys (`sk_live_...`, `rk_live_...`), SendGrid (`SG....`), Twilio (`SK...`), npm (`npm_...`), PyPI (`pypi-...`)
- Google API Keys (`AIza...`), Hugging Face (`hf_...`), Slack (`xox...`)
- Database Connection URIs with embedded passwords & hardcoded `SECRET_KEY` / `JWT_SECRET` / JWT tokens (`eyJ...`)

### Deterministic Python AST Rules — 6 Structural Detectors (No LLM Key Needed)
- **AST Taint Flow into Dangerous Sinks**: catches `q = f"..."` or concatenated strings passed into `.execute()`, `os.system()`, or `subprocess.*()` across lines
- **Blocking I/O Inside `async def`**: flags `time.sleep()`, `requests.*()`, `urlopen()`, and `subprocess.*()` inside asyncio coroutines
- **Silent Exception Swallowing**: catches multi-line `except Exception: pass` handlers suppressing errors silently
- **Unreachable Code**: detects dead statements after `return`, `raise`, `break`, or `continue`
- **Duplicate `if` / `elif` Condition**: flags copy-pasted branch predicates that can never execute
- **Duplicate Dictionary Key**: flags literal keys silently overwriting earlier entries

### Multi-Language Security, IaC & Reliability — 21 Rules (with 1-Click Suggestions)
- `subprocess.*(..., shell=True)` → auto-suggests `shell=False`
- `yaml.load(...)` without `Loader=` → auto-suggests `yaml.safe_load(...)`
- `verify=False` TLS bypass → auto-suggests `verify=True`
- `hashlib.md5` / `hashlib.sha1` → auto-suggests `hashlib.sha256`
- Bare `except:` → auto-suggests `except Exception:`
- Plain `http://` remote URLs → auto-suggests `https://`
- `eval()` / `exec()`, `os.system()`, `pickle.load()`, JS `child_process.exec` / `new Function`, Go `exec.Command("sh", "-c")`, SQL string concatenation, DOM XSS (`.innerHTML`, `dangerouslySetInnerHTML`)
- Dockerfile risks (`USER root`, `chmod 777`, `curl | sh`) & GitHub Actions expression injection in `.github/workflows/*`
- Missing HTTP `timeout=` on `requests.*`, mutable Python defaults (`=[]` / `={}`), leftover `breakpoint()` / `debugger;`

---

## Slash Commands & `.prguard.yml`

Comment on any PR to trigger targeted modes:
- `/review` or `@pr-guard` — Full review with executive report, Mermaid blast radius, inline suggestions & optional AI pass
- `/security` — Focused security audit checklist across secrets and execution sinks
- `/summary` — Compact walkthrough & Mermaid blast-radius summary
- `/help` — Lists available PR Guard AI commands and configuration options

Optional `.prguard.yml` at the root of your repository:

```yaml
ignore_paths:
  - "tests/**"
  - "docs/**"
disable_rules:
  - "Bare except clause"
enable_ai: true
custom_instructions: "Prioritize auth checks, SSRF safety, and input validation."
```

---

## Local Development & Testing

```bash
pip install -e ".[dev]"
ruff check .
PYTHONPATH=. pytest -v
```

Self-hosting docs and legal policies: **[mcp.arunkhatua.me/docs.html](https://mcp.arunkhatua.me/docs.html)** · Support: **support@arunkhatua.me**
