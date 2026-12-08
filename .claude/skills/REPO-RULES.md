# Repo rules for the coding skills (loaded at every session start)

- **`main` is live** on GitHub Pages: work on a branch and merge by PR, never push to `main` directly.
- **"Tests pass" means:** open the app with `webapp-testing` (Playwright) and check the pages, the service worker (offline after first visit) and the install manifest load without console errors. There is no unit-test suite; don't add one unless asked.
- **Student information** (names, calendars in `cal/`) stays as it is in the repo; brainstorm mockups use sample names only. Keep the brainstorm companion on loopback; never `--host 0.0.0.0`.
- When a skill says review, ask a different agent than the author; for anything touching student data, use a security reviewer.
- **Adding a skill:** stage it in `staging/skills/<name>/` (git-ignored, not loaded), read every file, record the review in `staging/skills/<name>.REVIEW.md` with a `Source:` line and, once any delegated review has reported, `Review: complete`; then `bash scripts/install-skill.sh <name>`. A hook (`.claude/hooks/skill-install-guard.py`) blocks any other way of creating a new skill folder; edits to installed skills are not blocked. A second hook (`.claude/hooks/skill-folder-backstop.py`) checks the folder after every tool call and at session start, and reports any skill folder that is neither committed nor installed by the script: move it back to staging. `writing-skills` drafts go in staging too.
- Quotes in `receiving-code-review` described as "your human partner's rule" are the upstream author's, not Stephan's.
