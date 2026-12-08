#!/usr/bin/env python3
"""Backstop for skill-install-guard.py: after each tool call (PostToolUse) and at
session start, list the folders in .claude/skills/ and report any that nobody
reviewed. It looks at the folder itself, not at the command that ran, so it
catches every route a command-text check can miss.

A folder is accounted for when git tracks something in it (it came in through a
reviewed commit) or when it holds a SOURCE.md with a 'Review: complete' line (it
came in through scripts/install-skill.sh and is not committed yet). Anything else
is reported. It never moves or deletes files: Claude is told, and moves the folder
back to staging/skills/ itself. Fails open: any error means no report.

  python3 skill-folder-backstop.py               # PostToolUse
  python3 skill-folder-backstop.py --session-start
"""
import json, os, re, subprocess, sys


def unreviewed(root):
    skills = os.path.join(root, ".claude", "skills")
    if not os.path.isdir(skills):
        return []
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-z", "--", ".claude/skills"],
                             capture_output=True, timeout=5, check=True).stdout
    except Exception:
        return []                       # not a git repo, or git missing: say nothing
    tracked = {p.split("/")[2] for p in out.decode("utf-8", "replace").split("\0")
               if p.count("/") >= 3}
    found = []
    for name in sorted(os.listdir(skills)):
        path = os.path.join(skills, name)
        if not os.path.isdir(path) or name in tracked:
            continue
        src = os.path.join(path, "SOURCE.md")
        try:
            if os.path.isfile(src) and not os.path.islink(src) and \
                    re.search(r"^Review:[ \t]*complete[ \t]*$", open(src, encoding="utf-8", errors="replace").read(), re.M):
                continue
        except OSError:
            pass
        found.append(name)
    return found


def main():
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
    listed = ", ".join(f".claude/skills/{n}/" for n in names)
    msg = (f"Unreviewed skill folder(s) in .claude/skills/: {listed}. Skills there are live, and "
           "these were neither committed nor installed by scripts/install-skill.sh. Move each one "
           "back with `mv .claude/skills/<name> staging/skills/<name>`, then review it, record "
           "staging/skills/<name>.REVIEW.md (Source: and Review: complete) and install it with "
           "`bash scripts/install-skill.sh <name>`. Tell the user what you found.")
    if session_start:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                 "additionalContext": msg}}))
    else:
        print(json.dumps({"decision": "block", "reason": msg,
                          "hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                 "additionalContext": msg}}))


try:
    main()
except Exception:
    pass                                # a backstop bug must never block work
sys.exit(0)
