# Increment: when the architecture documents already exist

Read this when any of the three documents (foundation, domain model,
scenarios of an area) already exists — a feature added to a designed
system. The orchestrator reads "Which modes run" and "What the writer
reads"; each writer reads the rest. Each output is the same document, edited in place, not a second
file and not a new version number. Read the `doc-versioning` skill and
follow it. A write touches neither `version` nor the changelog: the
stamping commit writes the version and one typed row per changed name.

## Which modes run

Pick from what changed in the inputs (SRS diff, schema diff, OpenAPI
diff, the user's request). Run the picked modes in the greenfield order:
foundation → domain → scenarios.

| What changed | Mode | Why only this |
|---|---|---|
| a new or changed business rule, a new entity or value object, a new state | `domain` | rules have one home; a scenario that only cites the rule id does not change |
| a new or changed use case or query | `scenarios:<area>` of each touched area — the documents of the touched groups | one living document per SRS group; other groups and areas are not re-read |
| a use case in a new SRS group | the group joins an area: an existing one (`foundation` §2 row gains the group; `scenarios:<area>` adds `scenarios/<area>/<group>.md`) or a new one (`foundation` §2 row, §5 folder, lint + a new `scenarios:<area>`, which creates `scenarios/<area>/`) | an area is a module; the tree and lint must know a new one |
| a new port, external system, store, transaction model (outbox vs in-request), stack, or level | `foundation` | these are the fundamental decisions it owns |
| a new method on an existing port, a new named error's HTTP row, a new config variable | `foundation`, graded as a mechanical increment | a signature and a mapping have one home; usually added by the writer of a scenario that needs it (`ALSO CHANGED`) |
| a field added to an entity | `domain` (sketch, «Поля также в:»); the scenarios whose read models show it | — |

A document no row picks is **untouched**. Name each untouched document in
the report with its reason («фундамент не тронут: новых портов, хранилищ
и внешних систем нет»). Those lines are the evidence that the increment
does not contradict an earlier decision.

One writer settles every picked document. When a picked document needs
a name another document lacks (a port method, a named error and its
HTTP row, an entity method), the writer adds it there and lists that
document under `ALSO CHANGED` (SKILL.md → Writer); it becomes a changed
document of this increment like the picked ones.

## What the writer reads

- **The foundation and the domain model — whole.** They hold the shared names (ports, errors, types, rule ids)
  every document cites, so a name is checked against its one home.
- **Scenarios — whole only for the areas the change reaches:**
  1. the areas whose SRS groups the SRS changelog names since the version the documents' `sources:` pin;
  2. the areas foundation §2 says take a type, a port or a use case from one of those.
- **Every other area's scenarios — the index only**: the index table, or with four use cases or fewer the headings
  `### <UseCaseName> — <path>` (`grep '^### '`); enough to keep a new name unique, not whole.
- **Diagrams** — the `.d2` / `.puml` of the documents being edited.

Why: a ten-area system made every one-use-case increment re-read thousands of lines of scenarios no row picks, and
the writer's judgement belongs on the touched area. A name that collides, or a cited type whose shape the change
alters, pulls its area in: read it whole and name it in the report.

## What changes in each document

- **Steps 2 and 2b are already answered** — read them from foundation
  §1 «Ключевые решения». Do not re-propose either. Promote the level
  only when this feature is itself a Full trigger; then the foundation
  edits the «Уровень» row and the report names the promotion. An
  older foundation whose «Уровень» is Framework-first is raised to
  Modest by the first increment that opens it, trigger or not — unless
  the user skipped the change `arch-level-modest` (its id in
  `documentation/.dev-pipeline.json`): then only this feature's area is
  built as Modest. A
  promotion reaches the domain model and every scenarios document
  (input and output types, query ports per audience), so it runs all
  modes, and the user hears of it: → The level went up.
- **The invariant table grows, it does not get rewritten.** New rows for
  the new rules; an existing row changes only when the feature genuinely
  changes that rule. Name the reason in the report; the commit's
  changelog row carries it.
- **A scenarios document gains or changes only the touched use cases.**
  Other use cases of the area keep their text verbatim. A scenario that
  cites a changed rule id is re-read; it changes only if its steps or
  errors change.
- **Re-read the sections the feature touches even when they look
  unaffected** — an entity gaining a state, a port gaining a method, a
  query whose audience now sees a new field. Record what you confirmed
  unchanged in the report.
- **When code already exists, the code is the source for signatures.**
  Copy an entity's or a port's signature from the file the documents
  name, not from the old document; a line that disagrees with the code
  is corrected to the code (unless this feature changes it) and listed
  in the report. Otherwise the document turns into a second, stale
  contract the next agent trusts.
- **Only affected sections appear in the diff.** No re-wording, no
  re-ordering, no renumbered assumptions.
- **Every version is still the whole document.** The changelog carries
  the diff; the body carries the portrait. A section that did not change
  keeps its previous text verbatim — it is never replaced by a pointer.
  Banned in the body: "как в 1.1.0", "без изменений", "см. историю git",
  "описано выше", an empty section under a live heading. A reader who
  opens only this version must be able to name everything the document
  owns without opening an older one.
- **Name a downstream verdict per consumer in the report** — the other
  two architecture documents, DB schema, OpenAPI, plan, scaffold: must
  change, or unaffected with the reason. Give each changed name the
  change type it implies — `ломает` (a port, method, named error, rule or
  field others cite removed, renamed, or changed in meaning or shape),
  `добавляет` (a new one), `уточняет` (same meaning, new wording) — so the
  stamp can type its rows. Do not write either into the changelog; the
  commit copies them. Name `repo-scaffold` when foundation
  §5 gained a folder or §1 Стек changed; it adds folders and lint rules
  to the live repo in its increment mode.
- **Rebuild the diagrams of the document you changed.** Foundation: the
  D2 views in `diagrams/` and their embeds from §1 / §2 / §4 / §5 (a
  second area adds `modules.*` and its embed in §2), unless this
  increment is applying a newer diagram (then apply first, then
  rebuild). Scenarios: the
  sequence diagram of every key scenario whose steps changed; a scenario
  that became key gains `scenarios/<area>/diagrams/<use-case-kebab>.puml`
  / `.svg` and its «Последовательность» row, one that stopped being key
  loses its `diagrams/<use-case-kebab>.*` and the row (an emptied
  `diagrams/` folder goes too). See `architecture-diagram.md`.

## The level went up

The user is not asked: the design follows the task. The session tells it at
the close, in the words of the product — no level names, no «порты», «DTO»:

```text
Программа выросла, и я усложняю её внутреннее устройство.

- Зачем: <что появилось — «данными брони теперь пользуется система партнёра, которую мы не обновляем»>.
- Что меняется внутри: <«то, что видит партнёр, отделяется от наших таблиц: наши правки не сломают его систему»>.
- Что остаётся: экраны и правила работают как раньше<; кроме: …>.
- В план добавится: <«переделка двух готовых частей — броней и оплат»>.
```

An older Framework-first project has not grown, so the first line and «Зачем» are others: «Программа была
устроена упрощённо; перевожу её на обычное устройство», «чтобы её можно было
развивать без переделки: правила, база и экраны станут отдельными частями».

Built code that now disagrees with the documents goes to `plan` as units of
this version, each area landing green alone.
