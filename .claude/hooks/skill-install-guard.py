#!/usr/bin/env python3
"""PreToolUse guard: a NEW entry under .claude/skills/ may only be created by
scripts/install-skill.sh, which requires a completed review in staging.

Why: Claude Code loads skills from .claude/skills/ live, so a skill copied there
before its review has finished is usable before anyone has read it
(this happened on 2026-12-07, when coding skills were copied in before
their security review had reported). Edits to anything that already exists
under .claude/skills/ are allowed, and so are reads. It is a guardrail against
skipping the review by accident, not a sandbox: it reads the command text, so
it cannot see every route (see the tests beside it). Fails open on bad input.
"""
import json, os, re, shlex, sys

MSG = ("New skills must be staged in staging/skills/<name>/ (not scanned by Claude Code), "
       "reviewed, recorded in staging/skills/<name>.REVIEW.md with a line 'Review: complete' "
       "(written only after every file was read and any delegated review has REPORTED), "
       "then installed with: bash scripts/install-skill.sh <name>. See .claude/skills/REPO-RULES.md.")

# Judged by the command word only, so `grep -rn curl .claude/skills` (a review)
# is not taken for a download.
WRITE_CMDS = {"cp", "mv", "rsync", "ln", "mkdir", "install", "unzip", "curl", "wget",
              "tee", "npx", "unpack", "touch", "dd"}
SCRIPT_CMDS = {"python", "python3", "node", "perl", "ruby"}   # writes only if the code looks like one
SCRIPT_WRITES = re.compile(r"copy|write|mkdir|makedirs|rename|move|symlink|open\s*\(")
GIT_WRITES = {"clone", "checkout", "restore", "mv", "stash", "worktree", "switch", "pull", "merge"}
COPY_TARGET_LAST = {"cp", "mv", "rsync", "ln", "install"}
PREFIXES = {"sudo", "env", "command", "exec", "time", "nice", "nohup", "export", "local", "declare", "readonly"}
SKILLS_RE = re.compile(r"\.claude/+skills(?:/+([^\s/'\"]+))?")
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}))
    sys.exit(0)


def strip_heredocs(cmd):
    """Drop heredoc bodies: they are data (a commit message, a doc), not commands."""
    lines, out, end = cmd.split("\n"), [], None
    for line in lines:
        if end is not None:
            if line.strip() == end:
                end = None
            continue
        out.append(line)
        m = re.search(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1", line)
        if m:
            end = m.group(2)
    return "\n".join(out)


def segments(cmd):
    """Split a shell command on && || ; | & newlines and ( ), outside quotes."""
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
        elif c in ";|\n&()":
            if c == "&" and cmd[i + 1:i + 2] == ">":
                cur.append(c)     # &> redirect
            else:
                out.append("".join(cur)); cur = []
                if cmd[i + 1:i + 2] in ("&", "|") and c in "&|":
                    i += 1
        else:
            cur.append(c)
        i += 1
    out.append("".join(cur))
    return [s for s in out if s.strip()]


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
        if not isinstance(path, str) or not path:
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
    if not isinstance(cmd, str) or not re.search(r"\.claude/+skills|\bskills\b", cmd):
        return
    # The sanctioned installer, on its own, is the one way in.
    if re.fullmatch(r"\s*(bash\s+)?(\./)?scripts/install-skill\.sh\s+[A-Za-z0-9._-]+\s*", cmd):
        return
    check(strip_heredocs(cmd), {"in_skills": False, "vars": set()}, is_new, 0)


def check(cmd, st, is_new, depth):
    if depth > 3:
        return
    clean = re.sub(r"\d*>&\d|&>\s*/dev/null|\d*>\s*/dev/null", " ", cmd)
    for seg in segments(clean):
        try:
            words = shlex.split(seg, comments=False)
        except ValueError:
            words = seg.split()
        while words and (words[0] in PREFIXES or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0])
                         or (words[0].startswith("-") and words[0] != "-")):
            a = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)", words[0])
            if a and SKILLS_RE.search(a.group(2)):
                st["vars"].add(a.group(1))
            words = words[1:]
        if not words:
            continue
        cmdword = os.path.basename(words[0])
        args = words[1:]

        # Commands that run another command: check the inner one.
        if cmdword in ("sh", "bash", "zsh") and "-c" in args:
            i = args.index("-c")
            if i + 1 < len(args):
                check(args[i + 1], dict(st, vars=set(st["vars"])), is_new, depth + 1)
            continue
        if cmdword == "find":
            for flag in ("-exec", "-execdir", "-ok", "-okdir"):
                if flag in args:
                    inner = args[args.index(flag) + 1:]
                    inner = inner[:next((k for k, w in enumerate(inner) if w in (";", "\\;", "+")), len(inner))]
                    check(shlex.join(inner), dict(st, vars=set(st["vars"])), is_new, depth + 1)
            continue
        if cmdword == "xargs":
            k = 0
            while k < len(args) and args[k].startswith("-"):
                k += 2 if args[k] in ("-I", "-n", "-P", "-L", "-d", "-s", "-E") else 1
            if k < len(args):
                check(shlex.join(args[k:]), dict(st, vars=set(st["vars"])), is_new, depth + 1)
            continue

        if cmdword in ("cd", "pushd"):
            tgt = args[0] if args else ""
            m = SKILLS_RE.search(tgt)
            if m and not m.group(1):
                st["in_skills"] = True
            elif re.fullmatch(r"(\./)?\.claude/?", tgt):
                st["in_skills"] = "parent"
            elif not (st["in_skills"] and tgt in (".", "./")):
                st["in_skills"] = False
            continue

        if cmdword in WRITE_CMDS:
            writes = True
        elif cmdword in SCRIPT_CMDS:
            writes = bool(SCRIPT_WRITES.search(seg))
        elif cmdword == "tar":
            first = args[0] if args else ""
            writes = "--extract" in args or "--get" in args or \
                (not first.startswith("--") and "x" in first.lstrip("-"))
        elif cmdword == "git":
            writes = bool(args) and args[0] in GIT_WRITES and \
                not (args[0] == "restore" and "--staged" in args and "--worktree" not in args)
        else:
            writes = False
        redirect_targets = re.findall(r">>?\s*(\S+)", QUOTED.sub(" ", seg))
        if not writes and not redirect_targets:
            continue

        if writes:
            operands = [w for w in args if not w.startswith("-")]
            last = operands[-1] if operands else ""
            for v in st["vars"]:
                ref = re.compile(r"\$\{?" + v + r"\b")
                if ref.search(last) or (cmdword in ("mkdir", "touch", "tee") and any(ref.search(w) for w in args)):
                    deny("Blocked: writing to a .claude/skills path held in a variable. " + MSG)
            if st["in_skills"] is True:
                if cmdword in COPY_TARGET_LAST and last.rstrip("/") in (".", ""):
                    # copying into the skills folder itself makes an entry named after each source
                    for w in operands[:-1]:
                        base = os.path.basename(w.rstrip("/"))
                        if is_new(base):
                            deny(f"Blocked: copying '{base}' into .claude/skills/ after cd. " + MSG)
                rel = operands if cmdword not in COPY_TARGET_LAST else operands[-1:]
                for w in rel:
                    first = w.split("/", 1)[0]
                    if w.startswith("/") or first in ("", ".", "..", "~") or "$" in w:
                        continue
                    if is_new(first):
                        deny(f"Blocked: creating '{first}' inside .claude/skills/ after cd. " + MSG)
            if st["in_skills"] == "parent" and any(re.match(r"(\./)?skills(/|$)", w) for w in args):
                deny("Blocked: writing into .claude/skills/ after cd .claude. " + MSG)
            # cp -t DIR names the target up front
            tdir = next((args[k + 1] for k, w in enumerate(args[:-1]) if w in ("-t", "--target-directory")), None)
            targets = " ".join(operands + ([tdir] if tdir else []))
        else:
            targets = " ".join(redirect_targets)

        for m in SKILLS_RE.finditer(targets):
            name = m.group(1)
            if name is None:
                # A bare .claude/skills/ as a copy target could create any skill;
                # as a source (cp -r .claude/skills /tmp/x) it is a read.
                if writes and cmdword in COPY_TARGET_LAST | {"unzip", "tar"}:
                    tgt = tdir or (operands[-1] if operands else "")
                    if cmdword in ("unzip", "tar"):
                        tgt = targets
                    mt = SKILLS_RE.search(tgt)
                    if mt and not mt.group(1):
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
