#!/usr/bin/env bash
# Install a reviewed skill from staging/skills/<name>/ into .claude/skills/<name>/.
#
#   bash scripts/install-skill.sh <name>
#
# Requires staging/skills/<name>.REVIEW.md containing the lines
#   Source: <repo or upload, with commit or date>
#   Review: complete
# written only after every file was read and any delegated review has reported.
# Refuses if the skill is already installed (update existing skills by editing
# them in place, after the same review), and refuses staged skills that contain
# symlinks (a link's target can change after the review). The review file is
# copied to the skill as SOURCE.md. This script is the only way the
# skill-install-guard hook lets a new skill folder appear.
set -euo pipefail
name="${1:-}"
[[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || { echo "usage: bash scripts/install-skill.sh <name>" >&2; exit 2; }
cd "$(dirname "$0")/.."            # the repo this script belongs to, wherever it is run from
src="staging/skills/$name"; rev="staging/skills/$name.REVIEW.md"; dst=".claude/skills/$name"
[ ! -L "$src" ] || { echo "install-skill: $src is a symlink; stage a real copy." >&2; exit 1; }
[ -f "$src/SKILL.md" ] || { echo "install-skill: $src/SKILL.md not found (stage the skill there first)." >&2; exit 1; }
links=$(find "$src" -type l)
[ -z "$links" ] || { echo "install-skill: $src contains symlinks, refusing:" >&2; echo "$links" >&2; exit 1; }
[ -f "$rev" ] || { echo "install-skill: no review record at $rev." >&2; exit 1; }
grep -qE '^Review:[[:space:]]*complete[[:space:]]*$' "$rev" || { echo "install-skill: $rev does not say 'Review: complete'." >&2; exit 1; }
grep -qE '^Source:[[:space:]]*\S' "$rev" || { echo "install-skill: $rev has no 'Source:' line." >&2; exit 1; }
[ ! -e "$dst" ] || { echo "install-skill: $dst already exists; not overwriting." >&2; exit 1; }
mkdir -p .claude/skills
cp -R "$src" "$dst"
cp "$rev" "$dst/SOURCE.md"
# Mark which repo it was installed into: the skill-folder backstop accepts an
# uncommitted skill only with this line, so a copy from another repo is reported.
# The name comes from the hook itself so the two always agree.
repo=$(python3 .claude/hooks/skill-folder-backstop.py --repo-name 2>/dev/null </dev/null || true)
[ -n "$repo" ] || repo=$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)")
printf '\nInstalled-into: %s (%s)\n' "$repo" "$(date +%F)" >> "$dst/SOURCE.md"
echo "install-skill: installed $name to $dst (review record copied to $dst/SOURCE.md)."
