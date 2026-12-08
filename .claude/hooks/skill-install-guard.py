#!/usr/bin/env python3
"""PreToolUse guard: a NEW entry under .claude/skills/ may only be created by
scripts/install-skill.sh, which requires a completed review in staging.

Why: Claude Code loads skills from .claude/skills/ live, so a skill copied there
before its review has finished is usable before anyone has read it
(this happened on 2026-12-07, when coding skills were copied in before
their security review had reported). Edits to anything that already exists
under .claude/skills/ are allowed, and so are reads. It is a guardrail against
skipping the review by accident, not a sandbox. Fails open on bad input.
"""
import json, os, re, shlex, sys

MSG = ("New skills must be staged in staging/skills/<name>/ (not scanned by Claude Code), "
       "reviewed, recorded in staging/skills/<name>.REVIEW.md with a line 'Review: complete' "
       "(written only after every file was read and any delegated review has REPORTED), "
       "then installed with: bash scripts/install-skill.sh <name>. See .claude/skills/REPO-RULES.md.")

# Commands that copy, move, create or fetch files, judged by the command word only,
# so `grep -rn curl .claude/skills` (a review) is not taken for a download.
WRITE_CMDS = {"cp", "mv", "rsync", "ln", "mkdir", "install", "tar", "unzip", "curl", "wget",
              "tee", "npx", "unpack", "touch", "dd", "python", "python3", "node", "perl", "ruby"}
GIT_WRITES = {"clone", "checkout", "restore", "mv", "stash", "worktree", "switch", "pull", "merge"}
SKILLS_RE = re.compile(r"\.claude/+skills(?:/+([^\s/'\"]+))?")


def segments(cmd):
    """Split a shell command on && || ; | and newlines, outside quotes."""
    out, cur, q, i = [], [], None, 0
    while i < len(cmd):
        c = cmd[i]
        if q:
            if c == q:
                q = None
            elif c == "\\" and q == '"' and i + 1 < len(cmd):
                cur.append(c); i += 1; c = cmd[i]
            cur.append(c)
        elif c in "'\"":
            q = c; cur.append(c)
        elif c == "\\" and i + 1 < len(cmd):
            cur.append(c + cmd[i + 1]); i += 1
        elif c in ";|\n&":
            if c == "&" and cmd[i + 1:i + 2] != "&":
                cur.append(c)     # a lone & (background) keeps the segment
            else:
                out.append("".join(cur)); cur = []
                if cmd[i + 1:i + 2] in ("&", "|") and c in "&|":
                    i += 1
        else:
            cur.append(c)
        i += 1
    out.append("".join(cur))
    return out


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)


def main():
    try:
        data = json.load(sys.stdin)
        tool = data.get("tool_name", "")
        ti = data.get("tool_input") or {}
        cwd = data.get("cwd") or os.getcwd()
    except Exception:
        return
    root = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
    skills = os.path.realpath(os.path.join(root, ".claude", "skills"))

    def is_new(name):
        """A top-level entry under .claude/skills that does not exist yet (or can't be named)."""
        if not name or any(c in name for c in "{}*?$`[]"):
            return True          # globs, braces, variables: can't prove it already exists
        return not os.path.exists(os.path.join(skills, name))

    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        path = ti.get("file_path") or ti.get("notebook_path")
        if not path:
            return
        p = os.path.realpath(path if os.path.isabs(path) else os.path.join(cwd, path))
        if p.startswith(skills + os.sep):
            name = p[len(skills) + 1:].split(os.sep, 1)[0]
            if is_new(name):
                deny(f"Blocked: creating new skill '{name}' directly in .claude/skills/. " + MSG)
        return

    if tool != "Bash":
        return
    cmd = ti.get("command") or ""
    if not re.search(r"\.claude/+skills|\bskills\b", cmd):
        return
    # The sanctioned installer, on its own, is the one way in.
    if re.fullmatch(r"\s*(bash\s+)?(\./)?scripts/install-skill\.sh\s+[A-Za-z0-9._-]+\s*", cmd):
        return

    clean = re.sub(r"\d*>&\d|&>\s*/dev/null|\d*>\s*/dev/null", " ", cmd)
    in_skills = False            # a `cd` into .claude/skills (bare) earlier in the command
    skills_vars = set()          # shell variables assigned a .claude/skills path
    for seg in segments(clean):
        try:
            words = shlex.split(seg, comments=False)
        except ValueError:
            words = seg.split()
        while words and (words[0] in ("sudo", "env", "command", "exec", "time")
                         or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0])):
            a = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)", words[0])
            if a and SKILLS_RE.search(a.group(2)):
                skills_vars.add(a.group(1))
            words = words[1:]
        if not words:
            continue
        cmdword = os.path.basename(words[0])
        if cmdword == "cd":
            tgt = words[1] if len(words) > 1 else ""
            m = SKILLS_RE.search(tgt)
            in_skills = bool(m) and not m.group(1) or (in_skills and tgt in (".", "./"))
            if re.fullmatch(r"(\./)?\.claude/?", tgt):
                in_skills = "parent"
            continue
        writes = cmdword in WRITE_CMDS or (cmdword == "git" and len(words) > 1 and words[1] in GIT_WRITES)
        redirect_targets = re.findall(r">>?\s*(\S+)", seg)
        if not writes and not redirect_targets:
            continue
        if writes:
            if any(re.search(r"\$\{?" + v + r"\b", seg) for v in skills_vars):
                deny("Blocked: writing to a .claude/skills path held in a variable. " + MSG)
            if in_skills is True:
                deny("Blocked: writing inside .claude/skills/ after cd. " + MSG)
            if in_skills == "parent" and re.search(r"(^|\s|/)skills(/|\s|$)", seg):
                deny("Blocked: writing into .claude/skills/ after cd .claude. " + MSG)
            targets = seg
        else:
            targets = " ".join(redirect_targets)
        for m in SKILLS_RE.finditer(targets):
            name = m.group(1)
            if name is None:
                # A bare .claude/skills/ as a copy target could create any skill;
                # as a source (cp -r .claude/skills /tmp/x) it is a read.
                if writes and cmdword in ("cp", "mv", "rsync", "ln", "install", "tar", "unzip") \
                        and SKILLS_RE.search(words[-1] if words else "") \
                        and not SKILLS_RE.search(words[-1]).group(1):
                    deny("Blocked: copying into .claude/skills/ directly. " + MSG)
                if writes and cmdword == "git":
                    deny("Blocked: git writing into .claude/skills/. " + MSG)
                continue
            if is_new(name):
                deny(f"Blocked: writing new skill '{name}' into .claude/skills/. " + MSG)


try:
    main()
except SystemExit:
    raise
except Exception:
    pass                         # a guard bug must never block work
sys.exit(0)
