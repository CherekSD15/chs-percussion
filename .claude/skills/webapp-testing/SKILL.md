---
name: webapp-testing
description: Toolkit for interacting with and testing local web applications using Playwright. Supports verifying frontend functionality, debugging UI behavior, capturing browser screenshots, and viewing browser logs.
license: Complete terms in LICENSE.txt
---

# Web Application Testing

> **Source:** [anthropics/skills](https://github.com/anthropics/skills) (`skills/webapp-testing`), commit `e4bb5d9` (2026-11-16), Apache 2.0 (see `LICENSE.txt`).
> **Changes for this repo:** added the setup note below; the examples write to `outputs/` (git-ignored) instead of claude.ai's `/mnt/user-data/outputs/`; Node Playwright preferred, the Python install pinned and gated on asking; sample-data-only rule. Checked before adding: `scripts/with_server.py` only starts the server command you pass it and polls `localhost`; no outbound network calls, no credential access.

## Setup in this repo (cloud sessions)

**Prefer the Node Playwright this repo already has** (`@playwright/test` in `package.json`, `npm run e2e`): write a Playwright test under `e2e/`, or a short `.mjs` script with `import { chromium } from '@playwright/test'` (in a `.cjs` file, `require('@playwright/test')`), the package `package.json` declares. In a fresh checkout, run `npm ci` first, after asking the user; it installs only the pinned versions in `package-lock.json`. Use the Python route below only when the user wants it.

**Data and output rules:**
- Run these checks only against the demo build with sample data, never against a build connected to live or production Supabase. Start it the way the `tablet` project in `playwright.config.ts` does: `NEXT_PUBLIC_SUPABASE_URL= NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY= npm run dev`, with no `NEXT_PUBLIC_APP_MODE`. Don't rely on `.env.local`, which may point at real data.
- Write screenshots and logs to `outputs/` at the repo root (git-ignored; not `test-results/`, which `npm run e2e` empties) or the session scratchpad, and never commit them.
- Don't paste page content or console logs that contain personal data into chat or external tools.

**Python route (ask the user first).** Python Playwright is not pre-installed. With the user's OK, install the version that matches the repo's Playwright and the container's browser build (`chromium-1243`): `pip install playwright==1.63.0`. **Do not** run `playwright install`. The container's Chromium is at `/opt/pw-browsers/chromium`, so launch with:

```python
browser = p.chromium.launch(headless=True, executable_path='/opt/pw-browsers/chromium')
```

Without `executable_path`, the pip version looks for a browser build that isn't there and fails. In a local clone with its own `playwright install`, leave `executable_path` out.

## Python route (only when the user asked for it)

Everything below is for the Python route. With the user's OK, write native Python Playwright scripts to test local web applications.

**Helper Scripts Available**:
- `scripts/with_server.py` - Manages server lifecycle (supports multiple servers)

**Skim a script before its first use** (this repo's rule: don't run code you haven't looked at), then run it with `--help` to see usage. You don't need to read it line by line each time; the helpers are meant to be called as black-box scripts.

## Decision Tree: Choosing Your Approach

```
User task → Is it static HTML?
    ├─ Yes → Read HTML file directly to identify selectors
    │         ├─ Success → Write Playwright script using selectors
    │         └─ Fails/Incomplete → Treat as dynamic (below)
    │
    └─ No (dynamic webapp) → Is the server already running?
        ├─ No → Run: python scripts/with_server.py --help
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
python scripts/with_server.py --server "npm run dev" --port 5173 -- python your_automation.py
```

**Multiple servers (e.g., backend + frontend):**
```bash
python scripts/with_server.py \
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
    page.goto('http://localhost:5173') # Server already running and ready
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

- **Use bundled scripts as black boxes** - To accomplish a task, consider whether one of the scripts available in `scripts/` can help. These scripts handle common, complex workflows reliably without cluttering the context window. Use `--help` to see usage, then invoke directly. 
- Use `sync_playwright()` for synchronous scripts
- Always close the browser when done
- Use descriptive selectors: `text=`, `role=`, CSS selectors, or IDs
- Add appropriate waits: `page.wait_for_selector()` or `page.wait_for_timeout()`

## Reference Files

- **examples/** - Examples showing common patterns:
  - `element_discovery.py` - Discovering buttons, links, and inputs on a page
  - `static_html_automation.py` - Using file:// URLs for local HTML
  - `console_logging.py` - Capturing console logs during automation