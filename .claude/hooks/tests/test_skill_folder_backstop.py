"""Test the skill-folder backstop in a throwaway git repo:
python3 test_backstop.py <skill-folder-backstop.py>"""
import json, os, subprocess, sys, tempfile
hook = os.path.abspath(sys.argv[1])
d = tempfile.mkdtemp()
sk = os.path.join(d, ".claude", "skills")
def run(*a, **k):
    return subprocess.run(list(a), cwd=d, capture_output=True, text=True, **k)
def hook_out(*args):
    r = subprocess.run([sys.executable, hook, *args], input=json.dumps({"cwd": d}), capture_output=True,
                       text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": d})
    return r.returncode, r.stdout
def mk(name, files):
    os.makedirs(os.path.join(sk, name), exist_ok=True)
    for f, t in files.items():
        open(os.path.join(sk, name, f), "w").write(t)
run("git", "init", "-q")
mk("committed", {"SKILL.md": "x"})
open(os.path.join(sk, "README.md"), "w").write("r")
run("git", "add", "-A"); run("git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "i")
cases = []
rc, out = hook_out(); cases.append(("clean repo: no report", rc == 0 and out == ""))
mk("installed", {"SKILL.md": "x", "SOURCE.md": "Source: t\nReview: complete\n"})
rc, out = hook_out(); cases.append(("installed via script, uncommitted: no report", out == ""))
mk("sneaky", {"SKILL.md": "x"})
rc, out = hook_out(); j = json.loads(out or "{}")
cases.append(("unreviewed folder: block with its name", j.get("decision") == "block" and "skills/sneaky/" in j.get("reason", "") and "skills/installed/" not in j.get("reason", "") and "skills/committed/" not in j.get("reason", "")))
mk("half", {"SKILL.md": "x", "SOURCE.md": "Source: t\nReview: pending\n"})
rc, out = hook_out(); cases.append(("SOURCE.md without Review: complete is reported", "skills/half/" in out))
rc, out = hook_out("--session-start"); j = json.loads(out or "{}")
cases.append(("session start: additionalContext, no block", j.get("hookSpecificOutput", {}).get("hookEventName") == "SessionStart" and "decision" not in j))
os.symlink("/etc", os.path.join(sk, "linked"))
rc, out = hook_out(); cases.append(("symlinked folder is reported", "skills/linked/" in out))
r = subprocess.run([sys.executable, hook], input="not json", capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": "/nonexistent"})
cases.append(("bad input and missing repo: silent exit 0", r.returncode == 0 and r.stdout == ""))
nd = tempfile.mkdtemp(); os.makedirs(os.path.join(nd, ".claude/skills/x"))
r = subprocess.run([sys.executable, hook], input="{}", capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": nd})
cases.append(("not a git repo: silent", r.returncode == 0 and r.stdout == ""))
bad = 0
for name, ok in cases:
    bad += not ok
    print("ok  " if ok else "FAIL", name)
print(f"{len(cases)-bad}/{len(cases)} passed")
sys.exit(1 if bad else 0)
