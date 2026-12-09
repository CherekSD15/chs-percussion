---
name: webapp-testing
description: Toolkit for interacting with and testing local web applications using Playwright. Supports verifying frontend functionality, debugging UI behavior, capturing browser screenshots, and viewing browser logs.
license: Complete terms in LICENSE.txt
---

# Web Application Testing

> **Source:** [anthropics/skills](https://github.com/anthropics/skills) (`skills/webapp-testing`), commit `e4bb5d9` (2026-11-16), Apache 2.0 (see `LICENSE.txt`).
> **Changes for this repo (chs-percussion, re-adapted 2026-12-09):** the setup section below is written for this static site (no `package.json`, no npm, no server framework); the examples write to a private temp folder (not claude.ai's `/mnt/user-data/outputs/`), point at the loopback server and print counts, not page text; the file:// example was removed (the service worker needs http); the check script reports each failure's phase and URL; Node Playwright preferred, with nothing installed into the repo; the Python install is pinned and only with the user's OK; sample-data-only and loopback-only rules. Checked before adding: `scripts/with_server.py` only starts the server command you pass it and polls `localhost`; no outbound network calls, no credential access. The copy installed on 2026-12-07 had been set up for another repo and was taken out after the 2026-12-09 security review.

## Setup in this repo

This repo is a static site: `index.html`, `sw.js`, `manifest.webmanifest`, `icons/`, `img/`, `cal/`. There is nothing to build or install.

**1. Serve it on loopback only.** A service worker needs `http://localhost`, not `file://`:

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Never leave out `--bind 127.0.0.1`: without it, anyone on the same network can read the whole folder, `.git/` included. Even on loopback it serves the whole repo (the workbook and `.git/` too), so start it only for the check and stop it straight afterwards. First make sure port 8000 is free, or you may test another checkout's server: `python3 -c "import socket; socket.socket().bind(('127.0.0.1', 8000))"` fails if it is taken.

**2. Drive it with Node Playwright, from a script outside the repo.** In a Claude Code cloud session, Playwright and Chromium are pre-installed: `require('playwright')` works from any directory and `chromium.launch()` needs no options. Put the script in the session scratchpad or `/tmp`, never in the repo, and don't create a `package.json`. In a local clone without Playwright, ask the user before installing anything, and install it outside the repo.

```js
// check.cjs, kept in the scratchpad: node check.cjs
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch();
  try {
    const context = await browser.newContext();
    const page = await context.newPage();
    let phase = 'online'; const errors = [], failed = [];
    page.on('console', m => { if (m.type() === 'error') errors.push({ phase, text: m.text(), url: m.location().url }); });
    page.on('pageerror', e => errors.push({ phase, text: String(e) }));
    page.on('requestfailed', r => failed.push({ phase, url: r.url(), err: r.failure()?.errorText }));
    await page.goto('http://127.0.0.1:8000/', { waitUntil: 'networkidle' });
    await page.evaluate(() => navigator.serviceWorker.ready);          // service worker active
    const manifest = await page.evaluate(() => fetch('manifest.webmanifest').then(r => r.ok));
    const onlineTitle = await page.title();
    phase = 'offline'; await context.setOffline(true);                 // offline after first visit
    await page.reload({ waitUntil: 'load' });
    const offlineOk = (await page.title()) === onlineTitle;
    console.log(JSON.stringify({ manifest, offlineOk, errors, failed }, null, 1));
  } finally { await browser.close(); }
})();
```

**What "tests pass" means here** (from `REPO-RULES.md`): the pages, the service worker (the app still loads offline after the first visit) and the install manifest load with no console errors.

Fonts come from `fonts.googleapis.com` and `fonts.gstatic.com`:
- **Online phase:** a failed request whose host is exactly one of those two is a sandbox limit only if the session's network refuses that host (check with `curl -sI https://fonts.googleapis.com/`). Say so in your report.
- **Offline phase:** the fonts are expected to fail on a first-visit check, because `sw.js` caches them only once it controls the page. Report it as a known app gap for Stephan (fallback fonts offline). Don't call it a sandbox limit, and don't change `sw.js` for it.
- Every other failure counts, including any error whose URL you can't see.

**Data and output rules:**
- The app shows real students' names and lesson notes, and most students are minors. Write screenshots and logs to the session scratchpad or `/tmp`, never into the repo. Don't paste page content, screenshots or console logs with student data into chat, PR text or outside tools; describe what you checked instead.
- Don't edit `index.html`, `cal/` or `sw.js` to make a check pass. They are rebuilt by `tools/build-app.js` (see `tools/README.md`).

**Python route (ask the user first).** Python Playwright is not pre-installed. With the user's OK, install the version that matches the container's Playwright and browser build (`chromium-1243`): `pip install playwright==1.63.0`. **Do not** run `playwright install`. The container's Chromium is at `/opt/pw-browsers/chromium`, so launch with:

```python
browser = p.chromium.launch(headless=True, executable_path='/opt/pw-browsers/chromium')
```

Without `executable_path`, the pip version looks for a browser build that isn't there and fails. In a local clone with its own `playwright install`, leave `executable_path` out.

## Python route (only when the user asked for it)

Everything below is for the Python route. With the user's OK, write native Python Playwright scripts to test local web applications.

**Helper Scripts Available**:
- `scripts/with_server.py` - Manages server lifecycle (supports multiple servers)

**Read a script before its first use** (don't run code you haven't looked at), then run it with `--help` to see usage. The helper lives at `.claude/skills/webapp-testing/scripts/with_server.py`.

## Decision Tree: Choosing Your Approach

```
User task → Is it static HTML?
    ├─ Yes → Read HTML file directly to identify selectors
    │         ├─ Success → Write Playwright script using selectors
    │         └─ Fails/Incomplete → Treat as dynamic (below)
    │
    └─ No (dynamic webapp) → Is the server already running?
        ├─ No → Run: python3 .claude/skills/webapp-testing/scripts/with_server.py --help
        │        Then use the helper + write simplified Playwright script
        │
        └─ Yes → Reconnaissance-then-action:
            1. Navigate and wait for networkidle
            2. Take screenshot or inspect DOM
            3. Identify selectors from rendered state
            4. Execute actions with discovered selectors
```

## Example: Using with_server.py

To start a server, run `--help` first, then use the helper:

**Single server:**
```bash
python3 .claude/skills/webapp-testing/scripts/with_server.py --server "python3 -m http.server 8000 --bind 127.0.0.1" --port 8000 -- python your_automation.py
```

**Multiple servers (upstream example; this repo has only the static server):**
```bash
python3 .claude/skills/webapp-testing/scripts/with_server.py \
  --server "cd backend && python server.py" --port 3000 \
  --server "cd frontend && npm run dev" --port 5173 \
  -- python your_automation.py
```

To create an automation script, include only Playwright logic (servers are managed automatically):
```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True) # Always launch chromium in headless mode
    page = browser.new_page()
    page.goto('http://127.0.0.1:8000') # Server already running and ready
    page.wait_for_load_state('networkidle') # CRITICAL: Wait for JS to execute
    # ... your automation logic
    browser.close()
```

## Reconnaissance-Then-Action Pattern

1. **Inspect rendered DOM**:
   ```python
   page.screenshot(path='/tmp/inspect.png', full_page=True)
   content = page.content()
   page.locator('button').all()
   ```

2. **Identify selectors** from inspection results

3. **Execute actions** using discovered selectors

## Common Pitfall

❌ **Don't** inspect the DOM before waiting for `networkidle` on dynamic apps
✅ **Do** wait for `page.wait_for_load_state('networkidle')` before inspection

## Best Practices

- **Use the bundled script once you've read it** - `scripts/with_server.py` handles starting and stopping a server. Use `--help` to see usage.
- Use `sync_playwright()` for synchronous scripts
- Always close the browser when done
- Use descriptive selectors: `text=`, `role=`, CSS selectors, or IDs
- Add appropriate waits: `page.wait_for_selector()` or `page.wait_for_timeout()`

## Reference Files

- **examples/** - Examples showing common patterns:
  - `element_discovery.py` - Counting buttons, links and inputs on a page
  - `console_logging.py` - Capturing console logs during automation