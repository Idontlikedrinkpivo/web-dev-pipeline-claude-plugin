# Adding a change to changes.json

For the plugin's maintainer, when cutting a release. A session upgrading a project does not read this file.

Add a row when a release changes what files the pipeline already wrote in a project should look like: a new
document or stage whose output older projects lack, a new section in a document, a new rule for existing text, a
renamed folder, a generated artifact that must be rebuilt. Not for a change inside a skill that leaves the
project's files as they are (wording, a gate, an executor, a model) — those take effect on the next run by
themselves.

## The row

```json
{
  "id": "api-descriptions",
  "version": "1.2.134",
  "title": "Описания в контракте API — для того, кто вызывает API",
  "what": "One or two plain Russian sentences: what the plugin does differently now.",
  "applies": {"exists": "documentation/api/openapi.yaml"},
  "behind": {"grep": {"path": "documentation/api", "pattern": "Порядок проверок|NFKC"}},
  "fix": "The skill and its reference that make the change, and exactly what to do — one step or the whole stage."
}
```

- `kind` — `"code"` when the change touches the project's code or settings (linter and CI config, a project
  skill, `.claude/settings.json`): `upgrade-code` makes it, with the project's checks around it. Leave it out for
  a document change, like the row above — `upgrade-docs` makes those.
- `id` — stable, kebab-case; a project's stamp lists skipped ids, so a lost one brings back a question the user has
  declined. Renamed or replaced — the former id goes into `"aliases": [...]` (`claude/tools/change_ids.py` checks it).
  The Codex edition's id goes there too when it is the same change: a project may be opened in both.
- `version` — the release that brings the change (`bash claude/tools/release.sh --dry-run` prints it).
- `applies` — true only for projects that have the thing at all: no API, no API rule.
- `behind` — true while the project lacks the change, false once it is made. It is the check the upgrade skill
  runs after the fix, so it must turn false when the fix is done, and stay false on a project written by the new
  release. Try it on a project written before the change and on one written after (the room-booking fixtures, a
  real project).
- `always` — `true` when what the project must hold changes with the plugin itself: a script the project keeps a copy of, with
  values the plugin moves on (the scanner's version and digest). A stamp closes every change up to its version, so without
  this mark the project is told once and never again. Pair it with a `differs` check: no row to add at the next move.
- A later change that supersedes an earlier one replaces it: one row, the later version, a check for the final
  form, the earlier id in `aliases`.

## Checks

`{"exists": path}`, `{"missing": path}` (a path with `*` is a glob — `*/skills/verify/SKILL.md` finds the
project skill under `.claude/` and `.agents/` alike), `{"grep": {"path": file or folder, "pattern": regex}}`,
`{"all": [...]}`, `{"any": [...]}`, `{"not": check}`. Paths are relative to the project's root. A grep reads
text files (`.md .yaml .yml .json .txt .sql .dbml .html`) under a folder, or every file a glob path names, whatever
its type (`*/Dockerfile`, `*/src/bootstrap/*` — keep globs to fixed depths: `**` walks `node_modules`); the pattern is
a Python regex in multiline mode. Prefer a sign that only the old format has — a heading it used, a word the new rule forbids —
over a sign of the new one; and keep it away from text where the old word is legitimate (a changelog, a quote).

A sign of the new form that every part must have (each Dockerfile, each linter config) is a `lacks` check, not
`{"not": {"grep": …}}`, which one new part satisfies for all: `{"lacks": {"paths": [...], "pattern": regex}}` is true
while any of the files lacks the pattern, and the script names them. Leave out the parts the rule does not suit
(`where` and `except` by the file's text, `part` by a check on its folder, `{dir}`), or the change stays pending forever; try it on a mixed project — one part new, one old, one of
another kind (a database image, a worker). The options are in the docstring of `project_format.py`.

A copy of the plugin's script that must hold the plugin's values is a `differs` check: `{"differs": {"path": <the
project's copy>, "from": "deploy-topology/scripts/trivy_images.py", "names": ["VERSION", "DIGEST"]}}` is true while a
line `NAME = "…"` of the project's copy says something else than the plugin's file (`from` starts at the skills folder), or is not
there. Name the values that matter, not the whole file: other differences of a copy are not the project's debt. No copy — false.

**A command that must run** is not proved by its name: `trivy_images\.py` also matches a commented-out call. Ask for the call on
a line with no `#` before it and an interpreter in front, a `\` line break allowed:
`(?i)^(?!\s*(?:echo|cp)\b)[^#\n]*(?:\bpython|\$\{?py)(?:[^#\n]|\\\n)*trivy_images\.py`.

**A stricter check of an old row** keeps its `id` — a refusal stays a refusal — and takes the new release's `version`, or the
projects stamped since would never be asked. One that already meets it is told nothing.

Check by hand: `python3 upgrade-docs/scripts/project_format.py list <project>` on both projects.
