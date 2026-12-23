# Assignable implementer names

The plan writer loads **this file only** when it names a unit's
`Исполнитель` or `Вложенный`. It does not load the rest of
`executor-catalog`. The session that dispatches the writer loads the
`plan-writer` rows separately. `plan-review` uses this list for the
executor-validity lens.

## Implementer

Copy one of these names into a unit's `Исполнитель`. Nothing else is legal there
— not a review row, not a plan-review row, not a plan-writer row, not a
doc-review row, not a design-writer row, not `code-explorer`, not a
model slug.

| Name | When |
|---|---|
| `mechanical-worker` | Grade 0: rename, move, config, apply a settled shape to N sites; the manifest `version` bump unit |
| `impl-lite` | Low: transcribe a fully specified artifact against a local pattern |
| `impl-medium` | Mid: close local decisions, then prove them |
| `impl-hard` | High: design the missing part inside given boundaries |
| `impl-ui` | Frontend whose `Документы` cite a screen spec and a Figma `nodeId`: the screen and its states, or a component whose shape comes from that frame; or the theme unit after a restyle or System, whose `Документы` cite the `🎨 Tokens` `nodeId`. Any grade |
| `родительская сессия` | Files under `.claude/` and nothing else, any grade: not an agent — the parent session writes the unit itself (`plan` → `references/writer.md` → Step 6) |

The grade's row and `impl-ui` do not combine. A unit that cites a frame or
the `🎨 Tokens` page is `impl-ui` even when the cascade says 0 or Low. A unit
that cites neither never takes `impl-ui`. Drawing or editing the Figma file is `figma-sonnet` or
`figma-opus`, and those names are not legal in a plan.

`impl-critical` is **not** an Implementer. `work` may escalate to it after a
High unit returns `BLOCKED` or `HARDER_THAN_EXPECTED`, or its review gives a signal. A plan that writes it
is invalid. An `impl-ui` unit does not escalate onto it.

## Nested

`Вложенный` is either `—` or `mechanical-worker`. No other name. Nested never
raises capability. An `impl-ui` unit does not nest: `Вложенный` is `—`.

## Not assignable as Implementer or Nested

These names exist in the catalog for other dispatchers. Writing any of them
into a plan unit is a P0 for `plan-review`:

`impl-critical` · `review-medium` · `review-hard` · `review-full-plan` ·
`plan-review-medium` · `plan-review-hard` ·
`doc-review-low` · `doc-review-medium` · `doc-review-hard` ·
`docs-consistency-checker` · `ui-test-writer` · `ui-test-runner` · `screen-writer` ·
`figma-opus` · `figma-sonnet` · `design-lite` ·
`design-medium` · `design-hard` · `srs-author` · `doc-typist` · `diagram-artist` ·
`plan-lite` · `plan-medium` · `plan-hard` · `code-explorer` ·
`security-auditor` · `code-auditor` · `session-reviewer` · `handover-checker`

Slugs (`sonnet`, `gpt-*`, …) are never plan fields.
