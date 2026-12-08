#!/usr/bin/env python3
"""Backstop for skill-install-guard.py: after each tool call (PostToolUse) and at
session start, list the folders in .claude/skills/ and report any that nobody
reviewed. It looks at the folder itself, not at the command that ran, so it
catches every route a command-text check can miss.

A folder is accounted for when it is in the last commit (HEAD; staging it with
`git add` is not enough), or when its SOURCE.md says 'Review: complete' and
'Installed-into: <this repo>' - what scripts/install-skill.sh writes, so a skill
copied over from another repo with its record does not pass. Anything else is
reported, and so is a committed entry whose type changed (a committed file now a
folder, a committed folder now a symlink, a committed symlink now pointing
elsewhere) or an uncommitted symlinked folder. Folders kept out of git on purpose
are reported too: personal skills belong in ~/.claude/skills.

Not covered: a skill that arrives already committed (git pull/merge/checkout of a
branch that adds one) counts as accounted for, and so do .claude/skills folders
in subdirectories, which are not scanned. It never moves or deletes files: Claude is told, and
moves the folder back to staging/skills/ itself. Fails open: any error, no report.

  python3 skill-folder-backstop.py               # PostToolUse
  python3 skill-folder-backstop.py --session-start
  python3 skill-folder-backstop.py --repo-name     # used by install-skill.sh
"""
import json, os, re, subprocess, sys

MAX_LISTED = 20
MAX_READ = 65536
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
    name_ = repo_name(root)
    marker = re.compile(r"^Installed-into:[ \t]*" + re.escape(name_) + r"([ \t]+\([^)\n]*\))?[ \t]*$", re.M) if name_ else None
    found = []
    for name in sorted(os.listdir(skills)):
        path = os.path.join(skills, name)
        if not os.path.isdir(path):
            continue                    # files, and links to files or to nothing
        link = os.path.islink(path)
        if name in committed:
            mode, oid = committed[name]
            if mode in (b"040000", b"160000") and not link:
                continue                # still the committed folder or submodule
            if mode == b"120000" and link:
                blob = git(root, "cat-file", "blob", oid.decode())
                if blob.returncode == 0 and os.fsencode(os.readlink(path)) == blob.stdout:
                    continue            # still the committed link, same target
            found.append(name)          # type or link target changed since the commit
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
           "these are neither in the last commit nor installed into this repo by "
           "scripts/install-skill.sh. Move each one back with "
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
