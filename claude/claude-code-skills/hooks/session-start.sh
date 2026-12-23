#!/bin/sh
# dev-pipeline: re-anchor a session on the pipeline's rules after a start, a resume, /clear or a context
# compaction; in a pipeline project, tell a fresh session it is the iteration's parent session. Prints a few lines into the session's context when the project has an open iteration
# (documentation/plans/<version>/ without summary.md), and a line when the project lacks format changes of the
# installed plugin (upgrade-docs and upgrade-code skills); prints nothing otherwise. Read-only.
set -u
input=$(cat 2>/dev/null)
dir="${CLAUDE_PROJECT_DIR:-}"
[ -n "$dir" ] || dir=$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("cwd") or "")' 2>/dev/null)
[ -n "$dir" ] || dir="$PWD"
src=$(printf '%s' "$input" | sed -n 's/.*"source"[[:space:]]*:[[:space:]]*"\([a-z]*\)".*/\1/p' | head -n 1)

# The project the session is in (project_scope.py): this folder, one above or below it, or a question when there are several.
# Without a working Python the marks alone tell it: up to the repository's root, then three folders down.
root="$(cd "$(dirname "$0")/.." && pwd)"
marked() { [ -f "$1/documentation/.dev-pipeline.json" ] || [ -d "$1/documentation/plans" ]; }
if [ -f "$dir/documentation/.dev-pipeline.json" ] && [ -e "$dir/.git" ]; then
  project="$dir"   # nothing to search for: most sessions, and the search costs a start of Python
elif project=$(python3 "$root/pipeline/scripts/project_scope.py" --hook "$dir" </dev/null 2>/dev/null); then
  case "$project" in "dev-pipeline: "*) printf '%s\n' "$project"; exit 0 ;; esac
else
  project=""; up="$dir"
  until marked "$up" || [ -e "$up/.git" ] || [ -z "${up%/*}" ] || [ "${up%/*}" = "$up" ]; do up=${up%/*}; done
  if marked "$up"; then project="$up"
  elif [ -e "$up/.git" ]; then
    for d in "$up"/*/ "$up"/*/*/ "$up"/*/*/*/; do marked "${d%/}" && { project="${d%/}"; break; }; done
  fi
  [ -d "$up/.claude-plugin" ] && ! marked "$up" && project=""
fi
[ -n "$project" ] && [ "$project" -ef "$dir" ] && project="$dir"

# The other hooks do nothing, silently, on a missing or too old Python: the owner is told once, in a pipeline project.
if [ -n "$project" ] && [ "$src" != compact ] && [ "$src" != resume ] &&
  ! python3 -S -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
  have=$(command -v python3 >/dev/null 2>&1 && python3 -V 2>&1 | grep '^Python [0-9]' | head -n 1)   # a Mac without the developer tools has a stub that only asks to install them
  echo "dev-pipeline: передай владельцу этой строкой в начале ответа: «Защита и страницы прогресса плагина dev-pipeline сейчас не работают: нужен Python 3.9 или новее, а здесь ${have:-его нет}. Поставьте его (Mac: brew install python; Linux: пакет python3) и откройте новую сессию»."
fi

# Format changes of the plugin the project's files do not have yet (upgrade-docs, upgrade-code): on a new session or /clear,
# not after a compaction or a resume; silent when in line.
fmt="$root/upgrade-docs/scripts/project_format.py"
[ -f "$fmt" ] || fmt="$root/skills/upgrade-docs/scripts/project_format.py"   # the Codex layout
if [ "$src" != compact ] && [ "$src" != resume ] && [ -f "$fmt" ] && command -v python3 >/dev/null 2>&1; then
  { [ -d "$dir/.claude-plugin" ] && [ -z "$project" ]; } || python3 "$fmt" hook "${project:-$dir}" </dev/null 2>/dev/null
fi

# The parent session (pipeline → references/parent-session.md): in a pipeline project, a fresh session is the
# iteration's parent when the host can start sessions — said on a start or /clear; a compaction or a resume keeps
# whatever role the session already had.
[ -n "$project" ] || exit 0
if [ "$src" != compact ] && [ "$src" != resume ]; then
  echo "dev-pipeline: unless your first message names a parent session («ты — подсессия», «родительская сессия — …»), this session is the iteration's PARENT when the host can start sessions (Claude Desktop: mcp__ccd_session__start_session — often deferred, load it with ToolSearch first): run no stage here; open each stage in a nested session with a fresh context and open the next one when it reports (read dev-pipeline:pipeline → references/parent-session.md before the first step). Without that tool, run the stages here as usual."
fi
if [ "$src" = compact ]; then
  echo "dev-pipeline: if this session is an iteration's parent (it opened nested sessions) or a nested one (its first message named a parent), it keeps that role after the compaction; a nested one unsure of its stage runs pipeline/scripts/subsessions.py <project> <version> whoami <its own session id> (pipeline → references/parent-session.md)."
fi

at=.
if [ "$project" != "$dir" ]; then
  at="\"$project\""
  echo "dev-pipeline: the project is $project, not this session's folder: the documentation/ paths are inside it, and every script gets this folder."
fi
plans="$project/documentation/plans"
[ -d "$plans" ] || exit 0

open=""
for v in "$plans"/*/; do
  v=${v%/}; name=${v##*/}
  case "$name" in archive|*[!0-9.]*) continue ;; esac
  [ -f "$v/summary.md" ] || open="$open $name"
done
open=${open# }
[ -n "$open" ] || exit 0

# keep in step with FILES in pipeline/scripts/progress_page.py (pipeline → references/progress-files.md)
stage_of() {
  case "$1" in
    progress.md|progress-mutation.md) echo "work" ;;
    progress-design.md) echo "ui-design" ;;
    progress-screen-specs.md) echo "screen-spec" ;;
    progress-test-cases.md) echo "ui-test-cases (write)" ;;
    test-run.md) echo "ui-test-cases (run)" ;;
    progress-scaffold.md) echo "repo-scaffold" ;;
    progress-stands.md) echo "deploy-topology MODE stands" ;;
    progress-ci.md) echo "ci-pipeline" ;;
    progress-deploy.md) echo "deploy-topology" ;;
    security-audit.md) echo "security-audit" ;;
    docs-consistency.md) echo "docs-consistency" ;;
    plan.md|plan-review.md) echo "plan" ;;
    *) echo "" ;;
  esac
}

v=$(printf '%s\n' $open | sort -t. -k1,1n -k2,2n -k3,3n | tail -n 1)
n=$(printf '%s\n' $open | grep -c .)
last=$(cd "$plans/$v" 2>/dev/null && ls -t progress*.md test-run.md security-audit.md docs-consistency.md plan-review.md plan.md 2>/dev/null | head -n 1)
stage=""
[ -n "$last" ] && stage=$(stage_of "$last")

case "$src" in
  compact) why="The context was just compacted: the rules of the skills read earlier are not in the summary." ;;
  clear) why="The context was just cleared." ;;
  resume) why="This session was resumed." ;;
  *) why="A new session in a project with an open iteration." ;;
esac

if [ "$n" -gt 1 ]; then
  echo "dev-pipeline: $n open iterations ($open); the newest is $v (documentation/plans/$v/). The older ones have no summary.md — the pipeline asks which is current before stamping anything."
else
  echo "dev-pipeline: open iteration $v (documentation/plans/$v/)."
fi
if [ -n "$stage" ]; then
  echo "Last stage by its files: $stage — progress in documentation/plans/$v/$last."
fi
echo "$why Before continuing pipeline work, read again: a nested session (its first message names a parent: «Ты — подсессия «…») — pipeline → references/parent-session.md → The nested session, only that section, and its stage's skill; any other session — the dev-pipeline:pipeline skill and the current stage's skill. Take the state from the files on disk, not from memory."
where="$root/pipeline/scripts/where_am_i.py"
[ -f "$where" ] || where="$root/skills/pipeline/scripts/where_am_i.py"   # the Codex layout
echo "For «где я», «что дальше» or before resuming a stage, run python3 \"$where\" \"$project\" and take the state from its output (pipeline → Where am I)."
link="$root/pipeline/scripts/progress_link.py"
[ -f "$link" ] || link="$root/skills/pipeline/scripts/progress_link.py"   # the Codex layout
push="$root/pipeline/scripts/push_branch.py"
[ -f "$push" ] || push="$root/skills/pipeline/scripts/push_branch.py"   # the Codex layout
echo "Most often lost:"
echo "- A stage's progress: only the line python3 \"$link\" <progress file .md> prints, pasted as printed — never a link written by hand, never the .md."
echo "- A finished document: committed before asking about the next stage or stopping."
echo "- At every stage's close (work too) and every stop the iteration's branch is pushed with python3 \"$push\" $at --own <the stage's report> — at a close the stage's documents are final; a stop may send a draft («этап не закрыт» in its commit); the tag and the merge are the user's."
echo "- A turn ends only with the next step already running, unless it ends on a question to the user."
echo "- Every Monitor or background wait you started: stopped when its work ends."
# the rules of the stage the session ran last, from its transcript (pipeline → references/keep-after-compaction.md)
if [ "$src" = compact ]; then
  keep="$root/pipeline/scripts/keep_rules.py"
  [ -f "$keep" ] || keep="$root/skills/pipeline/scripts/keep_rules.py"   # the Codex layout
  tp=$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("transcript_path") or "")' 2>/dev/null)
  [ -n "$tp" ] && [ -f "$keep" ] && python3 "$keep" "$tp" 2>/dev/null
fi
for note in resume.md resume-audit.md; do   # the acceptance and the audit can run side by side, a note each
  [ -f "$plans/$v/$note" ] && echo "A run left documentation/plans/$v/$note: read it first and check each claim against git, the tree and docker before continuing (pipeline → references/pause-and-resume.md)."
done
{ [ -f "$project/.claude/skills/verify/SKILL.md" ] || [ -f "$dir/.claude/skills/verify/SKILL.md" ]; } && echo "This project has .claude/skills/verify: run its doctor before driving the app."
exit 0
