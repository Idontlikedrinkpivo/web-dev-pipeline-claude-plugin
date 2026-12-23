# When a version is born

Read when deciding whether this run creates a document's first version or
stamps a new one (Which mode am I in).

**The same rule for every contract** — SRS, OpenAPI, the DB schema, the
three architecture documents and the screen specs. Writers (`srs-writer`,
`openapi-spec-generator`, `db-schema-design`, `clean-architecture-design`,
`screen-spec`), `grill-me`, `doc-review`, `plan` and `work` edit bodies and
never touch `version`, `updated`, `info.version`, or the changelog. A
correction pass, a reversal, and an applied finding stay on the last
stamped number — and so do the commits that need no request (`SKILL.md` →
Commits that are not stamps). Opening an iteration fixes the service version (`pipeline`
→ Service version), not a document's: a document takes that number only
when a commit stamps a change in it.

**Stamps happen at three moments, by these steps only:** when a document
stage closes (its gates run or skipped — `pipeline` → Asking before a
transition); at the iteration's close, before the tag (`pipeline` → End of
the pipeline), over every contract document that still differs from its
last stamped state — decisions changed after the plan, fixes after the UI
run or the audit — so the release's journal carries them; and when the
user asks to version or publish. A writer, a gate or a review mid-stage
never stamps.

**At a stage's close** — or when the user stops at a gate or transition
question after the document is written — the steps below run over that stage's documents
only — the SRS, the schema (with its new migration files), the API, the
three architecture documents, or the screen specs — with no question, and
the commit message names them and their gates, so a later session reads
them from `git log` (`pipeline` → Where am I): `docs: <документ> <version> ·
review: <state>` («docs: схема БД и миграция 0007 2.1.1 · review: прошёл»),
an SRS with its two gates — `docs: SRS <version> · grill: <state> · review:
<state>`. This **close commit** is made at every stage's close, even when
nothing is stamped (step 2), each state one of `прошёл`, `пропущен` (the user chose B on the gate's
question — not offered again) or `не запускался` (the question was not
answered: the user stopped first, or the session ended — «где я» offers
it again). A stop is never written as `пропущен`. A later change in the same
iteration (a decision changed, a gate re-run) stamps again at its own close
under the same version: rows of this version are amended, not doubled.

1. Compare each contract file with its **last stamped state** — the
   commit that last moved its `version` line (`info.version` for
   OpenAPI; for a split set, the index file's). Not `HEAD`:
   decision-change and move commits since then are in that diff, and
   they are what the stamp types. Run
   `python3 "${CLAUDE_SKILL_DIR}/scripts/doc_state.py" . dirty` (from
   another skill: the plugin's `doc-versioning/scripts/doc_state.py`; at a
   stage's close add `--only <each document of the stage>`): it lists each
   contract document that differs — SRS with `areas/`, the schema, OpenAPI
   with its parts, the three architecture documents, the screen specs —
   with its last stamp, its files, uncommitted edits, and the
   upgrade-docs commits whose hunks get no row; `--diff` prints each
   differing document's diff against that stamp, which is what step 4
   types. Code, plans, migrations, the frames register and unversioned
   drafts are not in it.
2. It exits 0 — nothing differs from its last stamped state: nothing is
   stamped; report it. At the iteration's close or on a request, commit
   nothing. **At a stage's close, still make the close commit, empty**
   (`git commit --allow-empty --only -m "docs: <документ> <version> ·
   review: <state>"`; `--only` keeps it empty when another session has
   files staged): it is the one record that the stage closed and what its
   gates did — `where_am_i.py` and `doc_state.py` read it from the whole
   log, and a skipped gate has nowhere else to be written. An empty commit
   does not say whose it is: when the repository holds several projects,
   add this one's folder from the repository's root as the body
   (`-m "apps/booking"`), or it closes no stage. Measured: a new
   document's stage had no close at all, and «где я» offered closed stages
   again.
3. Read the iteration's version: the name of the open
   `documentation/plans/<version>/` (no `summary.md`), and be on
   `iteration/<version>`. The stage that changed the document should have
   opened it; when none is open, or the branch is another one, open it now
   by `pipeline` → Service version — the number asked as a question, then
   `open_iteration.py` (`pipeline` → `references/service-version.md`).
   Never stamp on `main`. Two open folders — stop and ask which one is
   current.
4. For each file that differs, run `references/guardrails.md`. List the
   cited tokens its diff against the last stamped state touches — the file
   about to be committed, not the previous chat turn, so several
   correction passes and decision-change commits are one set of rows (a
   move changes no token and gets none) — and type each change once
   (What a version is). When no change gets a row, `version`, `updated`,
   and the changelog stay as HEAD had them. Otherwise set `version` to the
   iteration's version, `updated` to today, and add one row per changed
   cited token (or a tight group) at the top of the changelog, with
   `Кого затрагивает` taken from the writer's downstream verdict. A commit
   with three changes writes three rows. A clean sibling gets no row: a
   commit of the API does not add a row to the architecture journal, the
   schema journal, or the SRS journal.
5. In the same files, refresh each pin whose source rows after the pin are
   all «уточняет» (Staleness and cascade). Move no other pin. Then run
   `python3 "${CLAUDE_SKILL_DIR}/scripts/doc_check.py" . --only <each stamped file>` (from another
   skill: the plugin's `doc-versioning/scripts/doc_check.py`): frontmatter, journal, pins, ids,
   migrations, OpenAPI — each line it prints is fixed before the commit:
   lines in what the stamp just wrote (`version`, `updated`, journal rows,
   pins) by you; three or more in a document's body by `doc-typist` `MODE
   revise`, one `SETTLEMENT` line each (`executor-catalog` → Nesting).
   The stamp itself — `version`, `updated`, journal rows, pins — is never
   delegated: you write it, however many screen specs or scenarios it
   spans. No `general-purpose` agent, ever (`executor-catalog` → Dispatch
   contract); the only agent here is `doc-typist` for a body fix.
6. One commit — at a stage's close `docs: <документ> <version> · review:
   <state>` (an SRS with its gates: `docs: SRS <version> · grill: <state> ·
   review: <state>`), with `--allow-empty --only` when steps 2 and 4 left nothing
   to stage, at the iteration's close `docs: документы <version> перед
   тегом`, on the user's request `docs: publish document versions`. Stage
   only the files just stamped, plus a new file in `db/migrations/` or a
   rebuilt unversioned diagram that belongs to a dirty schema or
   architecture, and — when the project has `documentation/_web-docs/` — the
   site, after waiting for its rebuild (`python3 <docs-site skill
   folder>/scripts/rebuild.py . --wait`). Do not stage a plan folder's
   file. When this commit is the first to carry the site, give the user
   its link after the commit (`docs-site` → step 3).
7. Report each file with its `version` and the rows it got, by type, or
   «версия не менялась».

**Several commits in one iteration** add rows under the same version. A
token that already has a row of this version gets that row amended, not a
second one: the type is measured against the last release, so a token born
in this iteration stays «добавляет» however often it changed since.

**A file git has never had.** The writer creates it at
`version: <iteration version>` with one «первый выпуск» row typed «—». The
first commit sets that row's date and keeps it the only row; while it is
the «первый выпуск» of the open iteration, later commits of that iteration
add no rows either — everything in the file is still its first release.
Its stage therefore closes with the empty close commit (step 2), and the
document's state at that commit is its stamp for `doc_state.py`.

`brainstorm` is not versioned. There is no visual-contract document: the look
is the Figma file; the frames register lists its screens and `nodeId`s, and
each screen spec cites them. OpenAPI has no markdown table: its number is
`info.version` and its rows are `info.x-changelog`, both stamped by the same
commit (`references/changelog.md`).

