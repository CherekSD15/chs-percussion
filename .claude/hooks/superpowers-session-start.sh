#!/usr/bin/env bash
# SessionStart: load superpowers' "using-superpowers" guide into context, as the
# upstream plugin hook does (obra/superpowers hooks/session-start), adapted for
# skills copied into this repo's .claude/skills/.
set -euo pipefail
root="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
f="$root/.claude/skills/using-superpowers/SKILL.md"
c="(using-superpowers skill not found at $f)"
[ -r "$f" ] && { IFS= read -r -d '' c < "$f" || true; }
r="$root/.claude/skills/REPO-RULES.md"
if [ -r "$r" ]; then IFS= read -r -d '' rules < "$r" || true
  c="REPO RULES (these override every skill, using-superpowers included):"$'\n\n'"$rules"$'\n\n---\n\n'"You have superpowers. Below is your using-superpowers skill; for all other skills, use the Skill tool."$'\n\n'"$c"
else c="You have superpowers. Below is your using-superpowers skill; for all other skills, use the Skill tool."$'\n\n'"$c"; fi
c="$(printf '%s' "$c" | tr -d '\000-\010\013\014\016-\037')"
c="${c//\\/\\\\}"; c="${c//\"/\\\"}"; c="${c//$'\n'/\\n}"; c="${c//$'\r'/}"; c="${c//$'\t'/\\t}"
printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$c"
