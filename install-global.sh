#!/usr/bin/env sh
set -eu

umask 077

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
KNOWN_SKILLS="source-to-memory evidence-gated-learning-pipeline"
SELECTED_SKILL="all"
TARGET_NAMES=""
DRY_RUN=0

usage() {
  cat <<'EOF'
Usage: sh ./install-global.sh [options]

Options:
  --skill all|source-to-memory|evidence-gated-learning-pipeline
  --target common|claude|codex-home   May be repeated. Defaults to common.
  --dry-run                           Validate and print actions without writing.
  -h, --help                          Show this help.

Common and codex-home are alternative Codex discovery roots and cannot be
selected together. codex-home requires an absolute CODEX_HOME.
EOF
}

die() {
  echo "ERROR: $*" >&2
  exit 1
}

add_target() {
  case " $TARGET_NAMES " in
    *" $1 "*) ;;
    *) TARGET_NAMES="$TARGET_NAMES $1" ;;
  esac
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --skill)
      [ "$#" -ge 2 ] || die "--skill requires a value"
      SELECTED_SKILL=$2
      shift 2
      ;;
    --target)
      [ "$#" -ge 2 ] || die "--target requires a value"
      case "$2" in
        common|claude|codex-home) add_target "$2" ;;
        *) die "unknown target: $2" ;;
      esac
      shift 2
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      die "unknown option: $1"
      ;;
  esac
done

case "$SELECTED_SKILL" in
  all) SELECTED_SKILLS=$KNOWN_SKILLS ;;
  source-to-memory|evidence-gated-learning-pipeline) SELECTED_SKILLS=$SELECTED_SKILL ;;
  *) die "unknown skill: $SELECTED_SKILL" ;;
esac

if [ -z "$TARGET_NAMES" ]; then
  TARGET_NAMES=" common"
fi

case " $TARGET_NAMES " in
  *" common "*) HAS_COMMON=1 ;;
  *) HAS_COMMON=0 ;;
esac
case " $TARGET_NAMES " in
  *" codex-home "*) HAS_CODEX_HOME=1 ;;
  *) HAS_CODEX_HOME=0 ;;
esac
if [ "$HAS_COMMON" -eq 1 ] && [ "$HAS_CODEX_HOME" -eq 1 ]; then
  die "common and codex-home are alternatives; select only one to avoid duplicate copies"
fi

[ -n "${HOME:-}" ] || die "HOME is not set"

frontmatter_value() {
  key=$1
  file=$2
  awk -v wanted="$key" '
    NR == 1 {
      sub(/\r$/, "")
      if ($0 != "---") exit 2
      next
    }
    {
      sub(/\r$/, "")
      if ($0 == "---") {
        closed = 1
        exit
      }
      prefix = wanted ":"
      if (index($0, prefix) == 1) {
        value = substr($0, length(prefix) + 1)
        sub(/^[ \t]+/, "", value)
        sub(/[ \t]+$/, "", value)
        first = substr(value, 1, 1)
        last = substr(value, length(value), 1)
        if ((first == "\"" && last == "\"") || (first == "\047" && last == "\047")) {
          value = substr(value, 2, length(value) - 2)
        }
        print value
        found = 1
      }
    }
    END { if (!found || !closed) exit 3 }
  ' "$file"
}

check_no_symlink_components() {
  current=$1
  while :; do
    [ ! -L "$current" ] || die "refusing symlink destination component: $current"
    parent=$(dirname "$current")
    [ "$parent" != "$current" ] || break
    current=$parent
  done
}

check_no_symlink_tree() {
  path=$1
  check_no_symlink_components "$path"
  if [ -e "$path" ]; then
    [ -d "$path" ] || die "destination exists and is not a directory: $path"
    link=$(find "$path" -type l -print 2>/dev/null | sed -n '1p')
    [ -z "$link" ] || die "refusing destination tree containing a symlink: $link"
  fi
}

validate_skill() {
  source=$1
  expected=$2
  [ -d "$source" ] || die "skill source directory not found: $source"
  [ ! -L "$source" ] || die "skill source directory is a symlink: $source"
  skill_file=$source/SKILL.md
  [ -f "$skill_file" ] || die "skill source is missing SKILL.md: $source"
  [ ! -L "$skill_file" ] || die "SKILL.md is a symlink: $skill_file"

  source_link=$(find "$source" -type l -print 2>/dev/null | sed -n '1p')
  [ -z "$source_link" ] || die "skill source contains a symlink: $source_link"

  name=$(frontmatter_value name "$skill_file") || die "invalid or missing name frontmatter: $skill_file"
  description=$(frontmatter_value description "$skill_file") || die "invalid or missing description frontmatter: $skill_file"
  [ "$name" = "$expected" ] || die "SKILL.md name '$name' does not match directory '$expected'"
  case "$name" in
    *[!a-z0-9-]*|-*|*-|*--*) die "invalid skill name: $name" ;;
  esac
  [ -n "$description" ] || die "SKILL.md description is required: $skill_file"
  if grep -Eiq '\[TODO|TODO[[:space:]]*:' "$skill_file"; then
    die "SKILL.md contains an unfinished TODO placeholder: $skill_file"
  fi
}

is_excluded_path() {
  relative=$1
  case "/$relative/" in
    */__pycache__/*|*/.pytest_cache/*|*/.source-memory/*|*/.evidence-pipeline/*|*/.git/*)
      return 0
      ;;
  esac
  name=${relative##*/}
  case "$name" in
    .DS_Store|Thumbs.db|source-memory.json|pipeline.json|.env|.env.*|*.pyc|*.pyo|*.tmp|*.log|*.local)
      return 0
      ;;
  esac
  return 1
}

copy_skill_to_stage() {
  source=$1
  stage=$2
  file_list=$stage.files-$$
  if ! mkdir -p "$stage"; then
    return 1
  fi
  if ! find "$source" -type f -print > "$file_list"; then
    rm -f "$file_list"
    return 1
  fi
  while IFS= read -r file; do
    relative=${file#"$source"/}
    if is_excluded_path "$relative"; then
      continue
    fi
    staged_file=$stage/$relative
    if ! mkdir -p "$(dirname "$staged_file")"; then
      rm -f "$file_list"
      return 1
    fi
    if ! cp -p "$file" "$staged_file"; then
      rm -f "$file_list"
      return 1
    fi
    if ! cmp -s "$file" "$staged_file"; then
      echo "ERROR: staged file verification failed: $relative" >&2
      rm -f "$file_list"
      return 1
    fi
  done < "$file_list"
  rm -f "$file_list"
  return 0
}

safe_remove_tree() {
  path=$1
  target_root=$2
  skill_name=$3

  [ -e "$path" ] || return 0
  case "$path" in
    "$target_root/$skill_name"|"$target_root/.$skill_name.stage-"*|"$target_root/.$skill_name.backup-"*) ;;
    *) die "refusing to remove unrecognized installer path: $path" ;;
  esac
  check_no_symlink_tree "$path"
  rm -rf "$path"
}

target_root_for() {
  case "$1" in
    common)
      printf '%s\n' "$HOME/.agents/skills"
      ;;
    claude)
      printf '%s\n' "$HOME/.claude/skills"
      ;;
    codex-home)
      [ -n "${CODEX_HOME:-}" ] || die "CODEX_HOME must be set for the codex-home target"
      case "$CODEX_HOME" in
        /*) ;;
        *) die "CODEX_HOME must be an absolute path: $CODEX_HOME" ;;
      esac
      codex_root=${CODEX_HOME%/}
      printf '%s\n' "$codex_root/skills"
      ;;
  esac
}

install_one_skill() {
  skill_name=$1
  source=$2
  target_root=$3
  destination=$target_root/$skill_name

  check_no_symlink_components "$target_root"
  mkdir -p "$target_root"
  check_no_symlink_components "$target_root"
  check_no_symlink_tree "$destination"

  token=$$-$(date +%s)
  stage=$target_root/.$skill_name.stage-$token
  backup=$target_root/.$skill_name.backup-$token
  existing_moved=0
  installed_moved=0

  if ! copy_skill_to_stage "$source" "$stage"; then
    safe_remove_tree "$stage" "$target_root" "$skill_name"
    return 1
  fi
  if ! (validate_skill "$stage" "$skill_name"); then
    safe_remove_tree "$stage" "$target_root" "$skill_name"
    return 1
  fi

  if [ -e "$destination" ]; then
    if ! mv "$destination" "$backup"; then
      safe_remove_tree "$stage" "$target_root" "$skill_name"
      return 1
    fi
    existing_moved=1
  fi

  if mv "$stage" "$destination"; then
    installed_moved=1
  else
    if [ "$existing_moved" -eq 1 ]; then
      mv "$backup" "$destination"
    fi
    safe_remove_tree "$stage" "$target_root" "$skill_name"
    return 1
  fi

  if ! (validate_skill "$destination" "$skill_name") || [ ! -f "$destination/SKILL.md" ]; then
    if [ "$installed_moved" -eq 1 ]; then
      safe_remove_tree "$destination" "$target_root" "$skill_name"
    fi
    if [ "$existing_moved" -eq 1 ]; then
      mv "$backup" "$destination"
    fi
    return 1
  fi

  if [ "$existing_moved" -eq 1 ]; then
    safe_remove_tree "$backup" "$target_root" "$skill_name"
  fi
  echo "Installed $skill_name -> $destination"
}

for skill_name in $SELECTED_SKILLS; do
  validate_skill "$ROOT/skill/$skill_name" "$skill_name"
done

for target_name in $TARGET_NAMES; do
  target_root=$(target_root_for "$target_name")
  check_no_symlink_components "$target_root"
  for skill_name in $SELECTED_SKILLS; do
    destination=$target_root/$skill_name
    check_no_symlink_tree "$destination"
    if [ "$DRY_RUN" -eq 1 ]; then
      echo "DRY RUN: install $skill_name -> $destination"
    fi
  done
done

[ "$DRY_RUN" -eq 0 ] || exit 0

for target_name in $TARGET_NAMES; do
  target_root=$(target_root_for "$target_name")
  for skill_name in $SELECTED_SKILLS; do
    install_one_skill "$skill_name" "$ROOT/skill/$skill_name" "$target_root"
  done
done
