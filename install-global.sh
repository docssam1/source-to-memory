#!/usr/bin/env sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SOURCE="$ROOT/skill/source-to-memory"

if [ ! -f "$SOURCE/SKILL.md" ]; then
  echo "Skill source not found: $SOURCE" >&2
  exit 1
fi

for TARGET in \
  "$HOME/.codex/skills/source-to-memory" \
  "$HOME/.claude/skills/source-to-memory" \
  "$HOME/.agents/skills/source-to-memory"
do
  mkdir -p "$TARGET"
  cp -R "$SOURCE/." "$TARGET/"
  test -f "$TARGET/SKILL.md"
  echo "Installed: $TARGET"
done
