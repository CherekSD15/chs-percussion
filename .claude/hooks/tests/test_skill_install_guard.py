"""Test a skill-install guard: python3 test_guard.py <guard.py> <project-root-with-.claude/skills>"""
import json, subprocess, sys, os
guard, root = sys.argv[1], sys.argv[2]
existing = sorted(d for d in os.listdir(os.path.join(root, ".claude/skills"))
                  if os.path.isdir(os.path.join(root, ".claude/skills", d)))[0]
S = ".claude/skills"
RR = os.path.exists(os.path.join(root, S, "REPO-RULES.md"))   # absent: creating it is a new entry
cases = [
    # (expect_deny, tool, input)
    (True,  "Write", {"file_path": f"{root}/{S}/brand-new/SKILL.md"}),
    (False, "Write", {"file_path": f"{root}/{S}/{existing}/SKILL.md"}),
    (False, "Edit",  {"file_path": f"{root}/CLAUDE.md"}),
    (True,  "Bash",  {"command": f"cp -r staging/skills/foo {S}/"}),
    (True,  "Bash",  {"command": f"cp -r /tmp/x {S}/newskill"}),
    (True,  "Bash",  {"command": f"mkdir -p {S}/newskill"}),
    (True,  "Bash",  {"command": f"echo hi > {S}/newskill/SKILL.md"}),
    (True,  "Bash",  {"command": f"cd /tmp && git clone https://x/y {root}/{S}/newskill"}),
    (False, "Bash",  {"command": f"cp a.md {S}/{existing}/notes.md"}),
    (False, "Bash",  {"command": "bash scripts/install-skill.sh foo"}),
    (False, "Bash",  {"command": f"ls {S}"}),
    (False, "Bash",  {"command": f"cat {S}/{existing}/SKILL.md"}),
    # false positives the first version had:
    (False, "Bash",  {"command": f"ls {S} 2>/dev/null"}),
    (False, "Bash",  {"command": f"ls {S} .claude/hooks; cat .gitignore | tail -5 2>&1"}),
    (False, "Bash",  {"command": f"ls {S} && echo done > /tmp/x.log"}),
    (False, "Bash",  {"command": f"grep -rn foo {S} > /tmp/hits.txt"}),
    # from the 2026-12-08 security review
    (not RR, "Edit", {"file_path": f"{root}/{S}/REPO-RULES.md"}),
    (not RR, "Bash", {"command": f"echo '- rule' >> {S}/REPO-RULES.md"}),
    (False, "Bash",  {"command": f"grep -rn curl {S}/"}),
    (False, "Bash",  {"command": f"grep -rln 'curl\\|wget' {S}"}),
    (False, "Bash",  {"command": f"find {S} -name '*.sh' -exec grep -l curl {{}} +"}),
    (False, "Bash",  {"command": f"rg -n install {S}"}),
    (False, "Bash",  {"command": f"git commit -m \"install foo into {S}/{existing}\""}),
    (False, "Bash",  {"command": f"cp -r {S} /tmp/backup"}),
    (False, "Bash",  {"command": f"cd {S}/{existing} && cp a.md b.md"}),
    (True,  "Bash",  {"command": f"cd {S} && mkdir newskill"}),
    (True,  "Bash",  {"command": "cd .claude && cp -r ../staging/skills/x skills/"}),
    (True,  "Bash",  {"command": f"d={S}; cp -r staging/skills/x $d/x"}),
    (True,  "Bash",  {"command": "cp -r staging/skills/x ./.claude//skills/x"}),
    (True,  "Bash",  {"command": f"mkdir -p {S}/{{a,b}}"}),
    (True,  "Bash",  {"command": f"bash scripts/install-skill.sh foo && cp -r staging/skills/bar {S}/"}),
    (True,  "Bash",  {"command": f"python3 -c \"import shutil; shutil.copytree('x', '{S}/x')\""}),
    (True,  "Bash",  {"command": f"git checkout other -- {S}/newskill"}),
    (True,  "Bash",  {"command": f"git restore --source other {S}/"}),
    (True,  "Bash",  {"command": f"touch {S}/newskill"}),
    # from the re-check
    (True,  "Bash",  {"command": f"find staging/skills/x -type f -exec cp {{}} {S}/x/ \\;"}),
    (True,  "Bash",  {"command": f"ls staging/skills | xargs -I{{}} cp -r staging/skills/{{}} {S}/"}),
    (True,  "Bash",  {"command": f"sh -c 'cp -r staging/skills/x {S}/x'"}),
    (True,  "Bash",  {"command": f"bash -c \"mkdir {S}/x\""}),
    (True,  "Bash",  {"command": f"cp -t {S}/ -r staging/skills/x"}),
    (True,  "Bash",  {"command": f"export D={S}; cp -r staging/skills/x $D/x"}),
    (True,  "Bash",  {"command": f"pushd {S} && mkdir x"}),
    (True,  "Bash",  {"command": f"(cd {S} && mkdir x)"}),
    (False, "Bash",  {"command": f"cat > /tmp/notes.md <<'EOF'\ninstall the skill into {S}/foo\ncp -r staging/skills/foo {S}/foo\nEOF"}),
    (False, "Bash",  {"command": f"git commit -F - <<'EOF'\nGuard: cp -r staging/skills/foo {S}/foo is blocked\nEOF"}),
    (False, "Bash",  {"command": f"tar -czf /tmp/s.tgz {S}"}),
    (True,  "Bash",  {"command": f"tar -xzf /tmp/s.tgz -C {S}"}),
    (False, "Bash",  {"command": f"cd {S} && cp {existing}/SKILL.md {existing}/SKILL.md.bak"}),
    (False, "Bash",  {"command": f"SRC={S}/{existing}; cp $SRC/SKILL.md /tmp/"}),
    (False, "Bash",  {"command": f"git restore --staged {S}/"}),
    (False, "Bash",  {"command": f"python3 -c \"import os; print(os.listdir('{S}/foo'))\""}),
    (False, "Bash",  {"command": f"echo 'a > {S}/x'"}),
    (True,  "Bash",  {"command": f"cd {root}/{S} && cp -r ../../staging/skills/x ."}),
    (False, "Bash",  {"command": f"cd {root}/{S} && cp -r /tmp/{existing} ."}),
]
bad = 0
for exp, tool, ti in cases:
    out = subprocess.run([sys.executable, guard], input=json.dumps(
        {"tool_name": tool, "tool_input": ti, "cwd": root}), capture_output=True, text=True,
        env={**os.environ, "CLAUDE_PROJECT_DIR": root}).stdout
    got = '"deny"' in out
    ok = got == exp
    bad += not ok
    print(("ok  " if ok else "FAIL"), "deny" if exp else "allow", tool, ti.get("command") or ti.get("file_path"))
print(f"{len(cases)-bad}/{len(cases)} passed")
sys.exit(1 if bad else 0)
