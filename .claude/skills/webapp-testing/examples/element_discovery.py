from playwright.sync_api import sync_playwright
import os, tempfile

# Example: counting buttons, links and inputs on a page.
# Prints counts only: the page's text includes student names.
out = tempfile.mkdtemp(prefix='webapp-testing-')  # private, outside the repo

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    # Navigate to page and wait for it to fully load
    page.goto('http://127.0.0.1:8000')  # python3 -m http.server 8000 --bind 127.0.0.1
    page.wait_for_load_state('networkidle')

    print(f"Buttons: {page.locator('button').count()}")
    print(f"Links: {page.locator('a[href]').count()}")
    print(f"Input fields: {page.locator('input, textarea, select').count()}")

    # Take screenshot for visual reference (look at it yourself; don't share it)
    shot = os.path.join(out, 'page_discovery.png')
    page.screenshot(path=shot, full_page=True)
    print(f"Screenshot saved to {shot}")

    browser.close()
