#!/bin/sh
# dev-pipeline: after an edit of a document under documentation/ (plans/ and the site itself left out), regenerate the
# table documents when the schema changed (db-schema-design/scripts/table_docs.py), then rebuild the project's
# documentation site in the background — or build it, at the project's first document (rebuild.py decides, and leaves
# out a project that declined the site). The project is the one the file lies in (pipeline/scripts/project_scope.py →
# of_file), whatever folder of the repository the session is in. Fires for subagents' edits too. Silent, returns at once, never fails the
# tool call.
input=$(cat 2>/dev/null)
case "$input" in
  *documentation/*) ;;
  *) exit 0 ;;
esac
dir="${CLAUDE_PROJECT_DIR:-}"
[ -n "$dir" ] || dir=$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("cwd") or "")' 2>/dev/null)
[ -n "$dir" ] || dir="$PWD"
# Only the path of the file the tool changed — tool_input.file_path of Edit, Write and MultiEdit — never the rest of
# the input: the old and new text of an edit may name a documentation/ path, and a code edit that mentions one must
# not start a rebuild with --api and npx.
root="$(cd "$(dirname "$0")/.." && pwd)"
changed=$(printf '%s' "$input" | python3 -c '
import json, os, re, sys
from pathlib import Path
sys.path.insert(0, sys.argv[2])
import project_scope
try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(0)
root = os.path.realpath(sys.argv[1])
ti = data.get("tool_input") if isinstance(data, dict) else None
p = ti.get("file_path") if isinstance(ti, dict) else None
if isinstance(p, str) and p:
    full = os.path.realpath(p if os.path.isabs(p) else os.path.join(root, p))
    home = project_scope.of_file(Path(full), Path(root))
    rel = os.path.relpath(full, home).replace(os.sep, "/") if home else ""
    # another folder than the session is in: its documentation/ may be somebody else, only the marks tell
    if rel and not re.match(r"documentation/(?:plans/|_web-docs/|_site/|\.)", rel) and (str(home) == root or project_scope.marks(home)):
        print(home, rel, sep="\t")
' "$dir" "$root/pipeline/scripts" 2>/dev/null | sort -u)
[ -n "$changed" ] || exit 0
printf '%s\n' "$changed" | while IFS="$(printf '\t')" read -r dir paths; do
  # The schema changed: regenerate its table documents first (db-schema-design), so the site gets them too.
  case "$paths" in
    *documentation/db/*)
      if printf '%s\n' "$paths" | grep '^documentation/db/' | grep -v -q '^documentation/db/tables/'; then
        tables="$root/db-schema-design/scripts/table_docs.py"
        python3 "$tables" "$dir" >/dev/null 2>&1
      fi ;;
  esac
  script="$root/docs-site/scripts/rebuild.py"
  case "$paths" in
    *documentation/api/*) python3 "$script" "$dir" --api >/dev/null 2>&1 ;;
    *) python3 "$script" "$dir" >/dev/null 2>&1 ;;
  esac
done
exit 0
