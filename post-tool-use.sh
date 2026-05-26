#!/bin/bash
# claude-devtrack: PostToolUse hook
# Runs after Claude Code edits a file → updates .devtrack/filename.md

INPUT=$(cat)

TOOL_NAME=$(echo "$INPUT" | jq -r '.tool_name // ""')
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.path // .tool_input.file_path // ""')

# Only handle file edits
[[ -z "$FILE_PATH" ]] && exit 0
[[ "$TOOL_NAME" != "Edit" && "$TOOL_NAME" != "Write" && "$TOOL_NAME" != "MultiEdit" ]] && exit 0

PROJECT_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
IGNORE_FILE="$PROJECT_ROOT/.devtrackignore"
DEVTRACK_DIR="$PROJECT_ROOT/.devtrack"
REL_PATH="${FILE_PATH#$PROJECT_ROOT/}"

# Check .devtrackignore
if [[ -f "$IGNORE_FILE" ]]; then
  while IFS= read -r pattern || [[ -n "$pattern" ]]; do
    [[ "$pattern" =~ ^#.*$ || -z "$pattern" ]] && continue
    [[ "$REL_PATH" == $pattern* || "$REL_PATH" == *"$pattern"* ]] && exit 0
  done < "$IGNORE_FILE"
fi

DEVTRACK_FILE="$DEVTRACK_DIR/${REL_PATH}.md"
mkdir -p "$(dirname "$DEVTRACK_FILE")"

AUTHOR=$(git config user.name 2>/dev/null | head -c 1 || echo "?")
DATE=$(date +%Y-%m-%d)

# Create new or append change log
if [[ -f "$DEVTRACK_FILE" ]]; then
  grep -q "^## 変更" "$DEVTRACK_FILE" || printf "\n## 変更\n" >> "$DEVTRACK_FILE"
  echo "- $DATE $AUTHOR: 更新" >> "$DEVTRACK_FILE"
else
  cat > "$DEVTRACK_FILE" << MDEOF
# $REL_PATH

## 理由


## 変更
- $DATE $AUTHOR: 初回作成

## 要確認

MDEOF
fi

exit 0
