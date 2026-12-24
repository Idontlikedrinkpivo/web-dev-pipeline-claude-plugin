# The picture first: agreed before the document is written

For the business requirements and the SRS. The user sees who does what as a picture, corrects it in words, and only then the
document is written. A wrong role costs a sentence on a picture and an afternoon in a finished document.

Contents: [When](#when) · [The outline](#the-outline) · [Draw and show](#draw-and-show) · [The answer](#the-answer) ·
[The document](#the-document) · [Coming back to it](#coming-back-to-it)

## When

| Stage | Pictures | Agreed |
|---|---|---|
| Business requirements | Use Case of the whole product; a business process for each piece of work that passes between roles | together with the scoping synthesis: one message, one «да» (`brainstorm` Phase 2.5) |
| SRS | Use Case per role, states of each object that has them; the process, when there are no business requirements | before the SRS is written (`srs-writer` step 3) |

**No agreement** — the document is written at once and its pictures are drawn after it (`diagrams` → Inside a stage):

- the change is small. Business requirements: a Lightweight scope, or no document at all. SRS: at most one use case is added,
  changed or dropped, and no status or transition changes;
- the pictures would stay as they are: neither a role, nor what it can do, nor a hand-over, nor a status changes. Nothing is
  asked and nothing is said about it;
- the document describes a system that already works (`MODE as-is`), or the edit carries a decision already taken (`MODE grill-reversal`);
- the user said to write at once («пиши сразу», «без схем»): it holds for this document; an outline that exists gets
  `Согласовано: не нужно`, and the document is written by it all the same;
- the work goes on without the user (`pipeline` → `references/unattended.md`).

Questions only at forks and stops change nothing here: this is a question about the product, not a transition.

## The outline

The artist draws from a text, and there is no document yet, so the agreed facts stand in one short file:
`.pipeline-work/outline/<brd | srs>.md` in the project's root. Before the first file goes there, make the folder invisible to git:
`mkdir -p .pipeline-work/outline && [ -e .pipeline-work/.gitignore ] || echo '*' > .pipeline-work/.gitignore`.

It holds only what the pictures show, in tables and headings the check reads in the document too. In the SRS the use cases keep this shape,
and the statuses and transitions go into §5:

````markdown
# <Продукт> — набросок: <бизнес-требования | SRS>

Версия: <x.y.z открытой итерации | —>
Согласовано: нет

## Кто что может                          ← business requirements

| Кто | Что может |
|---|---|
| Резидент | Найти свободную переговорную; Забронировать переговорную |

## <Название процесса>                    ← business requirements: the flow in sentences

## Сценарии                               ← SRS

### UC-1. Забронировать переговорную

| | |
|---|---|
| **Кто** | Резидент (A-1) |

## Состояния: бронь                       ← SRS

| Из | В | Что вызывает |
|---|---|---|
| — | Ждёт оплаты | Резидент забронировал |
| Ждёт оплаты | Подтверждена | Оплата прошла |
````

- **Who writes it.** Business requirements — the session, from the dialogue. SRS — `srs-author` in `MODE outline`: it settles the use
  cases anyway, and the same agent writes the SRS afterwards. What the user then changes the session writes into either outline itself: a new use
  case takes the next number.
- On an increment of the SRS the outline has only what is new, changed or dropped (`### UC-5. <Название> (снят)`); the artist
  reads the current SRS beside it. An object whose statuses change has its whole table. The business requirements' table is always whole.
- What the dialogue left open does not go onto the picture. Ask it first, or leave it in the open questions.

## Draw and show

1. Tell the user in one line that the pictures come first: «Сначала нарисую схему, посмотрите её, и потом запишу <документ>. Это несколько минут.»
2. Dispatch one `diagram-artist` with all pictures (`diagrams` → Dispatch). `DOCUMENT` is the outline — on an increment of the SRS
   the current SRS and then the outline, whose words win. `EMBED: none`. A picture that exists gets its `REDRAW` line, the others are new. The files are the final ones, in `diagrams/` beside the future document;
   they stay uncommitted until the document is.
3. Check and look yourself, as `diagrams` → Dispatch says, with the same `--doc`, the outline last. A question the artist returns is a gap in what was settled. It goes under
   the picture («Это я решил сам», below) with what is drawn now: on the picture the user sees what the question is about.
4. An existing picture was redrawn — mark what changed:
   `python3 "${CLAUDE_SKILL_DIR}/../diagrams/scripts/changed.py" <the picture> --out <scratch folder>/<name>.svg`. It compares the picture with
   the last commit, writes a copy with the new and changed parts framed in orange, and prints what is gone. Show the copy in place of the picture; the
   file in the project stays clean, because in the next version nothing on it is new. No copy — something was only removed, or the
   picture is new: show the picture itself, and say in words what is gone.
5. Show the pictures in the chat before the text — all of them the first time, after a remark only the redrawn ones — by `diagrams` → A diagram asked for in words, the last paragraph. Then one message: what to look
   at, what changed since the last version, and the question.

The question of the SRS (the business requirements have their own text, `brainstorm` → `references/synthesis-summary.md`, Path B template):

```text
Схемы выше показывают, что войдёт в требования:

- **<Роль>** — <что может, коротко>.
- **<Объект>** — <путь по статусам одной фразой>.

[Новое и изменённое обведено оранжевым. Убрано: <что>.]

[Это я решил сам, проверьте отдельно:
- <что додумано и почему>]

Проверьте три вещи: все ли роли есть, всё ли они могут, что нужно, и нет ли лишнего.

Если всё верно, напишите «да» — запишу требования. Если нет — напишите словами, что поменять.
```

Leave a line out when it has nothing to say: no states — no line about them. «Это я решил сам» holds what the source does not say and the
outline or the picture had to settle — the writer's `CONCERNS` and the artist's `QUESTIONS`: names of statuses, a transition read between
the lines, how far back a returned request goes. A plain «да» settles these lines too; one the user puts off becomes an open question. In the business
requirements the same lines go into «Проверьте отдельно» of the synthesis.

## The answer

- **«Да»** — write the date into the outline, `Согласовано: YYYY-MM-DD`, and go on to the document.
- **A change of substance** (a role, an action, a transition) — into the outline first, then the same artist is sent back
  (`SendMessage`) with `MODE redraw`, and the new picture is shown with the same question. As many rounds as the user has remarks. A change that contradicts
  something settled earlier: name both and ask which holds.
- **A change of layout** («админа вниз») — only the artist; the outline stays.
- **A detail no picture shows** («бронь не дольше трёх часов») — a line under `## Для документа` at the outline's end, so that it outlives the chat; say so in one
  line, and ask again only if the pictures are still unanswered.
- **«Пиши сразу»** — `Согласовано: не нужно`, and go on.
- **Stop** — leave the files as they are and say that the pictures are drawn and wait for the answer. «Где я» names them. The outline lives on this
  computer only: on another one the stage starts from the pictures again.

## The document

The document is written from the outline and everything else that was settled. From then on the document is the source, and the
picture shows it.

1. The writer takes every name of the outline letter for letter: roles, actions, use cases with their numbers, statuses. It adds
   what no picture shows — flows, errors, limits — and puts the embed lines in (`references/artist-prompt.md` → Embed lines).
2. Commit the document and its pictures at once (`pipeline` → Commit each document).
3. Run `check_diagram.py` on them with `--doc <the document>`, and read the writer's `CONCERNS`. A difference means the document left the agreed picture:
   - by accident — the writer corrects the document: the same agent, `SendMessage` with the lines the check printed;
   - for a reason it names — tell the user what differs and why, and ask which holds. Neither side is changed silently. The document holds —
     the picture is redrawn; in a first SRS the numbers after a dropped use case close up, in the document and on the pictures.
   What was corrected goes into a commit of its own with the same subject. Then delete the outline: from here on nothing needs it.
4. After the grill compare again (`diagrams` → Inside a stage, step 2). It changed something a picture shows — the picture is redrawn, and before it is
   committed `changed.py` makes the marked copy. The user sees it once, at the stage's close, where the copy stands in place of
   the clean one («после допроса: …»), without a question: they have just decided it.

## Coming back to it

An outline found at the start of the stage is work that was stopped: it is deleted as soon as the document is written, so one that exists is
still needed. Only one with the `Версия` of a closed iteration is left over — delete it.

- `Согласовано: <date>` or `не нужно` — write the document, do not ask again.
- `Согласовано: нет` — look which pictures it has: `git status --short <the diagrams folder>` lists the new and redrawn ones. All there — check them, show and
  ask; one is missing — draw it first.

The user drops the stage — delete the outline and the new pictures, and bring a redrawn one back with `git checkout -- <file>`.
