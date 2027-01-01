"""Flagship animated glassmorphism web application for PR Guard AI."""

from __future__ import annotations

import html

BACKEND_ORIGIN = "https://mcp.arunkhatua.me"
INSTALL_URL = "https://github.com/apps/pr-guard-ai-by-arun-llc/installations/new"
REPO_URL = "https://github.com/Arun-LLC/pr-guard-ai"
SUPPORT_EMAIL = "support@arunkhatua.me"

_BASE_CSS = """
:root {
  --bg: #030712;
  --bg-deep: #071326;
  --glass: rgba(13, 27, 48, 0.56);
  --glass-strong: rgba(16, 34, 58, 0.74);
  --border: rgba(148, 210, 255, 0.18);
  --border-bright: rgba(100, 226, 203, 0.45);
  --text: #eef6ff;
  --muted: #9eb7d2;
  --accent: #64e2cb;
  --accent2: #38bdf8;
  --accent3: #818cf8;
  --danger: #fb7185;
  --warn: #fbbf24;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  min-height: 100vh;
  font: 16px/1.65 system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  color: var(--text);
  background: linear-gradient(165deg, var(--bg) 0%, var(--bg-deep) 52%, #050d1d 100%);
  overflow-x: hidden;
  position: relative;
}
a { color: var(--accent); text-decoration: none; transition: color .2s ease; }
a:hover { color: #9cf5e4; }
code, pre, textarea.code-input {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
code {
  background: rgba(56, 189, 248, 0.14);
  border: 1px solid rgba(125, 211, 252, 0.18);
  padding: 2px 7px;
  border-radius: 7px;
  font-size: 0.88em;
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
  background-size: 52px 52px;
  mask-image: radial-gradient(circle at 50% 18%, black 28%, transparent 82%);
}
.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(90px);
  opacity: 0.48;
  will-change: transform;
}
.orb-1 {
  width: 560px; height: 560px;
  top: -160px; left: -120px;
  background: radial-gradient(circle, rgba(56, 189, 248, 0.56), transparent 70%);
  animation: orbFloat1 18s ease-in-out infinite alternate;
}
.orb-2 {
  width: 500px; height: 500px;
  top: 18%; right: -140px;
  background: radial-gradient(circle, rgba(100, 226, 203, 0.46), transparent 70%);
  animation: orbFloat2 22s ease-in-out infinite alternate;
}
.orb-3 {
  width: 540px; height: 540px;
  bottom: -180px; left: 26%;
  background: radial-gradient(circle, rgba(129, 140, 248, 0.36), transparent 70%);
  animation: orbFloat3 26s ease-in-out infinite alternate;
}
@keyframes orbFloat1 {
  0% { transform: translate3d(0, 0, 0) scale(1); }
  100% { transform: translate3d(95px, 65px, 0) scale(1.12); }
}
@keyframes orbFloat2 {
  0% { transform: translate3d(0, 0, 0) scale(1); }
  100% { transform: translate3d(-90px, 80px, 0) scale(0.92); }
}
@keyframes orbFloat3 {
  0% { transform: translate3d(0, 0, 0) scale(1); }
  100% { transform: translate3d(70px, -70px, 0) scale(1.08); }
}
@keyframes glassRise {
  0% { opacity: 0; transform: translate3d(0, 24px, 0) scale(0.985); }
  100% { opacity: 1; transform: translate3d(0, 0, 0) scale(1); }
}
@keyframes pulseGlow {
  0%, 100% { box-shadow: 0 0 0 0 rgba(100, 226, 203, 0.65); }
  50% { box-shadow: 0 0 0 8px rgba(100, 226, 203, 0); }
}
@keyframes beamFlow {
  0% { background-position: 0% 50%; }
  100% { background-position: 200% 50%; }
}
.wrap {
  max-width: 1240px;
  margin: 0 auto;
  padding: 20px 22px 84px;
}
.nav-wrap {
  position: sticky;
  top: 14px;
  z-index: 50;
  margin-bottom: 34px;
}
header.glass-nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  padding: 12px 20px;
  border-radius: 18px;
  background: rgba(8, 18, 34, 0.68);
  border: 1px solid var(--border);
  backdrop-filter: blur(24px) saturate(185%);
  -webkit-backdrop-filter: blur(24px) saturate(185%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.13), 0 14px 40px rgba(0, 0, 0, 0.42);
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-weight: 800;
  font-size: 16.5px;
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
  padding: 6px 13px;
  border-radius: 999px;
  font-size: 14px;
  font-weight: 600;
  color: var(--muted);
  transition: background .2s ease, color .2s ease;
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
  border-radius: 22px;
  padding: 26px;
  background: var(--glass);
  border: 1px solid var(--border);
  backdrop-filter: blur(22px) saturate(170%);
  -webkit-backdrop-filter: blur(22px) saturate(170%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14), 0 22px 54px rgba(0, 0, 0, 0.45);
  transition: transform .32s cubic-bezier(.22, .61, .36, 1), border-color .32s ease, box-shadow .32s ease;
  animation: glassRise .65s cubic-bezier(.22, .61, .36, 1) both;
  animation-delay: calc(var(--d, 0) * 75ms);
}
.glass-card::before {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: radial-gradient(400px circle at var(--mx, 50%) var(--my, 0%), rgba(100, 226, 203, 0.13), transparent 60%);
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
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.07), transparent);
  transition: transform .7s ease;
  pointer-events: none;
}
.glass-card:hover {
  transform: translateY(-4px);
  border-color: var(--border-bright);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.2), 0 28px 66px rgba(0, 0, 0, 0.56);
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
  border: 1px solid rgba(100, 226, 203, 0.36);
  color: var(--accent);
}
.pill-dot {
  width: 8px; height: 8px;
  border-radius: 50%;
  background: var(--accent);
  animation: pulseGlow 2s ease-in-out infinite;
}
.hero-center {
  text-align: center;
  padding: 26px 0 32px;
}
.hero-center h1 {
  font-size: clamp(36px, 5.4vw, 64px);
  line-height: 1.07;
  letter-spacing: -0.035em;
  margin: 18px auto 16px;
  max-width: 18ch;
}
.hero-center .lead {
  margin: 0 auto 28px;
  font-size: 18.5px;
  max-width: 66ch;
}
.grad-text {
  background: linear-gradient(115deg, #f8fbff 8%, #64e2cb 48%, #38bdf8 82%, #818cf8 100%);
  background-size: 200% auto;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: beamFlow 8s linear infinite;
}
.lead { color: #c9dcef; font-size: 17.5px; max-width: 64ch; margin: 0 0 24px; }
.cta { display: flex; gap: 12px; flex-wrap: wrap; }
.cta-center { justify-content: center; }
.btn {
  position: relative;
  overflow: hidden;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 22px;
  border-radius: 999px;
  font-weight: 700;
  font-size: 15px;
  cursor: pointer;
  border: 1px solid var(--border);
  background: rgba(16, 33, 56, 0.72);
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
  box-shadow: 0 10px 30px rgba(56, 189, 248, 0.3);
}
.btn.primary:hover {
  color: #04121e;
  box-shadow: 0 14px 38px rgba(100, 226, 203, 0.42);
}
.metrics-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 14px;
  margin: 26px 0 38px;
}
.metric-box {
  padding: 16px 18px;
  border-radius: 16px;
  background: rgba(10, 22, 40, 0.56);
  border: 1px solid rgba(148, 210, 255, 0.14);
  backdrop-filter: blur(16px);
  text-align: center;
}
.metric-val {
  font-size: 24px;
  font-weight: 800;
  color: var(--accent);
  line-height: 1.2;
}
.metric-lbl {
  font-size: 13px;
  color: var(--muted);
  margin-top: 4px;
}
.playground-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-top: 16px;
}
.tab-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}
.tab-btn {
  padding: 7px 14px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: rgba(8, 19, 34, 0.65);
  color: var(--muted);
  font: inherit;
  font-size: 13.5px;
  font-weight: 700;
  cursor: pointer;
  transition: all .2s ease;
}
.tab-btn.active, .tab-btn:hover {
  color: var(--text);
  border-color: var(--border-bright);
  background: rgba(100, 226, 203, 0.14);
}
.tab-btn.active { color: var(--accent); }
textarea.code-input {
  width: 100%;
  min-height: 230px;
  resize: vertical;
  padding: 14px;
  border-radius: 14px;
  border: 1px solid rgba(125, 211, 252, 0.2);
  background: rgba(4, 10, 20, 0.84);
  color: #e2eefc;
  font-size: 13px;
  line-height: 1.55;
}
.finding-item {
  border-radius: 14px;
  padding: 14px 16px;
  background: rgba(6, 14, 26, 0.78);
  border: 1px solid rgba(148, 210, 255, 0.16);
  margin-bottom: 12px;
}
.finding-item.crit { border-color: rgba(251, 113, 133, 0.45); }
.sev-tag {
  display: inline-block;
  font-size: 11.5px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding: 2px 8px;
  border-radius: 999px;
}
.sev-crit { background: rgba(251, 113, 133, 0.16); color: #fda4af; }
.sev-warn { background: rgba(251, 191, 36, 0.15); color: #fcd34d; }
.patch-box {
  margin-top: 10px;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(10, 36, 38, 0.65);
  border: 1px solid rgba(100, 226, 203, 0.35);
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 12.5px;
}
.pipeline-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-top: 16px;
}
.step-num {
  display: inline-flex;
  width: 30px; height: 30px;
  border-radius: 50%;
  align-items: center; justify-content: center;
  font-weight: 800; font-size: 14px;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  color: #04121e;
  margin-bottom: 10px;
}
.grid-3 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 18px;
  margin-top: 20px;
}
.section-title {
  margin: 54px 0 14px;
  font-size: clamp(24px, 3vw, 32px);
  letter-spacing: -0.025em;
}
.section-sub {
  margin: -6px 0 20px;
  color: var(--muted);
  font-size: 16px;
}
.glass-card h2 { font-size: 19px; margin: 0 0 8px; }
.glass-card h3 { font-size: 17px; margin: 22px 0 8px; color: #bae6fd; }
.glass-card p, .glass-card li { color: #c4d9ed; font-size: 15px; }
.price { font-size: 34px; font-weight: 800; color: var(--accent); margin: 8px 0; }
.billing-switch {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px;
  border-radius: 999px;
  background: rgba(9, 20, 36, 0.72);
  border: 1px solid var(--border);
  margin-bottom: 8px;
}
.comp-table-wrap { overflow-x: auto; }
table.comp-table { width: 100%; border-collapse: collapse; font-size: 14.5px; }
table.comp-table th, table.comp-table td {
  padding: 13px 16px;
  text-align: left;
  border-bottom: 1px solid rgba(148, 210, 255, 0.12);
}
table.comp-table th { color: #eef6ff; font-weight: 700; }
table.comp-table td { color: #c4d9ed; }
.badge-yes { color: var(--accent); font-weight: 700; }
details.faq-item {
  border-radius: 16px;
  padding: 16px 20px;
  background: rgba(11, 24, 44, 0.56);
  border: 1px solid var(--border);
  margin-bottom: 12px;
  backdrop-filter: blur(18px);
}
details.faq-item summary {
  cursor: pointer;
  font-weight: 700;
  color: var(--text);
  list-style: none;
}
details.faq-item p { margin: 10px 0 0; color: #c4d9ed; font-size: 14.5px; }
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
  background: rgba(5, 12, 22, 0.8);
  border: 1px solid rgba(125, 211, 252, 0.16);
  padding: 15px;
  border-radius: 14px;
  overflow: auto;
  font-size: 13px;
  color: #c8daec;
}
footer.glass-footer {
  margin-top: 56px;
  padding: 20px 24px;
  border-radius: 18px;
  background: rgba(10, 22, 39, 0.54);
  border: 1px solid var(--border);
  backdrop-filter: blur(18px);
  color: var(--muted);
  font-size: 14px;
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}
@media (max-width: 960px) {
  .playground-grid { grid-template-columns: 1fr; }
  .pipeline-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 600px) {
  .pipeline-grid { grid-template-columns: 1fr; }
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
          <a class="btn primary" style="padding:7px 15px;font-size:13.5px;" href="{INSTALL_URL}">Install Free</a>
        </nav>
      </header>
    </div>

    {body_html}

    <footer class="glass-footer">
      <span>© 2026–2027 Arun LLC · PR Guard AI</span>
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
    """Render the flagship interactive animated glassmorphism web app homepage."""
    status_label = "Live on mcp.arunkhatua.me · Ready for Your Repos" if configured else "Awaiting GitHub App Setup"
    body = f"""
    <section class="hero-center">
      <span class="pill"><span class="pill-dot"></span>{status_label}</span>
      <h1><span class="grad-text">Catch bugs, block leaked secrets,</span> and auto-fix PRs in 1 click</h1>
      <p class="lead">
        <strong>PR Guard AI</strong> delivers millisecond deterministic secret blocking, inline Check Run line annotations, 1-click GitHub <code>Commit suggestion</code> patches, and staff-grade AI code review—with zero YAML config and zero code retention.
      </p>
      <div class="cta cta-center">
        <a class="btn primary" href="{INSTALL_URL}">Install Free on GitHub →</a>
        <a class="btn" href="#playground">Try Live Scanner ↓</a>
        <a class="btn" href="#plans">Compare Plans</a>
      </div>
    </section>

    <section class="metrics-strip">
      <div class="metric-box"><div class="metric-val">&lt; 50ms</div><div class="metric-lbl">Static + Deterministic AST Scan</div></div>
      <div class="metric-box"><div class="metric-val">47 Rules</div><div class="metric-lbl">15 Secrets + 26 Multi-Lang/Supply-Chain + 6 AST</div></div>
      <div class="metric-box"><div class="metric-val">Auto-Label</div><div class="metric-lbl">Thread Replies · Learnings · Pre-Commit</div></div>
      <div class="metric-box"><div class="metric-val">0 Bytes</div><div class="metric-lbl">Customer Source Code Stored</div></div>
    </section>

    <div class="glass-card" id="playground" style="--d:0;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:14px;">
        <div>
          <span class="pill" style="margin-bottom:8px;">Interactive Live Engine + Public GitHub PR Scanner</span>
          <h2 style="margin:0;font-size:24px;">Test Any Diff or Scan Any Public GitHub PR Live</h2>
        </div>
        <button class="btn primary" id="runScanBtn" type="button">Run Live Guard Scan →</button>
      </div>

      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:12px;padding:12px;border-radius:14px;background:rgba(7,16,32,0.55);border:1px solid var(--border);">
        <input id="publicPrInput" type="text" placeholder="Paste any public GitHub PR URL or owner/repo (e.g. openai/whisper#2962)" aria-label="Public GitHub PR URL or repository" style="flex:1;min-width:240px;padding:10px 12px;border-radius:10px;border:1px solid rgba(135,198,255,0.22);background:rgba(4,9,18,0.85);color:var(--ink);font-family:inherit;font-size:13.5px;" />
        <button class="btn" id="scanPublicBtn" type="button">Scan Public PR →</button>
        <div style="display:flex;gap:6px;flex-wrap:wrap;width:100%;align-items:center;font-size:12.5px;color:var(--muted);">
          <span>Try live public PRs (read-only):</span>
          <button class="tab-btn pub-ex" type="button" data-pr="openai/whisper#2962">openai/whisper#2962</button>
          <button class="tab-btn pub-ex" type="button" data-pr="deepspeedai/DeepSpeed#9333">deepspeedai/DeepSpeed#9333</button>
          <button class="tab-btn pub-ex" type="button" data-pr="TorchIO-project/torchio#1571">TorchIO-project/torchio#1571</button>
        </div>
      </div>

      <div class="tab-row" id="presetTabs">
        <button class="tab-btn active" type="button" data-preset="secrets">Secret Leak + RCE</button>
        <button class="tab-btn" type="button" data-preset="ast">Python AST Bugs</button>
        <button class="tab-btn" type="button" data-preset="yaml">YAML + TLS + Bare Except</button>
        <button class="tab-btn" type="button" data-preset="actions">GitHub Actions Injection</button>
        <button class="tab-btn" type="button" data-preset="polyglot">JS / Docker / Supply-Chain</button>
        <button class="tab-btn" type="button" data-preset="clean">Clean Diff</button>
      </div>

      <div class="playground-grid">
        <div>
          <textarea class="code-input" id="diffEditor" aria-label="Pull request diff input" spellcheck="false"></textarea>
          <p style="margin:8px 0 0;font-size:13px;color:var(--muted);">
            Paste any diff or scan any public GitHub PR read-only in memory—calls <code>POST /api/demo-scan</code> &amp; <code>POST /api/scan-public-pr</code> live without touching the target repo.
          </p>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
            <strong>Check Run Verdict</strong>
            <span class="pill" id="verdictPill">Ready</span>
          </div>
          <div id="scanResults"></div>
        </div>
      </div>
    </div>

    <h2 class="section-title">How Every Pull Request Is Guarded</h2>
    <p class="section-sub">Fast, quiet, and actionable from local pre-commit to GitHub merge.</p>
    <section class="pipeline-grid">
      <div class="glass-card" style="--d:1;">
        <div class="step-num">1</div>
        <h2>PR, Thread &amp; CLI Triggers</h2>
        <p>Auto-runs on PRs, Check <em>Re-run</em>, inline thread replies (<code>@pr-guard</code>), slash commands (<code>/review</code>, <code>/explain</code>, <code>/security</code>, <code>/summary</code>, <code>/learn</code>), or offline via <code>pre-commit</code>.</p>
      </div>
      <div class="glass-card" style="--d:2;">
        <div class="step-num">2</div>
        <h2>47-Rule + AST Engine</h2>
        <p>Scans diffs + Python ASTs in memory for 15 secrets, 26 multi-lang/supply-chain/conflict risks, and 6 AST structural bugs without an LLM key.</p>
      </div>
      <div class="glass-card" style="--d:3;">
        <div class="step-num">3</div>
        <h2>1-Click Fixes &amp; Auto-Labels</h2>
        <p>Posts native GitHub <code>suggestion</code> patches, Check annotations, and automatic PR labels (<code>size/XS..XL</code>, <code>security-risk</code>, <code>needs-tests</code>).</p>
      </div>
      <div class="glass-card" style="--d:4;">
        <div class="step-num">4</div>
        <h2>Symbol Graph + Learnings</h2>
        <p>Upserts one executive comment per PR with a function Mermaid graph and respects repo <code>/learn</code> rules &amp; <code>.prguard.yml</code>.</p>
      </div>
    </section>

    <h2 class="section-title">Built-In Detection Coverage</h2>
    <div class="glass-card" style="--d:1;">
      <div class="tab-row" id="ruleTabs">
        <button class="tab-btn active" type="button" data-rule="secrets">Secret Detectors (15)</button>
        <button class="tab-btn" type="button" data-rule="ast">Deterministic AST (6)</button>
        <button class="tab-btn" type="button" data-rule="autofix">1-Click Auto-Fix Rules</button>
        <button class="tab-btn" type="button" data-rule="security">Supply-Chain · JS · Go · Docker</button>
        <button class="tab-btn" type="button" data-rule="config">Labels · Thread Q&amp;A · CLI</button>
      </div>
      <div id="rulePanel"></div>
    </div>

    <h2 class="section-title">PR Guard AI vs CodeRabbit &amp; Generic AI Bots</h2>
    <div class="glass-card comp-table-wrap" style="--d:2;">
      <table class="comp-table">
        <thead>
          <tr>
            <th>Capability</th>
            <th>PR Guard AI</th>
            <th>Generic AI / CodeRabbit</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Zero-Key AST + Secret Gate</strong></td>
            <td class="badge-yes">✓ &lt;50ms 47-rule + AST taint/dead-code scan with no LLM API cost</td>
            <td>3-minute LLM pipeline / paid tier for security gating</td>
          </tr>
          <tr>
            <td><strong>Auto PR Labels &amp; Supply-Chain Guard</strong></td>
            <td class="badge-yes">✓ Auto-applies <code>size/*</code>, <code>security-risk</code>, <code>needs-tests</code> + catches conflict markers &amp; unpinned deps</td>
            <td>Manual setup or missing pre-commit guard</td>
          </tr>
          <tr>
            <td><strong>1-Click Fixes + Thread Replies + Learnings</strong></td>
            <td class="badge-yes">✓ Inline <code>suggestion</code> patches + <code>@pr-guard</code> thread Q&amp;A + <code>/learn</code> repo memory</td>
            <td>Paid seats for interactive workflows</td>
          </tr>
          <tr>
            <td><strong>Offline CLI, Pre-Commit &amp; Docker</strong></td>
            <td class="badge-yes">✓ Free <code>pr-guard scan</code> CLI, <code>.pre-commit-hooks.yaml</code> &amp; self-host <code>Dockerfile</code></td>
            <td>Enterprise-only self-hosting</td>
          </tr>
          <tr>
            <td><strong>Code Privacy</strong></td>
            <td class="badge-yes">✓ Strict in-memory diffs · Zero retention</td>
            <td>Closed SaaS cloud processing</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:14px;flex-wrap:wrap;margin-top:54px;">
      <div>
        <h2 class="section-title" id="plans" style="margin:0 0 8px;">Simple Plans for Every Team</h2>
        <p class="section-sub" style="margin:0;">Start free forever with 50 PR scans/month—no credit card required.</p>
      </div>
      <div class="billing-switch" id="billingToggle">
        <button class="tab-btn active" type="button" data-cycle="monthly">Monthly</button>
        <button class="tab-btn" type="button" data-cycle="yearly">Yearly · Save 17%</button>
      </div>
    </div>

    <section class="grid-3">
      <div class="glass-card" style="--d:2;display:flex;flex-direction:column;">
        <h2>Free</h2>
        <div class="price">$0 <span style="font-size:14px;color:var(--muted);font-weight:500;">/ month</span></div>
        <ul style="flex:1;">
          <li>50 PR scans / month</li>
          <li>1-click inline fixes, Auto-Labels &amp; Check runs</li>
          <li>All 47 secret, multi-lang, supply-chain &amp; AST rules</li>
          <li>AST symbol Mermaid graph, thread Q&amp;A &amp; offline CLI</li>
        </ul>
        <a class="btn" style="margin-top:14px;justify-content:center;" href="{INSTALL_URL}">Install Free →</a>
      </div>
      <div class="glass-card" style="--d:3;display:flex;flex-direction:column;border-color:rgba(100,226,203,0.45);">
        <span class="pill" style="margin-bottom:10px;align-self:flex-start;">Most Popular</span>
        <h2>Pro</h2>
        <div class="price" id="proPrice">$19 <span style="font-size:14px;color:var(--muted);font-weight:500;">/ month</span></div>
        <ul style="flex:1;">
          <li>500 PR reviews / month</li>
          <li>Staff-grade AI bug &amp; edge-case review</li>
          <li>Custom <code>.prguard.yml</code> + <code>/review</code> <code>/security</code> <code>/summary</code></li>
          <li>Email support at {SUPPORT_EMAIL}</li>
        </ul>
        <a class="btn primary" style="margin-top:14px;justify-content:center;" href="{INSTALL_URL}">Start with PR Guard AI →</a>
      </div>
      <div class="glass-card" style="--d:4;display:flex;flex-direction:column;">
        <h2>Team (Per Seat)</h2>
        <div class="price" id="teamPrice">$12 <span style="font-size:14px;color:var(--muted);font-weight:500;">/ user / mo</span></div>
        <ul style="flex:1;">
          <li>2,500 base + 500/seat PR reviews / mo</li>
          <li>Organization-wide security enforcement</li>
          <li>Custom team AI review instructions</li>
          <li>Priority email support</li>
        </ul>
        <a class="btn" style="margin-top:14px;justify-content:center;" href="{INSTALL_URL}">Install on Organization →</a>
      </div>
    </section>

    <div class="glass-card" style="--d:3;margin-top:26px;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
        <div>
          <h2 style="margin:0 0 4px;">Optional <code>.prguard.yml</code> in 10 Seconds</h2>
          <p style="margin:0;">Zero YAML required to start—drop this file in your repo root only when you want custom rules.</p>
        </div>
        <button class="btn" id="copyCfgBtn" type="button">Copy .prguard.yml</button>
      </div>
      <pre class="manifest-pre" id="cfgPreview" style="margin-top:14px;margin-bottom:0;">ignore_paths:
  - "tests/**"
  - "docs/**"
disable_rules:
  - "Bare except clause"
enable_ai: true
auto_label: true
custom_instructions: "Prioritize auth checks and SQL injection safety."</pre>
    </div>

    <h2 class="section-title">Frequently Asked Questions</h2>
    <details class="faq-item" open>
      <summary>Can I test PR Guard AI on any public GitHub repository before installing?</summary>
      <p>Yes. Paste any public GitHub PR URL or <code>owner/repo</code> into the Live Scanner above to scan it read-only in memory without modifying or commenting on that repository. Installing the GitHub App enables automatic reviews, 1-click inline suggestions, Check Runs, and Auto-Labels on every push.</p>
    </details>
    <details class="faq-item">
      <summary>Does PR Guard AI store my repository code or train AI models?</summary>
      <p>No. Pull request diffs are scanned strictly in memory and discarded immediately after posting review comments and Check Runs. Customer code is never saved to disk or used to train models.</p>
    </details>
    <details class="faq-item">
      <summary>Do I need to configure GitHub Actions workflows?</summary>
      <p>No YAML needed—install the GitHub App once in 1 click and every opened or updated Pull Request is guarded automatically.</p>
    </details>
    <details class="faq-item">
      <summary>How do 1-click auto-fixes work?</summary>
      <p>For deterministic bugs and security fixes (such as <code>shell=False</code>, <code>yaml.safe_load</code>, <code>verify=True</code>, <code>rejectUnauthorized: true</code>, <code>except Exception:</code>, <code>https://</code>, and <code>hashlib.sha256</code>), PR Guard AI posts native GitHub <code>suggestion</code> blocks directly on the diff line so maintainers apply them in one click.</p>
    </details>

    <div class="glass-card" style="--d:2;margin-top:32px;text-align:center;padding:34px 24px;">
      <h2 style="font-size:28px;margin:0 0 10px;">Ready to Guard Every Pull Request?</h2>
      <p style="max-width:56ch;margin:0 auto 20px;">Install PR Guard AI across your personal or organization repositories in seconds—free for up to 50 PRs/month.</p>
      <div class="cta cta-center">
        <a class="btn primary" href="{INSTALL_URL}">Install Free on GitHub →</a>
        <a class="btn" href="docs.html">Read Documentation</a>
      </div>
    </div>
    """
    extra = f"""
    <script>
      (function () {{
        const apiOrigin = window.location.origin.includes('arunkhatua.me') ? window.location.origin : '{BACKEND_ORIGIN}';
        const presets = {{
          secrets: [
            'diff --git a/worker/deploy.py b/worker/deploy.py',
            '+++ b/worker/deploy.py',
            '@@ -10,1 +42,4 @@',
            '+AWS_KEY = "AKIA1234567890ABCDEF"',
            '+subprocess.run(cmd, shell=True)',
            '+def cache_items(items=[]):'
          ].join('\\n'),
          ast: [
            'diff --git a/api/users.py b/api/users.py',
            '+++ b/api/users.py',
            '@@ -1,0 +1,16 @@',
            '+async def fetch_user(cursor, user_id: str, mode: str):',
            '+    q = f"SELECT * FROM users WHERE id = {{user_id}}"',
            '+    cursor.execute(q)',
            '+    requests.get("https://auth.internal/check", timeout=2)',
            '+    if mode == "admin":',
            '+        return {{"role": "admin", "role": "superuser"}}',
            '+    elif mode == "admin":',
            '+        return None',
            '+    try:',
            '+        return {{"ok": True}}',
            '+        unused = 1',
            '+    except Exception:',
            '+        pass'
          ].join('\\n'),
          yaml: [
            'diff --git a/api/client.py b/api/client.py',
            '+++ b/api/client.py',
            '@@ -5,0 +18,4 @@',
            '+cfg = yaml.load(raw_payload)',
            '+resp = requests.get("https://api.internal/health", verify=False)',
            '+except:',
            '+    pass'
          ].join('\\n'),
          actions: [
            'diff --git a/.github/workflows/pr.yml b/.github/workflows/pr.yml',
            '+++ b/.github/workflows/pr.yml',
            '@@ -1,0 +12,1 @@',
            '+        run: echo "${{{{ github.event.pull_request.title }}}}"'
          ].join('\\n'),
          polyglot: [
            'diff --git a/Dockerfile b/Dockerfile',
            '+++ b/Dockerfile',
            '@@ -1,0 +1,3 @@',
            '+FROM ubuntu:latest',
            '+USER root',
            '+RUN curl -sSL http://get.example.com/install.sh | sh',
            'diff --git a/server/run.js b/server/run.js',
            '+++ b/server/run.js',
            '@@ -1,0 +10,2 @@',
            '+const agent = {{ rejectUnauthorized: false }};',
            '+child_process.exec("rm -rf " + userDir);',
            'diff --git a/package.json b/package.json',
            '+++ b/package.json',
            '@@ -1,0 +4,1 @@',
            '+    "left-pad": "*"'
          ].join('\\n'),
          clean: [
            'diff --git a/src/math_utils.py b/src/math_utils.py',
            '+++ b/src/math_utils.py',
            '@@ -1,0 +1,2 @@',
            '+def add(a: int, b: int) -> int:',
            '+    return a + b'
          ].join('\\n')
        }};

        const editor = document.getElementById('diffEditor');
        const resultsEl = document.getElementById('scanResults');
        const verdictEl = document.getElementById('verdictPill');
        const runBtn = document.getElementById('runScanBtn');
        const publicInput = document.getElementById('publicPrInput');
        const scanPublicBtn = document.getElementById('scanPublicBtn');

        function renderFindings(data) {{
          resultsEl.textContent = '';
          const findings = data.findings || [];
          const sig = data.signals || null;
          const isCrit = data.conclusion === 'action_required';
          const sizeTag = sig && sig.size_label ? ' · Size ' + sig.size_label + ' (~' + (sig.est_minutes || 1) + 'm)' : '';
          verdictEl.textContent = isCrit
            ? 'action_required · ' + findings.length + ' findings' + sizeTag
            : (findings.length ? 'warning · ' + findings.length + ' findings' + sizeTag : 'success · 0 issues' + sizeTag);
          verdictEl.style.borderColor = isCrit ? 'rgba(251,113,133,0.6)' : 'rgba(100,226,203,0.4)';
          verdictEl.style.color = isCrit ? '#fda4af' : '#64e2cb';

          if (data.pr_url) {{
            const prCard = document.createElement('div');
            prCard.className = 'finding-item';
            prCard.textContent = 'Scanned Public PR: ' + data.repo + '#' + data.pr_number + (data.pr_title ? ' — ' + data.pr_title : '');
            resultsEl.appendChild(prCard);
          }}
          if (data.labels && data.labels.length) {{
            const lblBox = document.createElement('div');
            lblBox.className = 'finding-item';
            lblBox.textContent = 'Auto PR Labels: ' + data.labels.join(', ');
            resultsEl.appendChild(lblBox);
          }}
          if (sig && sig.changed_symbols && Object.keys(sig.changed_symbols).length) {{
            const syms = Object.entries(sig.changed_symbols).map(function (kv) {{
              return kv[0] + ' (' + kv[1].join(', ') + ')';
            }});
            const symBox = document.createElement('div');
            symBox.className = 'finding-item';
            symBox.textContent = 'AST Symbols Touched: ' + syms.join(' · ');
            resultsEl.appendChild(symBox);
          }}
          if (sig && sig.missing_tests) {{
            const cov = document.createElement('div');
            cov.className = 'finding-item';
            cov.textContent = 'Test Coverage Guard: production code changed without matching test file updates.';
            resultsEl.appendChild(cov);
          }}
          if (sig && sig.sensitive_files && sig.sensitive_files.length) {{
            const ops = document.createElement('div');
            ops.className = 'finding-item';
            ops.textContent = 'Sensitive Ops/Config Modified: ' + sig.sensitive_files.join(', ');
            resultsEl.appendChild(ops);
          }}

          if (!findings.length) {{
            const okBox = document.createElement('div');
            okBox.className = 'finding-item';
            okBox.textContent = '✓ No leaked secrets or unsafe sinks detected across +' + (data.stats ? data.stats.additions : 0) + ' added lines.';
            resultsEl.appendChild(okBox);
            return;
          }}

          findings.slice(0, 8).forEach(function (f) {{
            const card = document.createElement('div');
            card.className = 'finding-item' + (f.severity === 'critical' ? ' crit' : '');
            const tag = document.createElement('span');
            tag.className = 'sev-tag ' + (f.severity === 'critical' ? 'sev-crit' : 'sev-warn');
            tag.textContent = f.severity + ' · ' + f.file + (f.line ? ':' + f.line : '');
            const title = document.createElement('div');
            title.style.fontWeight = '700';
            title.style.marginTop = '6px';
            title.textContent = f.title;
            const rec = document.createElement('div');
            rec.style.fontSize = '13.5px';
            rec.style.color = '#c4d9ed';
            rec.style.marginTop = '4px';
            rec.textContent = f.recommendation;
            card.appendChild(tag);
            card.appendChild(title);
            card.appendChild(rec);

            if (f.suggestion) {{
              const patch = document.createElement('div');
              patch.className = 'patch-box';
              const codeLine = document.createElement('div');
              codeLine.textContent = '+ ' + f.suggestion;
              const applyBtn = document.createElement('button');
              applyBtn.className = 'tab-btn';
              applyBtn.type = 'button';
              applyBtn.style.marginTop = '8px';
              applyBtn.textContent = 'Apply 1-Click Suggestion';
              applyBtn.addEventListener('click', function () {{
                applyBtn.textContent = 'Committed suggestion ✓';
                applyBtn.classList.add('active');
              }});
              patch.appendChild(codeLine);
              patch.appendChild(applyBtn);
              card.appendChild(patch);
            }}
            resultsEl.appendChild(card);
          }});
        }}

        async function runLiveScan() {{
          runBtn.textContent = 'Scanning...';
          try {{
            const res = await fetch(apiOrigin + '/api/demo-scan', {{
              method: 'POST',
              headers: {{ 'Content-Type': 'application/json' }},
              body: JSON.stringify({{ diff: editor.value }})
            }});
            if (res.ok) {{
              renderFindings(await res.json());
            }}
          }} catch (_) {{
            verdictEl.textContent = 'Offline preview';
          }} finally {{
            runBtn.textContent = 'Run Live Guard Scan →';
          }}
        }}

        async function scanPublicPr(target) {{
          const ref = (target || (publicInput && publicInput.value) || '').trim();
          if (!ref) {{
            return;
          }}
          if (publicInput) {{
            publicInput.value = ref;
          }}
          scanPublicBtn.textContent = 'Fetching PR...';
          verdictEl.textContent = 'Scanning public PR...';
          try {{
            const res = await fetch(apiOrigin + '/api/scan-public-pr', {{
              method: 'POST',
              headers: {{ 'Content-Type': 'application/json' }},
              body: JSON.stringify({{ pr_url: ref }})
            }});
            const body = await res.json();
            if (res.ok) {{
              if (body.diff_preview) {{
                editor.value = body.diff_preview;
              }}
              renderFindings(body);
            }} else {{
              resultsEl.textContent = '';
              const errBox = document.createElement('div');
              errBox.className = 'finding-item crit';
              errBox.textContent = body.detail || 'Could not scan that public PR.';
              resultsEl.appendChild(errBox);
              verdictEl.textContent = 'Scan error';
            }}
          }} catch (_) {{
            verdictEl.textContent = 'Network error';
          }} finally {{
            scanPublicBtn.textContent = 'Scan Public PR →';
          }}
        }}

        if (scanPublicBtn) {{
          scanPublicBtn.addEventListener('click', function () {{ scanPublicPr(); }});
        }}
        document.querySelectorAll('.pub-ex').forEach(function (btn) {{
          btn.addEventListener('click', function () {{
            scanPublicPr(btn.dataset.pr);
          }});
        }});

        document.querySelectorAll('#presetTabs .tab-btn').forEach(function (btn) {{
          btn.addEventListener('click', function () {{
            document.querySelectorAll('#presetTabs .tab-btn').forEach(function (b) {{ b.classList.remove('active'); }});
            btn.classList.add('active');
            editor.value = presets[btn.dataset.preset] || presets.secrets;
            runLiveScan();
          }});
        }});
        runBtn.addEventListener('click', runLiveScan);
        editor.value = presets.secrets;
        runLiveScan();

        const ruleDetails = {{
          secrets: [
            'AWS Access Keys (AKIA... / ASIA...) & Private Key Headers',
            'GitHub PAT & App Tokens (ghp_, gho_, ghs_, github_pat_)',
            'OpenAI, Anthropic & OpenRouter Keys (sk-..., sk-ant-...)',
            'Stripe Live (sk_live_, rk_live_), SendGrid (SG.), Twilio (SK...), npm & PyPI tokens',
            'Google API (AIza), Hugging Face (hf_), Slack (xox...), DB URIs & hardcoded JWTs'
          ],
          ast: [
            'AST Taint Flow: tracks dynamic f-strings / + / .format() variables into SQL execute() & shell sinks (no LLM key needed)',
            'Async Event-Loop Guard: detects blocking time.sleep(), requests.*, urlopen(), subprocess.* inside async def',
            'Silent Error Swallowing: catches multi-line except Exception: pass blocks without logging or re-raising',
            'Dead & Redundant Logic: flags unreachable code after return/raise, duplicate elif conditions & duplicate dict keys',
            'Symbol Blast Radius: maps modified Python functions & classes inside the Mermaid PR diagram'
          ],
          autofix: [
            'subprocess.*(shell=True) → Auto-suggests shell=False',
            'yaml.load(data) → Auto-suggests yaml.safe_load(data)',
            'verify=False TLS bypass → Auto-suggests verify=True',
            'Plain http:// remote URL → Auto-suggests https://',
            'except: bare handler → Auto-suggests except Exception: · hashlib.md5/sha1 → hashlib.sha256'
          ],
          security: [
            'Python: eval()/exec(), os.system(), pickle.loads(), SQL f-string/concat, mutable defaults, Git conflict markers',
            'JS / TS: child_process.exec(), new Function(), .innerHTML / dangerouslySetInnerHTML XSS, Node TLS bypass',
            'Go: exec.Command("sh", "-c", ...) shell command injection',
            'Docker, CI & Supply-Chain: unpinned FROM :latest, USER root, chmod 777, curl | sh, @main Actions, floating * package.json deps',
            'Reliability: Missing HTTP timeout=, leftover breakpoint()/debugger;'
          ],
          config: [
            'Slash commands: /review, /security, /summary, /explain, /learn <rule>, /help + Check Run Re-run',
            'Interactive Thread Q&A: reply @pr-guard inside any inline review comment thread',
            'Auto PR Labels: size/XS..XL, security-risk, and needs-tests (toggleable via auto_label)',
            'Offline CLI & Pre-Commit: pr-guard scan --staged, .pre-commit-hooks.yaml & self-host Dockerfile',
            '.prguard.yml: ignore_paths globs, disable_rules, enable_ai, auto_label & custom_instructions'
          ]
        }};
        const rulePanel = document.getElementById('rulePanel');
        function showRuleTab(key) {{
          rulePanel.textContent = '';
          const ul = document.createElement('ul');
          ul.style.margin = '4px 0 0';
          (ruleDetails[key] || []).forEach(function (item) {{
            const li = document.createElement('li');
            li.textContent = item;
            ul.appendChild(li);
          }});
          rulePanel.appendChild(ul);
        }}
        document.querySelectorAll('#ruleTabs .tab-btn').forEach(function (btn) {{
          btn.addEventListener('click', function () {{
            document.querySelectorAll('#ruleTabs .tab-btn').forEach(function (b) {{ b.classList.remove('active'); }});
            btn.classList.add('active');
            showRuleTab(btn.dataset.rule);
          }});
        }});
        showRuleTab('secrets');

        const proPrice = document.getElementById('proPrice');
        const teamPrice = document.getElementById('teamPrice');
        document.querySelectorAll('#billingToggle .tab-btn').forEach(function (btn) {{
          btn.addEventListener('click', function () {{
            document.querySelectorAll('#billingToggle .tab-btn').forEach(function (b) {{ b.classList.remove('active'); }});
            btn.classList.add('active');
            const yearly = btn.dataset.cycle === 'yearly';
            proPrice.innerHTML = yearly
              ? '$15.83 <span style="font-size:14px;color:var(--muted);font-weight:500;">/ mo ($190/yr)</span>'
              : '$19 <span style="font-size:14px;color:var(--muted);font-weight:500;">/ month</span>';
            teamPrice.innerHTML = yearly
              ? '$10 <span style="font-size:14px;color:var(--muted);font-weight:500;">/ seat/mo ($120/yr)</span>'
              : '$12 <span style="font-size:14px;color:var(--muted);font-weight:500;">/ user / mo</span>';
          }});
        }});

        const copyBtn = document.getElementById('copyCfgBtn');
        const cfgPreview = document.getElementById('cfgPreview');
        if (copyBtn && cfgPreview && navigator.clipboard) {{
          copyBtn.addEventListener('click', function () {{
            navigator.clipboard.writeText(cfgPreview.textContent).then(function () {{
              copyBtn.textContent = 'Copied!';
              setTimeout(function () {{ copyBtn.textContent = 'Copy .prguard.yml'; }}, 1800);
            }});
          }});
        }}
      }})();
    </script>
    """
    return render_page(
        title="PR Guard AI — 1-Click PR Security Guard & AI Code Reviewer | Arun LLC",
        description="GitHub App for millisecond secret blocking, 1-click Commit Suggestion fixes, Check Run annotations, and AI PR diff review.",
        active_nav="home",
        body_html=body,
        extra_script=extra,
    )


def render_setup_page() -> str:
    """Render the 1-Click GitHub App Manifest registration page."""
    body = f"""
    <div class="glass-card" style="--d:0;max-width:820px;margin:0 auto;">
      <span class="pill"><span class="pill-dot"></span>Self-Hosted Manifest Setup</span>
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
              issues: "read",
              metadata: "read"
            },
            default_events: [
              "pull_request",
              "issue_comment"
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
        description="Self-hosted 1-Click GitHub App manifest registration for PR Guard AI.",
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
        "auto_label: true\n"
        "custom_instructions: 'Prioritize auth checks and SQL injection safety.'\n"
    )
    body = f"""
    <div class="glass-card" style="--d:0;max-width:920px;margin:0 auto;">
      <span class="pill"><span class="pill-dot"></span>Quickstart &amp; Reference</span>
      <h1><span class="grad-text">Documentation</span> &amp; <code>.prguard.yml</code></h1>
      <p class="lead">Install PR Guard AI in one click with zero GitHub Actions YAML files required—or run locally with <code>pre-commit</code>.</p>

      <h3>1. Install on Any Repository</h3>
      <ol>
        <li>Open <a href="{INSTALL_URL}">Install PR Guard AI</a> and choose your account or organization repositories.</li>
        <li>Open or update any Pull Request (<code>opened</code>, <code>synchronize</code>, or <code>reopened</code>), or click <strong>Re-run</strong> on a Check Run.</li>
        <li>Review the upserted executive report with its Mermaid symbol blast-radius graph, automatic PR labels, test-coverage guard, exact line annotations in <strong>Files changed</strong>, and click <strong>Commit suggestion</strong> on 1-click fixes.</li>
      </ol>

      <h3>2. PR Comment &amp; Thread Slash Commands</h3>
      <ul>
        <li><code>/review</code> or <code>@pr-guard</code> — Runs the full PR review (report + Mermaid diagram + inline fixes + auto-labels + optional AI pass).</li>
        <li><code>/security</code> — Posts a focused security audit across secrets, RCE sinks, XSS, TLS, and container/CI risks.</li>
        <li><code>/summary</code> — Generates a concise walkthrough, size badge, and Mermaid blast-radius graph.</li>
        <li><code>/explain</code> — Walks through changed files and AST-extracted functions/classes.</li>
        <li><code>/learn &lt;rule&gt;</code> — Saves a persistent repository preference (or <code>/learnings clear</code>).</li>
        <li><code>@pr-guard</code> inside any inline review comment thread — Explains or suppresses that rule right in the thread.</li>
        <li><code>/help</code> — Replies in the PR with available commands and <code>.prguard.yml</code> hints.</li>
      </ul>

      <h3>3. Optional Per-Repo Configuration (<code>.prguard.yml</code>)</h3>
      <pre class="manifest-pre">{html.escape(yaml_sample)}</pre>

      <h3>4. What Gets Checked Automatically (47 Rules)</h3>
      <ul>
        <li><strong>Secrets &amp; Conflict Markers (16 Critical → blocks Check Run)</strong>: AWS keys, GitHub tokens, OpenAI/Anthropic/OpenRouter keys, Stripe live, SendGrid, Twilio, npm, PyPI, Google API, Hugging Face, Slack, Private Keys, DB URIs, hardcoded JWTs, and Git merge conflict markers.</li>
        <li><strong>Deterministic Python AST (6 Rules · Zero LLM Key Needed)</strong>: variable taint flow into SQL <code>.execute()</code> / shell sinks, blocking <code>time.sleep()</code> / <code>requests.*</code> / <code>subprocess.*</code> inside <code>async def</code>, multi-line silent <code>except Exception: pass</code> handlers, unreachable code after terminal statements, duplicate <code>if/elif</code> branches, duplicate dict keys, plus function/class Mermaid blast-radius mapping.</li>
        <li><strong>Multi-Lang Security, Supply-Chain &amp; IaC (25 Rules + 1-Click Fixes)</strong>: <code>subprocess(..., shell=True)</code>, <code>yaml.load()</code>, <code>verify=False</code>, Node <code>rejectUnauthorized: false</code> / <code>NODE_TLS_REJECT_UNAUTHORIZED=0</code>, plain <code>http://</code>, <code>hashlib.md5/sha1</code>, bare <code>except:</code>, Python <code>eval/exec/os.system/pickle</code>, JS <code>child_process.exec</code> / <code>new Function</code>, Go <code>exec.Command("sh", "-c")</code>, SQL interpolation, XSS sinks, unpinned Dockerfile <code>FROM :latest</code> / <code>USER root</code> / <code>chmod 777</code> / <code>curl | sh</code>, floating <code>package.json</code> <code>*</code>/<code>latest</code> deps, GitHub Actions <code>@main</code> refs &amp; script injection, and missing <code>timeout=</code>.</li>
      </ul>
      <p style="margin-top:20px;font-size:13.5px;color:var(--muted);">Run offline before committing with <code>pr-guard scan --staged</code> (or <code>.pre-commit-hooks.yaml</code>), or self-host with <code>docker compose up -d</code> via <a href="{REPO_URL}">GitHub source</a>.</p>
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

    <div class="glass-card" style="--d:0;max-width:880px;margin:0 auto;">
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
        description="Support contact, issue tracker, and onboarding for PR Guard AI by Arun LLC.",
        active_nav="support",
        body_html=body,
        extra_script=extra,
    )


def render_privacy_page() -> str:
    """Render the Privacy Policy page."""
    body = f"""
    <div class="glass-card" style="--d:0;max-width:880px;margin:0 auto;">
      <span class="pill"><span class="pill-dot"></span>Legal &amp; Security</span>
      <h1><span class="grad-text">Privacy Policy</span></h1>
      <p><strong>Effective date:</strong> December 31, 2026 · <strong>Publisher:</strong> Arun LLC</p>

      <h3>1. Data We Access</h3>
      <p>When installed on a GitHub repository, PR Guard AI reads only the metadata and pull request diff payloads sent for repositories you explicitly authorize, plus GitHub Marketplace subscription events (<code>marketplace_purchase</code>) needed to verify your active plan.</p>

      <h3>2. How Data Is Used</h3>
      <ul>
        <li>Pull request diffs are analyzed in memory to detect potential secrets, bugs, and security issues and post review results back to the pull request.</li>
        <li>Source code and diffs are <strong>never used to train AI models</strong> and are not shared with third parties except an explicitly configured LLM inference endpoint when AI review is enabled on a paid plan.</li>
        <li>We store only your GitHub account/organization ID, active plan slug, unit count, monthly check counter, and optional user-created <code>/learn</code> review preference strings (never source code).</li>
      </ul>

      <h3>3. Data Retention &amp; Deletion</h3>
      <p>Usage counters, free/cancelled subscription rows, and saved <code>/learn</code> preferences are automatically purged when you uninstall the GitHub App (<code>installation.deleted</code>), or anytime via <code>/learnings clear</code> or email support.</p>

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
    <div class="glass-card" style="--d:0;max-width:880px;margin:0 auto;">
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
