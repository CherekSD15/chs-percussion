#!/usr/bin/env python3
"""Backstop for skill-install-guard.py: after each tool call (PostToolUse) and at
session start, list the folders in .claude/skills/ and report any that nobody
reviewed. It looks at the folder itself, not at the command that ran, so it
catches every route a command-text check can miss.

A folder is accounted for when its SOURCE.md says 'Review: complete' and
'Installed-into: <this repo>' (what scripts/install-skill.sh writes, so a skill
copied over from another repo with its record does not pass), or when its name is
on the legacy list, .claude/hooks/legacy-skills.txt, as committed in HEAD and the
folder is still the committed real folder. The name must also be on the
original list, pinned below by blob id, so names can only drop off. The list holds the skills that were
already there when this check started and has no review record; it only ever
shrinks. Being committed is not enough on its own, so a skill that arrives through
git pull, merge or checkout is reported too. Also reported: a legacy entry whose
type changed (now a symlink or submodule, even a committed one), any
symlinked folder that is not on the list, and folders kept out of git on purpose
(personal skills belong in ~/.claude/skills).

Not covered: .claude/skills folders in subdirectories are not scanned, and a
forged SOURCE.md passes. It never moves or deletes files: Claude is told, and
moves the folder back to staging/skills/ itself. Fails open: any error, no report.

  python3 skill-folder-backstop.py               # PostToolUse
  python3 skill-folder-backstop.py --session-start
  python3 skill-folder-backstop.py --repo-name     # used by install-skill.sh
  python3 skill-folder-backstop.py --list          # every folder it would report
"""
import json, os, re, subprocess, sys

MAX_LISTED = 20
MAX_READ = 65536
LEGACY = ".claude/hooks/legacy-skills.txt"
# Git blob ids of each repo's original legacy list (Gilson-Marketing, golf-coaching-app,
# chs-percussion). A name counts only if it is on the committed list AND on the
# original one, so the list can shrink but a name added later counts for nothing.
# Adding a name takes a change here. Blob ids depend only on content, so they
# survive squash and rebase. If none is found (e.g. a shallow clone), the committed
# list is used as it is.
PINNED = ("73c332439e5a11a0af0567de6dd2c01cb0a7f669",
          "d7db9cd575c77fd4ca41f058b7da3f8aa86e6ab5",
          "7dd47b71c2374aa06b776a45d068ba728948e834")


def list_names(data):
    names = set()
    for line in os.fsdecode(data).splitlines():
        line = line.strip().lstrip("\ufeff").strip().rstrip("/")
        if line and not line.startswith("#"):
            names.add(line)
    return names
# an inherited GIT_DIR or GIT_WORK_TREE would point git at another repo
GIT_ENV = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}


def git(root, *args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, timeout=5, env=GIT_ENV)


def repo_name(root):
    """The repo's name, the same in a worktree: origin's last path part, else the top folder."""
    r = git(root, "config", "--get", "remote.origin.url")
    url = r.stdout.decode("utf-8", "replace").strip() if r.returncode == 0 else ""
    name = re.sub(r"\.git$", "", url.rstrip("/")).rstrip("/")
    name = re.split(r"[/:]", name)[-1] if name else ""
    if not name:
        top = git(root, "rev-parse", "--show-toplevel").stdout.decode("utf-8", "replace").strip()
        name = os.path.basename((top or os.path.abspath(root)).rstrip("/"))
    return name


def unreviewed(root):
    skills = os.path.join(root, ".claude", "skills")
    if not os.path.isdir(skills):
        return []
    if git(root, "rev-parse", "--git-dir").returncode != 0:
        return []                       # not a git repo (or git refuses): say nothing
    # entries directly under .claude/skills in HEAD: name -> (mode, object id)
    head = git(root, "ls-tree", "-z", "HEAD", "--", ".claude/skills/")
    committed = {}
    for entry in (head.stdout.split(b"\0") if head.returncode == 0 else []):
        meta, _, path = entry.partition(b"\t")
        if meta.count(b" ") == 2 and path:
            mode, _, oid = meta.split(b" ")
            committed[os.fsdecode(path).rsplit("/", 1)[-1]] = (mode, oid)
    # the legacy list as committed: an uncommitted edit to it counts for nothing
    lst = git(root, "cat-file", "blob", "HEAD:" + LEGACY)
    legacy = list_names(lst.stdout) if lst.returncode == 0 else set()
    original, pinned_found = set(), False
    for oid in PINNED:
        b = git(root, "cat-file", "blob", oid)
        if b.returncode == 0:
            pinned_found = True
            original |= list_names(b.stdout)
    if pinned_found:
        legacy &= original
    name_ = repo_name(root)
    marker = re.compile(r"^Installed-into:[ \t]*" + re.escape(name_) + r"([ \t]+\([^)\n]*\))?[ \t]*$", re.M) if name_ else None
    found = []
    for name in sorted(os.listdir(skills)):
        path = os.path.join(skills, name)
        if not os.path.isdir(path):
            continue                    # files, and links to files or to nothing
        link = os.path.islink(path)
        if name in legacy:
            mode, _ = committed.get(name, (b"", b""))
            if mode == b"040000" and not link:
                continue                # still a committed, real folder
            found.append(name)          # not in HEAD, or now a symlink or submodule
            continue
        if link or marker is None:
            found.append(name)          # a link's target can change after any review
            continue
        src = os.path.join(path, "SOURCE.md")
        try:
            if os.path.isfile(src) and not os.path.islink(src):
                with open(src, encoding="utf-8", errors="replace") as f:
                    text = f.read(MAX_READ)
                if re.search(r"^Review:[ \t]*complete[ \t]*$", text, re.M) and marker.search(text):
                    continue
        except OSError:
            pass
        found.append(name)
    return found


def safe(name):
    """Folder names go into Claude's context: keep only the characters a skill name may use."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)[:80]


def main():
    if "--repo-name" in sys.argv[1:]:
        print(repo_name(os.getcwd()))
        return
    if "--list" in sys.argv[1:]:
        for n in unreviewed(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()):
            print(n if safe(n) == n else "# unsafe name: " + safe(n))
        return
    session_start = "--session-start" in sys.argv[1:]
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    if not isinstance(data, dict):
        data = {}
    root = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    names = unreviewed(root)
    if not names:
        return
    listed = ", ".join(f".claude/skills/{safe(n)}/" for n in names[:MAX_LISTED])
    if len(names) > MAX_LISTED:
        listed += f" and {len(names) - MAX_LISTED} more"
    msg = (f"Unreviewed skill folder(s) in .claude/skills/: {listed}. Skills there are live, and "
           "these are neither installed into this repo by scripts/install-skill.sh (SOURCE.md "
           "with Review: complete and Installed-into: this repo) nor on the committed legacy list. "
           "Being committed, or arriving through a pull or merge, is not enough. Never add a "
           "name to .claude/hooks/legacy-skills.txt. Move each one back with "
           "`mv .claude/skills/<name> staging/skills/<name>`, then review it, record "
           "staging/skills/<name>.REVIEW.md (Source: and Review: complete) and install it with "
           "`bash scripts/install-skill.sh <name>`. Tell the user what you found.")
    if any(safe(n) != n for n in names):
        msg += (" Some names were shortened or had characters replaced with '_': check the real "
                "names with `ls -b .claude/skills` before moving anything.")
    if session_start:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                 "additionalContext": msg}}))
    else:
        print(json.dumps({"decision": "block", "reason": msg}))


try:
    main()
except Exception:
    pass                                # a backstop bug must never block work
sys.exit(0)
