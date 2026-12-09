# Review: webapp-testing (chs-percussion)

Source: anthropics/skills, skills/webapp-testing, commit e4bb5d9 (2026-11-16), Apache 2.0. Re-adapted for this static site on 2026-12-09.

Why: the copy installed on 2026-12-07 had a setup section written for another repo (npm, Supabase, an `outputs/` folder that isn't ignored here). The 2026-12-09 security review of all 17 skills marked it REMOVE.

Reviewer: `security-auditor` (independent; not the author). Every file was read and diffed against the earlier copy. Verdict: install after named changes; 0 Critical, 0 High.

| Finding | Outcome |
|---|---|
| M: the Google Fonts note wrote off a real offline gap (`sw.js` caches fonts only after it controls the page) | Fixed. The online failure counts as a sandbox limit only for those two hosts when the proxy refuses them. The offline failure is reported to Stephan as a known app gap. |
| M: the check script couldn't say which resource failed | Fixed. Each error and failed request is recorded with its phase and URL, the offline title is compared with the online one, and the browser always closes. |
| L: `__pycache__` binaries would have been installed | Fixed. Deleted. |
| L: the helper path was wrong once installed; a stale server on port 8000 could be tested by mistake | Fixed. The repo-relative path is used, and there is a port-free check. |
| L: `element_discovery.py` wrote to a fixed `/tmp` file and printed page text | Fixed. It uses a private temp folder, prints counts only, and targets the loopback server. |
| L: leftover examples (a Dashboard click, a file:// form demo) | Fixed. The click is removed and the file:// example is deleted. |
| L: the loopback server exposes the whole repo while it runs | Fixed. Start it only for the check, then stop it. |
| I: a rule was credited to REPO-RULES that isn't there; "black box" wording | Fixed. It now says to read a script before first use. |
| I: the pip pin has no hash | Accepted. It is pinned to 1.63.0 and installed only with the user's OK. |

Check run (2026-12-09, cloud session): the site was served on 127.0.0.1:8000 and the skill's Node check script ran from the scratchpad. The manifest loaded and the offline reload matched the online title. The only failure was the font stylesheet in the offline phase, which is the known app gap.

The fixes above were made after the auditor's report and were not re-reviewed. Each one is the change the auditor named.

Review: complete

Installed-into: chs-percussion (2026-12-09)
