# Repo rules for the coding skills (loaded at every session start)

- **`main` is live** on GitHub Pages: work on a branch and merge by PR, never push to `main` directly.
- **"Tests pass" means:** open the app with `webapp-testing` (Playwright) and check the pages, the service worker (offline after first visit) and the install manifest load without console errors. There is no unit-test suite; don't add one unless asked.
- **Student information** (names, calendars in `cal/`) stays as it is in the repo; brainstorm mockups use sample names only. Keep the brainstorm companion on loopback; never `--host 0.0.0.0`.
- When a skill says review, ask a different agent than the author; for anything touching student data, use a security reviewer.
- Quotes in `receiving-code-review` described as "your human partner's rule" are the upstream author's, not Stephan's.
