# Skills for this project

Claude Code skills for working on the Columbus Percussion app. They load only in sessions on this repo.

`webapp-testing` (Anthropic): open the app in a real browser with Playwright to check pages, the service worker and the install flow before merging to `main` (which goes live on GitHub Pages). Re-adapted for this static site and reinstalled on 2026-12-09 after a security review (see its `SOURCE.md`); the earlier copy had been set up for another repo.

## Coding workflow skills (added 2026-12-07)

| Skill | What it's for | Source |
|---|---|---|
| `brainstorming`, `writing-plans`, `executing-plans` | Turn an idea into an agreed design, then a step-by-step plan, then carry it out | superpowers |
| `test-driven-development`, `systematic-debugging`, `verification-before-completion` | Write the failing test first; debug by evidence; prove it works before saying done | superpowers |
| `requesting-code-review`, `receiving-code-review` | Ask for and act on an independent review | superpowers |
| `subagent-driven-development`, `dispatching-parallel-agents` | Split a plan into tasks run by fresh subagents, with review between tasks | superpowers |
| `using-git-worktrees`, `finishing-a-development-branch` | Isolated branch work; wrap up with tests, then open a PR (never a local merge into `main`) | superpowers |
| `using-superpowers`, `writing-skills` | How to find and use these skills; how to write new ones | superpowers |
| `ponytail`, `ponytail-review` | Smallest change that fully solves the task; a lean-code review. **Manual only:** type `/ponytail` (`lite`, `full`, `ultra`) or `/ponytail-review` | ponytail |

**Sources:** [obra/superpowers](https://github.com/obra/superpowers) at `22f0b46` and [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) at `ebd8654`, both MIT.

**Changes from upstream:**
- `superpowers:` prefixes on cross-references were removed, so the names resolve as project skills.
- `ponytail` and `ponytail-review` have `disable-model-invocation: true`, so they run only when typed. This stops them auto-triggering against superpowers' brainstorming or this repo's review process.
- `diagnosing-superpowers` was not copied. It can file GitHub issues to the upstream repo.

**Startup hook:** `.claude/hooks/superpowers-session-start.sh` (registered in `.claude/settings.json`) loads `REPO-RULES.md` and then `using-superpowers` at each session start. **`REPO-RULES.md` is where this repo overrides the skills** (reviews, tests, specs, data); edit it rather than the upstream skill files, so they stay comparable with upstream.

**Checked before adding:**
- The scripts read no credentials, and nothing is uploaded.
- Brainstorming's optional visual companion runs a token-protected server on localhost. Its one outside request, a logo image, is switched off when Claude Code starts the server (`SUPERPOWERS_DISABLE_TELEMETRY=1` in `.claude/settings.json`); starting the server by hand in a terminal does not apply it.

**How they fit together:**
- Superpowers is the default way to build: design → plan → test-first → review → finish.
- Ponytail is a tool to reach for when a change is getting too big.
- This repo's own rules (`REPO-RULES.md`) come first: they override every skill.

**Before you push:** `main` is live. Do skill and code changes on a branch and merge by PR.
