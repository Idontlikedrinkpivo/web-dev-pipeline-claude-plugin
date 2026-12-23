#!/bin/sh
# dev-pipeline: UserPromptSubmit — a message that carries what looks like a key, token, password or connection
# string gets one instruction for the model: never store or repeat the value, name its variable, tell the user it
# was not saved and is worth revoking (pipeline → Secrets).
#
# Why a hook: the pipeline copies the user's words into documents and agents' packets (the business requirements,
# the SRS, every SOURCE TEXT), so a pasted key would travel into files and commits before any rule was read. The
# shapes live in secret_scan.py; the value itself is never printed.
#
# Narrow on purpose: it acts only when a shape matches, and then only in a repository with a pipeline project (as
# ask-in-chat.sh) — in this order, for the search of the project may have to ask git. Silent otherwise; without python3 it does nothing; never fails the
# session.
input=$(cat 2>/dev/null)
dir="${CLAUDE_PROJECT_DIR:-}"
[ -n "$dir" ] || dir=$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("cwd") or "")' 2>/dev/null)
[ -n "$dir" ] || dir="$PWD"
said=$(printf '%s' "$input" | python3 "$(dirname "$0")/secret_scan.py" 2>/dev/null)
[ -n "$said" ] || exit 0
[ -n "$(python3 "$(dirname "$0")/../pipeline/scripts/project_scope.py" --hook "$dir" 2>/dev/null)" ] && printf '%s\n' "$said"
exit 0
