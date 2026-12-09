# 2026-12-09: Security review of the 17 coding skills

**Why:** the skills in `.claude/skills/` were copied in on 2026-12-07 (commit 9c583d7) before their security review had reported. When the skill-folder backstop's legacy list was added on 2026-12-08, it exempted all 17 permanently, and nothing in this repo showed that they had been reviewed. Stephan asked for a review.

**Reviewer:** `security-auditor` (independent; not the author). It was read-only and read all 70 files, including all 17 scripts (six of them are bash scripts with no file extension).

**Scope note:** the 17 folders are byte-identical to golf-coaching-app's copies. Golf's 2026-12-07 review covered superpowers and ponytail but not `webapp-testing`, and it was written for golf's setup. This review was done for this repo: a public static site on GitHub Pages, used by students who are mostly minors, where every push to `main` goes live.

**Verdict:** 0 Critical, 0 High. No script makes outbound network calls, reads credentials, secrets or cookies, sends telemetry, downloads and runs code, or writes outside the repo (only `/tmp` and the ignored `.superpowers/`). No skill tells Claude to push to `main` or deploy. The risks were in how the skills interact with this repo's rules.

## Per-skill verdicts

| Skill | Verdict | Reason |
|---|---|---|
| brainstorming | Fix (rules) | Design docs default to committed files under `docs/`, which are public on Pages. Scripts are clean: token-gated server, loopback by default. |
| dispatching-parallel-agents | Clear | Prompt guidance only. |
| executing-plans | Fix (rules) | "Rulings, not stalls" let Claude settle student-data and publishing questions itself. The self-review fallback was weaker than the repo rule. Scripts clean. |
| finishing-a-development-branch | Fix (rules) | Offered a local merge into `main`. Its test step was `npm test`, but there is no `package.json`. |
| ponytail | Clear | Manual-only. |
| ponytail-review | Clear | Manual-only, read-only. |
| receiving-code-review | Clear | Upstream quotes already marked as not Stephan's. |
| requesting-code-review | Clear | Reviewer is read-only. |
| subagent-driven-development | Fix (rules) | Same "rulings" issue as executing-plans. Scripts only call git and write to the ignored `.superpowers/sdd/`. |
| systematic-debugging | Clear | `find-polluter.sh` only runs `npm test` (a no-op here). |
| test-driven-development | Clear | Its test-first rule conflicts with "no unit-test suite"; REPO-RULES now takes precedence over the skill. |
| using-git-worktrees | Clear | `.worktrees/` is ignored; it only installs when there is a manifest, and there is none. |
| using-superpowers | Clear | Content is benign. The precedence problem was in the hook's framing (M1). |
| verification-before-completion | Clear | No side effects. |
| webapp-testing | Remove, re-adapt | Its setup section was golf's (npm, Supabase, `outputs/`), and none of that exists here. |
| writing-plans | Fix (rules) | Plans default to committed files under `docs/`, which are public. |
| writing-skills | Fix (rules) | It said to push to a fork, open PRs to upstream, use `~/.claude/skills` and make raw API calls. |

## Findings and outcomes

| Finding | Outcome |
|---|---|
| M1: REPO-RULES never said it overrides the skills, and the session-start hook presented it as part of using-superpowers | **Fixed (PR #5).** REPO-RULES opens with an override line, and the hook loads it first under an "override every skill" heading. |
| M2: webapp-testing was adapted for the golf repo; `outputs/`, `node_modules/` and `test-results/` weren't ignored, so screenshots showing student data could be committed | **Fixed (PR #5).** It was moved to staging, re-adapted for the static site, reviewed again ("install after named changes", all applied), and reinstalled with `scripts/install-skill.sh`. The record is in its `SOURCE.md`. The three folders are now in `.gitignore`. |
| M3: finishing-a-development-branch offered a local merge into `main` | **Fixed (PR #5).** REPO-RULES allows only "push the branch and open a PR" or "keep the branch". |
| M4: "Rulings, not stalls" let Claude decide student-data and publishing questions alone | **Fixed (PR #5).** REPO-RULES makes these stops for Stephan, and author self-review doesn't count as review. |
| M5: design docs and plans went into the public repo; lesson notes and the workbook weren't listed as student data | **Fixed (PR #5).** Specs and plans go to the ignored `.superpowers/`. Student data is listed as names, `cal/`, the lesson notes in `index.html` and the workbook in `tools/`. |
| L1: the visual companion suggested `--host 0.0.0.0` and remote images | **Fixed (PR #5).** REPO-RULES forbids `0.0.0.0` and remote images in mockups. |
| L2: no recipe for serving the site locally, so the default would bind all interfaces | **Fixed (PR #5).** "Tests pass" uses `python3 -m http.server 8000 --bind 127.0.0.1`. |
| L3: writing-skills pointed outside the repo and toward upstream | **Fixed (PR #5).** Drafts go to staging only: no pushes, no upstream PRs, no raw API calls. |
| L4: using-git-worktrees could auto-install | **Fixed (PR #5).** Ask before any install, in worktrees too. |
| L5: the session-start hook didn't run on resume | **Fixed (PR #5).** The matcher now includes `resume`. |
| I: `with_server.py` and `task-done` run the command they are given | **Accepted.** Don't run plans pasted from untrusted sources. |
| I: guard and backstop hooks switch off silently if their file is deleted | **Accepted.** This is a deliberate fail-open to avoid locking every tool call. |
| I: README errors (webapp-testing "unchanged"; a CLAUDE.md and spec that don't exist) | **Fixed (PR #5).** |
| Recommendation: GitHub branch protection on `main` (require a PR, block force-pushes) | **Open.** Stephan turns it on in GitHub settings. |

## Separate finding: lesson notes are public

The app's `index.html` contains teacher lesson notes about named students, and the workbook in `tools/` has a Lesson Notes sheet. A PR to remove the notes from the app (#6) was closed unmerged: Stephan wants students to keep seeing their notes in the app. Anyone with the link can read every student's notes. Showing each student only their own notes would need a login, which GitHub Pages can't provide on its own.

**Changed in this repo:** `.claude/` (rules, hook, settings, webapp-testing), `.gitignore` and this log. No app files changed.
