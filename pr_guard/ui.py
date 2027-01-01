"""Animated glassmorphism web pages served by PR Guard AI."""

from __future__ import annotations

import html

BACKEND_ORIGIN = "https://mcp.arunkhatua.me"
INSTALL_URL = "https://github.com/apps/pr-guard-ai-by-arun-llc/installations/new"
REPO_URL = "https://github.com/Arun-LLC/pr-guard-ai"
SUPPORT_EMAIL = "support@arunkhatua.me"

_BASE_CSS = """
:root {
  --bg: #040914;
  --bg-deep: #071224;
  --glass: rgba(13, 27, 46, 0.56);
  --glass-strong: rgba(16, 33, 56, 0.72);
  --border: rgba(148, 210, 255, 0.18);
  --border-bright: rgba(100, 226, 203, 0.42);
  --text: #eef6ff;
  --muted: #9eb7d2;
  --accent: #64e2cb;
  --accent2: #38bdf8;
  --accent3: #818cf8;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  min-height: 100vh;
  font: 16px/1.65 system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  color: var(--text);
  background: linear-gradient(160deg, var(--bg) 0%, var(--bg-deep) 55%, #06101f 100%);
  overflow-x: hidden;
  position: relative;
}
a { color: var(--accent); text-decoration: none; transition: color .2s ease; }
a:hover { color: #9cf5e4; }
code, pre {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
code {
  background: rgba(56, 189, 248, 0.14);
  border: 1px solid rgba(125, 211, 252, 0.18);
  padding: 2px 7px;
  border-radius: 7px;
  font-size: 0.9em;
}
.bg-scene {
  position: fixed;
  inset: 0;
  z-index: -2;
  pointer-events: none;
  overflow: hidden;
}
.bg-grid {
  position: fixed;
  inset: 0;
  z-index: -1;
  pointer-events: none;
  background-image:
    linear-gradient(rgba(125, 211, 252, 0.04) 1px, transparent 1px),
    linear-gradient(90deg, rgba(125, 211, 252, 0.04) 1px, transparent 1px);
  background-size: 48px 48px;
  mask-image: radial-gradient(circle at 50% 20%, black 25%, transparent 80%);
}
.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.45;
  will-change: transform;
}
.orb-1 {
  width: 520px; height: 520px;
  top: -140px; left: -120px;
  background: radial-gradient(circle, rgba(56, 189, 248, 0.55), transparent 70%);
  animation: orbFloat1 18s ease-in-out infinite alternate;
}
.orb-2 {
  width: 460px; height: 460px;
  top: 22%; right: -120px;
  background: radial-gradient(circle, rgba(100, 226, 203, 0.45), transparent 70%);
  animation: orbFloat2 22s ease-in-out infinite alternate;
}
.orb-3 {
  width: 500px; height: 500px;
  bottom: -180px; left: 28%;
  background: radial-gradient(circle, rgba(129, 140, 248, 0.35), transparent 70%);
  animation: orbFloat3 26s ease-in-out infinite alternate;
}
@keyframes orbFloat1 {
  0% { transform: translate3d(0, 0, 0) scale(1); }
  100% { transform: translate3d(90px, 60px, 0) scale(1.12); }
}
@keyframes orbFloat2 {
  0% { transform: translate3d(0, 0, 0) scale(1); }
  100% { transform: translate3d(-85px, 75px, 0) scale(0.92); }
}
@keyframes orbFloat3 {
  0% { transform: translate3d(0, 0, 0) scale(1); }
  100% { transform: translate3d(60px, -70px, 0) scale(1.08); }
}
@keyframes glassRise {
  0% { opacity: 0; transform: translate3d(0, 22px, 0) scale(0.985); }
  100% { opacity: 1; transform: translate3d(0, 0, 0) scale(1); }
}
@keyframes pulseGlow {
  0%, 100% { box-shadow: 0 0 0 0 rgba(100, 226, 203, 0.6); }
  50% { box-shadow: 0 0 0 8px rgba(100, 226, 203, 0); }
}
.wrap {
  max-width: 1100px;
  margin: 0 auto;
  padding: 20px 20px 72px;
}
.nav-wrap {
  position: sticky;
  top: 14px;
  z-index: 40;
  margin-bottom: 28px;
}
header.glass-nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  padding: 12px 18px;
  border-radius: 18px;
  background: rgba(10, 22, 39, 0.66);
  border: 1px solid var(--border);
  backdrop-filter: blur(22px) saturate(180%);
  -webkit-backdrop-filter: blur(22px) saturate(180%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12), 0 12px 36px rgba(0, 0, 0, 0.38);
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: var(--text);
}
.brand-dot {
  width: 10px; height: 10px;
  border-radius: 50%;
  background: var(--accent);
  animation: pulseGlow 2.4s ease-in-out infinite;
}
nav.nav-links {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
nav.nav-links a {
  padding: 6px 12px;
  border-radius: 999px;
  font-size: 14px;
  font-weight: 600;
  color: var(--muted);
  transition: background .2s ease, color .2s ease, transform .2s ease;
}
nav.nav-links a:hover,
nav.nav-links a.active {
  color: var(--text);
  background: rgba(125, 211, 252, 0.14);
}
nav.nav-links a.active {
  border: 1px solid rgba(100, 226, 203, 0.35);
  color: var(--accent);
}
.glass-card {
  position: relative;
  overflow: hidden;
  border-radius: 20px;
  padding: 24px;
  background: var(--glass);
  border: 1px solid var(--border);
  backdrop-filter: blur(20px) saturate(165%);
  -webkit-backdrop-filter: blur(20px) saturate(165%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14), 0 20px 50px rgba(0, 0, 0, 0.42);
  transition: transform .32s cubic-bezier(.22, .61, .36, 1), border-color .32s ease, box-shadow .32s ease;
  animation: glassRise .65s cubic-bezier(.22, .61, .36, 1) both;
  animation-delay: calc(var(--d, 0) * 80ms);
}
.glass-card::before {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: radial-gradient(360px circle at var(--mx, 50%) var(--my, 0%), rgba(100, 226, 203, 0.13), transparent 60%);
  opacity: 0;
  transition: opacity .3s ease;
}
.glass-card::after {
  content: "";
  position: absolute;
  top: -120%;
  left: -60%;
  width: 60%;
  height: 300%;
  transform: rotate(24deg);
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.08), transparent);
  transition: transform .7s ease;
  pointer-events: none;
}
.glass-card:hover {
  transform: translateY(-4px);
  border-color: var(--border-bright);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.2), 0 26px 60px rgba(0, 0, 0, 0.55);
}
.glass-card:hover::before { opacity: 1; }
.glass-card:hover::after { transform: translateX(260%) rotate(24deg); }
.pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 14px;
  border-radius: 999px;
  font-size: 13.5px;
  font-weight: 700;
  background: rgba(100, 226, 203, 0.12);
  border: 1px solid rgba(100, 226, 203, 0.35);
  color: var(--accent);
}
.pill-dot {
  width: 8px; height: 8px;
  border-radius: 50%;
  background: var(--accent);
  animation: pulseGlow 2s ease-in-out infinite;
}
h1 {
  font-size: clamp(30px, 4.8vw, 50px);
  line-height: 1.1;
  letter-spacing: -0.03em;
  margin: 16px 0 14px;
}
.grad-text {
  background: linear-gradient(120deg, #eef6ff 10%, #64e2cb 55%, #38bdf8 95%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.lead { color: #c9dcef; font-size: 17.5px; max-width: 64ch; margin: 0 0 24px; }
.cta { display: flex; gap: 12px; flex-wrap: wrap; }
.btn {
  position: relative;
  overflow: hidden;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 11px 20px;
  border-radius: 999px;
  font-weight: 700;
  font-size: 14.5px;
  cursor: pointer;
  border: 1px solid var(--border);
  background: rgba(16, 33, 56, 0.7);
  color: var(--text);
  backdrop-filter: blur(12px);
  transition: transform .22s ease, border-color .22s ease, box-shadow .22s ease;
}
.btn:hover {
  transform: translateY(-2px);
  border-color: var(--border-bright);
  color: var(--text);
}
.btn.primary {
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  color: #04121e;
  border: 0;
  box-shadow: 0 8px 26px rgba(56, 189, 248, 0.28);
}
.btn.primary:hover {
  color: #04121e;
  box-shadow: 0 12px 34px rgba(100, 226, 203, 0.38);
}
.hero-grid {
  display: grid;
  grid-template-columns: 1.15fr 0.85fr;
  gap: 20px;
  align-items: stretch;
}
.grid-3 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 18px;
  margin-top: 24px;
}
.section-title {
  margin: 44px 0 14px;
  font-size: 24px;
  letter-spacing: -0.02em;
}
.glass-card h2 { font-size: 19px; margin: 0 0 8px; }
.glass-card h3 { font-size: 17px; margin: 22px 0 8px; color: #bae6fd; }
.glass-card p, .glass-card li { color: #c4d9ed; font-size: 15px; }
.price { font-size: 32px; font-weight: 800; color: var(--accent); margin: 8px 0; }
.terminal {
  background: rgba(5, 11, 20, 0.72);
  border: 1px solid rgba(125, 211, 252, 0.16);
  border-radius: 14px;
  padding: 16px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 13px;
  line-height: 1.55;
  color: #d6e6f7;
}
.term-dots { display: flex; gap: 6px; margin-bottom: 10px; }
.term-dots span { width: 10px; height: 10px; border-radius: 50%; background: rgba(158, 183, 210, 0.35); }
.term-dots span:nth-child(1) { background: #fb7185; }
.term-dots span:nth-child(2) { background: #fbbf24; }
.term-dots span:nth-child(3) { background: #34d399; }
label { display: block; font-weight: 600; margin: 14px 0 6px; }
input[type="url"], input[type="text"] {
  width: 100%;
  padding: 11px 14px;
  border-radius: 12px;
  border: 1px solid rgba(125, 211, 252, 0.25);
  background: rgba(5, 12, 22, 0.72);
  color: var(--text);
  font: inherit;
}
pre.manifest-pre {
  background: rgba(5, 12, 22, 0.78);
  border: 1px solid rgba(125, 211, 252, 0.16);
  padding: 14px;
  border-radius: 14px;
  overflow: auto;
  font-size: 13px;
  color: #c8daec;
}
.comp-table-wrap {
  overflow-x: auto;
}
table.comp-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14.5px;
}
table.comp-table th, table.comp-table td {
  padding: 12px 14px;
  text-align: left;
  border-bottom: 1px solid rgba(148, 210, 255, 0.12);
}
table.comp-table th {
  color: #eef6ff;
  font-weight: 700;
}
table.comp-table td {
  color: #c4d9ed;
}
.badge-yes {
  color: var(--accent);
  font-weight: 700;
}
footer.glass-footer {
  margin-top: 48px;
  padding: 18px 22px;
  border-radius: 16px;
  background: rgba(10, 22, 39, 0.5);
  border: 1px solid var(--border);
  backdrop-filter: blur(16px);
  color: var(--muted);
  font-size: 14px;
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}
@media (max-width: 860px) {
  .hero-grid { grid-template-columns: 1fr; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
"""

_GLASS_SCRIPT = """
<script>
  (function () {
    document.querySelectorAll('.glass-card').forEach(function (card) {
      card.addEventListener('mousemove', function (e) {
        const rect = card.getBoundingClientRect();
        card.style.setProperty('--mx', (e.clientX - rect.left) + 'px');
        card.style.setProperty('--my', (e.clientY - rect.top) + 'px');
      });
    });
  })();
</script>
"""


def render_page(
    *,
    title: str,
    description: str,
    active_nav: str,
    body_html: str,
    extra_script: str = "",
) -> str:
    """Render a full HTML document with the shared animated glassmorphism shell."""

    def nav_item(href: str, label: str, key: str) -> str:
        cls = ' class="active"' if active_nav == key else ""
        return f'<a href="{href}"{cls}>{label}</a>'

    safe_title = html.escape(title)
    safe_desc = html.escape(description)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{safe_title}</title>
  <meta name="description" content="{safe_desc}" />
  <style>{_BASE_CSS}</style>
</head>
<body>
  <div class="bg-scene" aria-hidden="true">
    <div class="orb orb-1"></div>
    <div class="orb orb-2"></div>
    <div class="orb orb-3"></div>
  </div>
  <div class="bg-grid" aria-hidden="true"></div>

  <div class="wrap">
    <div class="nav-wrap">
      <header class="glass-nav">
        <a class="brand" href="./">
          <span class="brand-dot" aria-hidden="true"></span>
          <span>PR Guard AI · Arun LLC</span>
        </a>
        <nav class="nav-links">
          {nav_item("./", "Home", "home")}
          {nav_item("docs.html", "Docs", "docs")}
          {nav_item("support.html", "Support", "support")}
          {nav_item("privacy.html", "Privacy", "privacy")}
          {nav_item("terms.html", "Terms", "terms")}
          <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub ↗</a>
          <a class="btn primary" style="padding:7px 14px;font-size:13.5px;" href="{INSTALL_URL}">Install App</a>
        </nav>
      </header>
    </div>

    {body_html}

    <footer class="glass-footer">
      <span>© 2026 Arun LLC · PR Guard AI</span>
      <span>
        <a href="docs.html">Docs</a> ·
        <a href="privacy.html">Privacy Policy</a> ·
        <a href="terms.html">Terms of Service</a> ·
        <a href="support.html">Support</a> ·
        <a href="{BACKEND_ORIGIN}/health">Status JSON</a>
      </span>
    </footer>
  </div>
  {_GLASS_SCRIPT}
  {extra_script}
</body>
</html>"""


def render_home_page(*, configured: bool) -> str:
    """Render the full animated glassmorphism homepage."""
    status_label = "Connected &amp; Running on mcp.arunkhatua.me" if configured else "Awaiting GitHub App Setup"
    body = f"""
    <section class="hero-grid">
      <div class="glass-card" style="--d:0;">
        <span class="pill"><span class="pill-dot"></span>{status_label}</span>
        <h1><span class="grad-text">Catch bugs &amp; leaked secrets</span> on every pull request</h1>
        <p class="lead">
          <strong>PR Guard AI</strong> by Arun LLC integrates with GitHub via Check Runs and PR comments—combining instant deterministic secret/vulnerability scanning with optional AI diff review and GitHub Marketplace billing.
        </p>
        <div class="cta">
          <a class="btn primary" href="{INSTALL_URL}">Install GitHub App →</a>
          <a class="btn" href="#plans">View Plans</a>
          <a class="btn" href="docs.html">Docs &amp; .prguard.yml</a>
        </div>
      </div>

      <div class="glass-card" style="--d:1;">
        <h2 style="margin-bottom:12px;">Live Diff Guard Preview</h2>
        <div class="terminal" id="demoTerminal">
          <div class="term-dots"><span></span><span></span><span></span></div>
          <div id="demoLines">
            <div><span style="color:#64e2cb;">$</span> webhook POST /webhook (pull_request.opened)</div>
            <div style="color:#fbbf24;">! [critical] Possible AWS Access Key exposed in diff</div>
            <div style="color:#38bdf8;">! [high] Unsafe subprocess shell=True sink in main.py</div>
            <div style="color:#a7f3d0;">✓ Check Run posted: action_required · 2 findings</div>
          </div>
        </div>
        <p style="margin:14px 0 0;font-size:13.5px;color:var(--muted);">
          HMAC-SHA256 verified webhooks · SQLite monthly quota tracking · Zero training on your private diffs.
        </p>
      </div>
    </section>

    <h2 class="section-title">Why Developers Switch to PR Guard AI</h2>
    <section class="grid-3">
      <div class="glass-card" style="--d:2;">
        <h2>1. 1-Click Auto-Fix Suggestions</h2>
        <p>Posts inline GitHub PR review <code>suggestion</code> patches (<code>shell=False</code>, <code>yaml.safe_load</code>, <code>verify=True</code>, <code>except Exception:</code>) and exact Check Run line annotations—click <strong>Commit suggestion</strong> to fix in 1 click.</p>
      </div>
      <div class="glass-card" style="--d:3;">
        <h2>2. Zero-Latency Secret &amp; Security Guard</h2>
        <p>Blocks 10+ credential types (AWS, GitHub, Stripe, OpenAI, Google, DB URIs) and injection sinks (<code>eval</code>, SQL concat, GitHub Actions script injection, XSS) in milliseconds with zero LLM hallucinations.</p>
      </div>
      <div class="glass-card" style="--d:4;">
        <h2>3. Signal Over Noise + <code>.prguard.yml</code></h2>
        <p>Replaces walls of generic AI fluff with a crisp blast-radius table, custom <code>.prguard.yml</code> ignore/rule controls, and on-demand <code>/review</code> comment triggers.</p>
      </div>
    </section>

    <h2 class="section-title">PR Guard AI vs Generic AI Reviewers</h2>
    <div class="glass-card comp-table-wrap" style="--d:2;">
      <table class="comp-table">
        <thead>
          <tr>
            <th>Capability</th>
            <th>PR Guard AI</th>
            <th>Generic AI PR Bots</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>1-Click Commit Suggestions</strong></td>
            <td class="badge-yes">✓ Built-in inline <code>suggestion</code> patches</td>
            <td>Prose advice only</td>
          </tr>
          <tr>
            <td><strong>Deterministic Secret Gate</strong></td>
            <td class="badge-yes">✓ Millisecond Check Run block (10+ key types)</td>
            <td>Slow / LLM-dependent</td>
          </tr>
          <tr>
            <td><strong>Files-Changed Line Annotations</strong></td>
            <td class="badge-yes">✓ Exact diff hunk line annotations</td>
            <td>Verbose multi-comment noise</td>
          </tr>
          <tr>
            <td><strong>Code Privacy</strong></td>
            <td class="badge-yes">✓ Strict in-memory diffs · Zero retention</td>
            <td>External indexing / storage</td>
          </tr>
          <tr>
            <td><strong>Config &amp; On-Demand Re-Run</strong></td>
            <td class="badge-yes">✓ Native <code>.prguard.yml</code> + <code>/review</code> command</td>
            <td>Requires dashboard setup</td>
          </tr>
        </tbody>
      </table>
    </div>

    <h2 class="section-title" id="plans">Marketplace Plans</h2>
    <section class="grid-3">
      <div class="glass-card" style="--d:2;display:flex;flex-direction:column;">
        <h2>Free</h2>
        <div class="price">$0 <span style="font-size:14px;color:var(--muted);font-weight:500;">/ month</span></div>
        <ul style="flex:1;">
          <li>50 PR scans / month</li>
          <li>1-click inline fixes &amp; Check Run annotations</li>
          <li>Public &amp; private repositories</li>
        </ul>
        <a class="btn" style="margin-top:12px;justify-content:center;" href="{INSTALL_URL}">Install Free →</a>
      </div>
      <div class="glass-card" style="--d:3;display:flex;flex-direction:column;border-color:rgba(100,226,203,0.42);">
        <span class="pill" style="margin-bottom:10px;align-self:flex-start;">Most Popular</span>
        <h2>Pro</h2>
        <div class="price">$19 <span style="font-size:14px;color:var(--muted);font-weight:500;">/ month</span></div>
        <ul style="flex:1;">
          <li>500 PR reviews / month</li>
          <li>Staff-grade AI bug &amp; edge-case review</li>
          <li>Custom <code>.prguard.yml</code> + <code>/review</code> triggers</li>
        </ul>
        <a class="btn primary" style="margin-top:12px;justify-content:center;" href="{INSTALL_URL}">Start with PR Guard AI →</a>
      </div>
      <div class="glass-card" style="--d:4;display:flex;flex-direction:column;">
        <h2>Team (Per Seat)</h2>
        <div class="price">$12 <span style="font-size:14px;color:var(--muted);font-weight:500;">/ user / mo</span></div>
        <ul style="flex:1;">
          <li>2,500 base + 500/seat PR reviews / mo</li>
          <li>Organization-wide security enforcement</li>
          <li>Priority email support</li>
        </ul>
        <a class="btn" style="margin-top:12px;justify-content:center;" href="{INSTALL_URL}">Install on Organization →</a>
      </div>
    </section>

    <div class="glass-card" style="--d:3;margin-top:24px;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
        <div>
          <h2 style="margin:0 0 4px;">Optional <code>.prguard.yml</code> in 10 Seconds</h2>
          <p style="margin:0;">Zero YAML required to run—add this only if you want custom ignore paths or team rules.</p>
        </div>
        <button class="btn" id="copyCfgBtn" type="button">Copy .prguard.yml</button>
      </div>
      <pre class="manifest-pre" id="cfgPreview" style="margin-top:14px;margin-bottom:0;">ignore_paths:
  - "tests/**"
  - "docs/**"
disable_rules:
  - "Bare except clause"
enable_ai: true
custom_instructions: "Prioritize auth checks and SQL injection safety."</pre>
    </div>
    """
    extra = """
    <script>
      (function () {
        const frames = [
          [
            '<span style="color:#64e2cb;">$</span> webhook POST /webhook (pull_request.opened)',
            '<span style="color:#fbbf24;">! [critical]</span> Possible AWS Access Key exposed in diff',
            '<span style="color:#38bdf8;">! [high]</span> Unsafe subprocess shell=True sink in main.py',
            '<span style="color:#a7f3d0;">✓ Check Run posted:</span> action_required · 2 findings'
          ],
          [
            '<span style="color:#64e2cb;">$</span> webhook POST /webhook (marketplace_purchase.purchased)',
            '<span style="color:#38bdf8;">• Account synced:</span> plan=pro · quota=500/mo · ai=true',
            '<span style="color:#c4b5fd;">✦ AI Summary:</span> Suggested parameterized SQL query on line 42',
            '<span style="color:#a7f3d0;">✓ Review posted:</span> success · 142ms'
          ]
        ];
        let idx = 0;
        const target = document.getElementById('demoLines');
        setInterval(function () {
          idx = (idx + 1) % frames.length;
          target.innerHTML = frames[idx].map(function (line) {
            return '<div>' + line + '</div>';
          }).join('');
        }, 4200);

        const copyBtn = document.getElementById('copyCfgBtn');
        const cfgPreview = document.getElementById('cfgPreview');
        if (copyBtn && cfgPreview && navigator.clipboard) {
          copyBtn.addEventListener('click', function () {
            navigator.clipboard.writeText(cfgPreview.textContent).then(function () {
              copyBtn.textContent = 'Copied!';
              setTimeout(function () { copyBtn.textContent = 'Copy .prguard.yml'; }, 1800);
            });
          });
        }
      })();
    </script>
    """
    return render_page(
        title="PR Guard AI — Automated Code Review & Secret Guard | Arun LLC",
        description="GitHub App by Arun LLC for automated PR diff review, secret detection, and static bug checks.",
        active_nav="home",
        body_html=body,
        extra_script=extra,
    )


def render_setup_page() -> str:
    """Render the 1-Click GitHub App Manifest registration page."""
    body = f"""
    <div class="glass-card" style="--d:0;max-width:820px;margin:0 auto;">
      <span class="pill"><span class="pill-dot"></span>1-Click GitHub App Manifest</span>
      <h1>Register PR Guard AI in <span class="grad-text">Arun-LLC</span></h1>
      <p class="lead">Verify your deployed HTTPS backend URL below and click to register the GitHub App inside <strong>Arun-LLC</strong> with automatic webhook callback provisioning.</p>

      <form id="manifestForm" action="https://github.com/organizations/Arun-LLC/settings/apps/new" method="post">
        <label for="backendUrl">Deployed Webhook Base URL (HTTPS)</label>
        <input id="backendUrl" type="url" value="{BACKEND_ORIGIN}" required />
        <input id="manifestInput" type="hidden" name="manifest" value="" />
        <div class="cta" style="margin-top:18px;">
          <button class="btn primary" type="submit">Create GitHub App in Arun-LLC →</button>
          <a class="btn" href="{INSTALL_URL}">Already Created? Install App</a>
        </div>
      </form>

      <h3 style="margin-top:26px;">Generated GitHub App Manifest</h3>
      <pre class="manifest-pre" id="preview"></pre>
    </div>
    """
    extra = """
    <script>
      (function () {
        const urlInput = document.getElementById('backendUrl');
        const manifestInput = document.getElementById('manifestInput');
        const preview = document.getElementById('preview');

        function syncManifest() {
          const base = urlInput.value.replace(/\\/+$/, '');
          const manifest = {
            name: "PR Guard AI by Arun LLC",
            url: base + "/",
            hook_attributes: {
              url: base + "/webhook",
              active: true
            },
            redirect_url: base + "/manifest/callback",
            callback_urls: [base + "/support.html"],
            setup_url: base + "/support.html",
            public: true,
            default_permissions: {
              checks: "write",
              pull_requests: "write",
              contents: "read",
              metadata: "read"
            },
            default_events: [
              "pull_request"
            ]
          };
          manifestInput.value = JSON.stringify(manifest);
          preview.textContent = JSON.stringify(manifest, null, 2);
        }

        urlInput.addEventListener('input', syncManifest);
        syncManifest();
      })();
    </script>
    """
    return render_page(
        title="1-Click GitHub App Setup — Arun LLC",
        description="1-Click GitHub App manifest registration for PR Guard AI by Arun LLC.",
        active_nav="setup",
        body_html=body,
        extra_script=extra,
    )


def render_docs_page() -> str:
    """Render public documentation, .prguard.yml guide, and PR comment commands."""
    yaml_sample = (
        "# Optional .prguard.yml in the root of your repository\n"
        "ignore_paths:\n"
        "  - 'tests/**'\n"
        "  - 'docs/**'\n"
        "disable_rules:\n"
        "  - 'Bare except clause'\n"
        "enable_ai: true\n"
        "custom_instructions: 'Prioritize auth checks and SQL injection safety.'\n"
    )
    body = f"""
    <div class="glass-card" style="--d:0;max-width:900px;margin:0 auto;">
      <span class="pill"><span class="pill-dot"></span>Quickstart &amp; Reference</span>
      <h1><span class="grad-text">Documentation</span> &amp; <code>.prguard.yml</code></h1>
      <p class="lead">Install PR Guard AI in one click with zero GitHub Actions YAML files required.</p>

      <h3>1. Install on Any Repository</h3>
      <ol>
        <li>Open <a href="{INSTALL_URL}">Install PR Guard AI</a> and choose your account/repositories.</li>
        <li>Open or update any Pull Request (<code>opened</code>, <code>synchronize</code>, or <code>reopened</code>).</li>
        <li>Review the executive report, line annotations in <strong>Files changed</strong>, and click <strong>Commit suggestion</strong> on inline auto-fixes.</li>
      </ol>

      <h3>2. PR Comment Commands</h3>
      <ul>
        <li><code>/review</code> or <code>@pr-guard</code> — Re-runs PR Guard AI on demand from any PR comment.</li>
      </ul>

      <h3>3. Optional Per-Repo Configuration (<code>.prguard.yml</code>)</h3>
      <pre class="manifest-pre">{html.escape(yaml_sample)}</pre>

      <h3>4. What Gets Checked Automatically</h3>
      <ul>
        <li><strong>Secrets (Critical → blocks Check Run)</strong>: AWS keys, GitHub tokens, OpenAI/Anthropic keys, Stripe live keys, Google API keys, Hugging Face, Slack, Private Keys, DB URIs with passwords.</li>
        <li><strong>Security &amp; Reliability (with 1-Click Fixes)</strong>: <code>subprocess(..., shell=True)</code>, <code>yaml.load()</code>, <code>verify=False</code>, <code>hashlib.md5/sha1</code>, bare <code>except:</code>, <code>eval/exec</code>, SQL interpolation, XSS sinks, GitHub Actions script injection, missing <code>timeout=</code>.</li>
      </ul>
      <p style="margin-top:20px;font-size:13.5px;color:var(--muted);">Want to self-host the open-source backend? See <a href="{REPO_URL}">GitHub source</a> or <a href="setup.html">self-hosted manifest setup</a>.</p>
    </div>
    """
    return render_page(
        title="Docs — PR Guard AI | Arun LLC",
        description="Quickstart, PR comment commands, and .prguard.yml configuration for PR Guard AI.",
        active_nav="docs",
        body_html=body,
    )


def render_support_page() -> str:
    """Render the Support & post-install confirmation page."""
    body = f"""
    <div id="installBanner" class="glass-card" style="display:none;--d:0;margin-bottom:20px;border-color:rgba(100,226,203,0.55);background:rgba(10,42,47,0.68);">
      <span class="pill" style="margin-bottom:10px;"><span class="pill-dot"></span>Installation Active</span>
      <h2 id="installTitle" style="margin:4px 0 8px;">PR Guard AI Installed Successfully</h2>
      <p id="installDetails" style="margin:0;"></p>
    </div>

    <div class="glass-card" style="--d:0;max-width:860px;margin:0 auto;">
      <span class="pill"><span class="pill-dot"></span>Customer Support</span>
      <h1><span class="grad-text">Support</span> &amp; Help</h1>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:18px 0 24px;">
        <div class="glass-card" style="--d:1;padding:18px;">
          <h2 style="font-size:16px;">Email Support</h2>
          <p style="margin:0;"><a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
        </div>
        <div class="glass-card" style="--d:2;padding:18px;">
          <h2 style="font-size:16px;">Bug Reports &amp; Issues</h2>
          <p style="margin:0;"><a href="{REPO_URL}/issues" target="_blank" rel="noopener">Arun-LLC/pr-guard-ai/issues</a></p>
        </div>
        <div class="glass-card" style="--d:3;padding:18px;">
          <h2 style="font-size:16px;">Manage Installation</h2>
          <p style="margin:0;"><a href="{INSTALL_URL}">Configure Repositories →</a></p>
        </div>
      </div>

      <h3>Common Questions</h3>
      <ul>
        <li><strong>How do I start scanning PRs?</strong> Install the app on your repo—no workflow YAML needed. Every new or updated PR is scanned automatically.</li>
        <li><strong>How do I re-run a review?</strong> Comment <code>/review</code> or <code>@pr-guard</code> on the pull request, or push a new commit.</li>
        <li><strong>How do I ignore generated files or tests?</strong> Add a <a href="docs.html"><code>.prguard.yml</code></a> file with <code>ignore_paths</code>.</li>
        <li><strong>How is my code handled?</strong> Pull request diffs are scanned strictly in memory and never stored or used to train models. See <a href="privacy.html">Privacy Policy</a>.</li>
      </ul>
    </div>
    """
    extra = f"""
    <script>
      (function () {{
        const params = new URLSearchParams(window.location.search);
        const code = params.get('code');
        if (code) {{
          window.location.replace('{BACKEND_ORIGIN}/manifest/callback?code=' + encodeURIComponent(code));
          return;
        }}
        const installId = params.get('installation_id');
        if (installId) {{
          const action = params.get('setup_action') || 'install';
          document.getElementById('installBanner').style.display = 'block';
          document.getElementById('installTitle').textContent = 'PR Guard AI Installed Successfully (ID: ' + installId + ')';
          document.getElementById('installDetails').textContent =
            'Setup action: ' + action + '. Open or update any Pull Request in your selected repositories and PR Guard AI will automatically scan the diff, post a review comment, and report a Check Run.';
        }}
      }})();
    </script>
    """
    return render_page(
        title="Support — Arun LLC (PR Guard AI)",
        description="Support contact, issue tracker, and Marketplace onboarding for PR Guard AI by Arun LLC.",
        active_nav="support",
        body_html=body,
        extra_script=extra,
    )


def render_privacy_page() -> str:
    """Render the Privacy Policy page."""
    body = f"""
    <div class="glass-card" style="--d:0;max-width:860px;margin:0 auto;">
      <span class="pill"><span class="pill-dot"></span>Legal &amp; Security</span>
      <h1><span class="grad-text">Privacy Policy</span></h1>
      <p><strong>Effective date:</strong> December 31, 2026 · <strong>Publisher:</strong> Arun LLC</p>

      <h3>1. Data We Access</h3>
      <p>When installed on a GitHub repository, PR Guard AI reads only the metadata and pull request diff payloads sent for repositories you explicitly authorize, plus GitHub Marketplace subscription events (<code>marketplace_purchase</code>) needed to verify your active plan.</p>

      <h3>2. How Data Is Used</h3>
      <ul>
        <li>Pull request diffs are analyzed in memory to detect potential secrets, bugs, and security issues and post review results back to the pull request.</li>
        <li>Source code and diffs are <strong>never used to train AI models</strong> and are not shared with third parties except an explicitly configured LLM inference endpoint when AI review is enabled on a paid plan.</li>
        <li>We store only your GitHub account/organization ID, active plan slug, unit count, and monthly check counter in our billing database.</li>
      </ul>

      <h3>3. Data Retention &amp; Deletion</h3>
      <p>When you uninstall the GitHub App or cancel your Marketplace subscription, billing records can be deleted upon request by contacting support.</p>

      <h3>4. Security</h3>
      <p>All incoming GitHub webhook payloads are authenticated using HMAC-SHA256 (<code>X-Hub-Signature-256</code>), and communication uses HTTPS/TLS.</p>

      <h3>5. Contact</h3>
      <p>Privacy questions or deletion requests: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
    </div>
    """
    return render_page(
        title="Privacy Policy — Arun LLC (PR Guard AI)",
        description="Privacy Policy for PR Guard AI by Arun LLC.",
        active_nav="privacy",
        body_html=body,
    )


def render_terms_page() -> str:
    """Render the Terms of Service page."""
    body = f"""
    <div class="glass-card" style="--d:0;max-width:860px;margin:0 auto;">
      <span class="pill"><span class="pill-dot"></span>Legal Terms</span>
      <h1><span class="grad-text">Terms of Service</span></h1>
      <p><strong>Effective date:</strong> December 31, 2026 · <strong>Publisher:</strong> Arun LLC</p>

      <h3>1. Acceptance of Terms</h3>
      <p>By installing or subscribing to PR Guard AI through GitHub Marketplace, you agree to these Terms of Service and the GitHub Marketplace Terms.</p>

      <h3>2. Billing &amp; Subscriptions</h3>
      <ul>
        <li>Paid plans are billed in USD through GitHub Marketplace on a monthly or annual cycle.</li>
        <li>Upgrades, downgrades, and cancellations are managed directly from your GitHub billing settings.</li>
        <li>Monthly review quotas reset automatically each billing month.</li>
      </ul>

      <h3>3. Acceptable Use</h3>
      <p>You agree not to abuse webhook endpoints, attempt unauthorized access, or submit unlawful content through the service.</p>

      <h3>4. Disclaimer</h3>
      <p>PR Guard AI assists developers with automated checks and code review suggestions, and is provided "as is" without warranty. Final merge and security decisions remain the responsibility of repository maintainers.</p>

      <h3>5. Contact</h3>
      <p>Questions: <a href="mailto:{SUPPORT_EMAIL}">{SUPPORT_EMAIL}</a></p>
    </div>
    """
    return render_page(
        title="Terms of Service — Arun LLC (PR Guard AI)",
        description="Terms of Service for PR Guard AI by Arun LLC.",
        active_nav="terms",
        body_html=body,
    )


def render_manifest_result_page(
    *,
    slug: str,
    app_id: str,
    owner: str,
    settings_url: str,
    install_url: str,
    security_url: str,
    webhook_url: str,
) -> str:
    """Render the GitHub App manifest callback confirmation page."""
    safe_slug = html.escape(slug or "pr-guard-ai")
    safe_id = html.escape(app_id)
    safe_owner = html.escape(owner or "Arun-LLC")
    safe_settings = html.escape(settings_url)
    safe_install = html.escape(install_url)
    safe_security = html.escape(security_url)
    safe_webhook = html.escape(webhook_url)
    body = f"""
    <div class="glass-card" style="--d:0;max-width:820px;margin:0 auto;">
      <span class="pill"><span class="pill-dot"></span>Connected &amp; Live</span>
      <h1><span class="grad-text">PR Guard AI is connected!</span></h1>
      <p class="lead">
        GitHub App <strong>{safe_slug}</strong> (App ID: <code>{safe_id}</code>) has been created in <strong>{safe_owner}</strong> and its App ID, Private Key, and Webhook Secret have been saved directly to your backend.
      </p>
      <ol>
        <li><a href="{safe_install}">Install PR Guard AI on repositories</a> to test automated PR reviews immediately.</li>
        <li>Complete <a href="{safe_security}">Organization 2FA &amp; Publisher Verification</a> for <strong>{safe_owner}</strong>.</li>
        <li>In <a href="{safe_settings}">GitHub App Settings → Marketplace</a>, set Marketplace webhook URL to <code>{safe_webhook}</code> and point Privacy (<code>{BACKEND_ORIGIN}/privacy.html</code>), Terms (<code>{BACKEND_ORIGIN}/terms.html</code>), and Support (<code>{BACKEND_ORIGIN}/support.html</code>).</li>
      </ol>
    </div>
    """
    return render_page(
        title="PR Guard AI Configured — Arun LLC",
        description="GitHub App manifest registration complete for PR Guard AI.",
        active_nav="setup",
        body_html=body,
    )
