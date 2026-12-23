# Routing (interactive only)

After the report, if any actionable finding remains (`gated_auto` or
`manual` at anchor `75` or `100`), ask one question, shown as `pipeline` →
`references/question-format.md` says.

In the chat, in Russian, say how many findings remain and what each option
does. A finding is one review comment. `gated_auto` means the reviewer
suggested a fix that still needs a yes. The reviewed document is not
changed. `open-questions.md` receives a finding only after the user
defers it. It is not where the question is shown.

- **A. Разобрать по одному.** Каждое замечание отдельно: применить, отложить или пропустить.
- **B. Применить рекомендованное.** Для каждого замечания берётся действие, которое ревьюер уже предложил.
- **C. Отложить все.** Замечания уходят в `open-questions.md` рядом с документом, сам документ не меняется.
- **D. Только отчёт.** Никаких правок; ревью считается пройденным, замечания остаются только в этом отчёте.

Recommend one in a sentence — by default **A**: the user sees every
finding and decides each; recommend B only when every finding is a small,
one-right-answer fix. One question, then stop. The user answers by sending a message. Do not open a question card.

Never skip the question silently.

If the only leftovers are FYI, skip this question.

## A — One by one

Severity order P0 → P3. One finding per message. The finding text is
the message. Then stop. The user answers by sending a message. Do not
open a question card. A file edit is not the text. «Запишу в файл,
чтобы текст был виден» is a failed turn. Do not put the current finding
into `open-questions.md` in order to show it. That file is updated only
after the user chooses Отложить.

```
**Замечание N из M. {title}**

Что не так: …полный текст замечания, не заголовок…
Что изменится, если применить: …
Что останется, если отложить: …

Рекомендация: A. Применить — одно предложение, почему.
```

M is the number of findings to route in this round, so the user sees how many are left. Open each finding with one plain sentence — what a person will see or what breaks — and a concrete example (an input and what comes out); the finding's ids and terms follow in brackets and stay, with what they mean for this fix (`pipeline` → `references/question-format.md`). End the message with «Ответьте сообщением: буква или свой текст.» Options:

- `A. Применить` — when that is the recommended action, append ` (рекомендую)`
- `B. Отложить`
- `C. Пропустить`

- **Apply** — on `test-cases`, add the finding to the writer's list instead
  of editing (`references/test-cases.md` → Apply goes to the writer).
  Otherwise edit the document with that finding's `suggested_fix`. No
  `suggested_fix` → treat as Defer. Leave `version`, `updated`, and the
  changelog untouched. An applied finding is not a new version. A fix
  that changes a decision an *upstream* document states — one whose stage
  already closed — goes into that document too, committed at once with no
  version change (`pipeline` → `references/decision-changes.md`); the
  reviewed document itself stays with its stage.
- **Defer** — append to `open-questions.md` in the reviewed document's
  folder (below). Do not edit the reviewed document.
- **Skip** — record, do not edit.

After the last finding, print a one-line completion (applied / deferred /
skipped counts). Then see "Re-review" below.

## B — Best judgment

Preview the planned action per finding (`Apply` / `Defer` / `Skip` from
`recommended_action`), one line each, then one question:

```text
**Вопрос 1 из 1. Применить рекомендованное?**

<the preview: «1. Применить — …», «2. Отложить — …»>

  A. Применить как в списке (рекомендую)
  B. Вернуться к выбору: по одному, отложить все или только отчёт

Ответьте сообщением: буква или свой текст.
```

On B, ask the A–D question again. On A, execute the preview. Then see
"Re-review" below.

## Re-review

When at least one fix was applied in this round, ask once more, one
question in the chat: `A. Проверить ещё раз` / `B. Закончить` — A
«(рекомендую)», because a fix can open a new gap. There is no limit on
rounds: they go on until one brings no finding the user has not decided —
the report then says «Новых замечаний нет — ревью пройдено» — or progress
stops (`pipeline` → `references/convergence.md`): a decided finding comes
back past synthesis, or a round raises only what earlier rounds raised;
then say so — a document that keeps producing new findings usually has its
problem upstream — and recommend B. A re-dispatches the same personas with
the accumulated decision primer. A round where every finding went to C or D
applied nothing and ends the review. The rounds are inside the gate,
not a pipeline transition; each opens with one line in the chat («Ревью,
круг 3: новых замечаний 2»).

## C — All to the parking lot

Preview the list and ask the same way («A. Отложить все как в списке
(рекомендую)», «B. Вернуться к выбору»). On A, Defer every remaining
actionable finding into `open-questions.md` beside the reviewed document.
No other edits. Do not touch the reviewed document.

## D — Report only

No edits. The gate closes with the findings waived (SKILL.md → Closing).

## Defer — append to `open-questions.md`

This is the only destination when the user parks a finding. The file
sits in the reviewed document's folder. The same path runs when they
say `отложи`, `потом`, or `в open questions` in chat after the report —
not only when they pick A–D. There is no shared
`documentation/open-questions.md`.

1. Read `doc-versioning` → **Открытые вопросы** if the file shape is not
   already in this session. Create `<document-folder>/open-questions.md`
   when this is the first question, with that section's stub. Two
   exceptions: a scenarios document parks into
   `documentation/architecture/open-questions.md`, shared by the three
   architecture documents, and a screen spec into
   `documentation/ui/open-questions.md`, beside the frames register.
2. Do **not** add a question to the reviewed document. It has no
   open-questions section. If an older heading is already in the body
   (`## Deferred / Open Questions`, `## Открытые вопросы`, SRS `## 9`,
   a plan `## 6`), leave it for the convention check;
   new items go only to the sibling file.
3. Append one row to the file's table (`Вопрос | Класс`). `Вопрос` is
   the finding's title, its section, and why it matters, with the source
   in brackets: `{title} — {section}: {why_it_matters} (ревью
   {reviewed-path}, YYYY-MM-DD, {severity})`. `Класс` is `Решить при: <этап>`
   when the user named the stage that settles it («уточним при API»); with
   no stage named, `Блокирует старт` for a P0 and `Отложено` for the rest.
   A P0 the user moved to a named stage keeps its weight in the source —
   `(ревью {reviewed-path}, YYYY-MM-DD, P0, перенос: {причина})`, the reason
   in their words, «причина не названа» when they gave none — so the stage
   that asks them sees what was put off. A P0 they named a stage for but
   forbade starting without is `Блокирует старт · решает: <этап>`
   (`pipeline` → `references/decision-changes.md` → Questions addressed to a
   stage). A deferred question nobody reads is a decision made by
   nobody; the named stage reads it (`pipeline` →
   `references/decision-changes.md` → Questions addressed to a stage; the
   old «Можно решить при архитектуре» is still read, never written).

Do not append `suggested_fix` or the evidence lines. `{why_it_matters}`
says what goes wrong if the question stays open. It does not say how to
close it. Parking means nobody has decided yet, and a recommendation written
into the parking lot reads later as if it had been agreed. If a row with
the same title and section for that path is already in the table, skip the
duplicate.
4. Tell the user the parking-lot path and that the reviewed document
   was not changed.
