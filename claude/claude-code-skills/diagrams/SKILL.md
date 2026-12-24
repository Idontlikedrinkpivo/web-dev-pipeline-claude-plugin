---
name: diagrams
description: >-
  Draws the diagrams of the project's documents as SVG, in one style: business process (BPMN), Use Case, states, context,
  containers, modules, database, sequence, infrastructure. Use for «нарисуй схему», «нарисуй процесс согласования»,
  «перерисуй диаграмму», «покажи схему базы». Screens: ui-design.
---

# Diagrams

A diagram shows what a document already says. The document is the source: a name, a link or a status that is not in it
does not appear on the picture, and a wish to change the picture is a change of the document or of the layout, said in
the chat. Nobody edits the drawing by hand.

In the business requirements and the SRS the picture comes first: it is drawn from a short outline, the user agrees on it, and the document is
written by it — `references/picture-first.md`. Once the document exists, it is the source there too.

There are nine kinds. All look alike, because every drawing follows `references/style.md`; what goes into a kind is on its own page.
`diagram-artist` draws, a program checks, a person looks at the result in the chat. Nothing has to be installed for any
of it.

## Which diagrams a document has

A diagram has one place; other documents link to it. The file lies in `diagrams/` beside its document.

| Document | Diagram | Drawn when | File | Page |
|---|---|---|---|---|
| Business requirements | Use Case of the whole product | it says who can do what: two roles, or three actions | `use-cases.svg` | `references/use-case.md` → The whole product |
| Business requirements | business process (BPMN) | work passes from one role to another | `process-<process>.svg` | `references/bpmn.md` |
| SRS §6 | Use Case | there are use cases: one per role and per external system that starts them; over 12 use cases of a role — split by topic | `use-cases-<role>.svg` | `references/use-case.md` |
| SRS §5 | states | an object has statuses with transitions | `states-<object>.svg` | `references/states.md` |
| Architecture §1 | context | always | `context.svg` | `references/context.md` |
| Architecture §1 | containers | always, a single process too | `containers.svg` | `references/containers.md` |
| Architecture §2 | modules (components) | two modules or more; one — the sentence «Одна область; схемы модулей нет.» | `modules.svg` | `references/components.md` |
| Scenarios of an area | sequence | a key scenario only | `<scenario>.steps`, `<scenario>.svg` | `references/sequence.md` |
| Database schema | database (ER) | always | `er.layout.json`, `er.svg` | `references/er.md` |
| Deployment, «Сеть и проверки» | infrastructure | always, when the document exists | `infrastructure.svg` | `references/infrastructure.md` |

- **No business requirements**, and work still passes between roles: the process stands at the start of SRS §6, in the
  SRS's `diagrams/`.
- **An SRS split into files:** Use Case and states stand in `srs.md`, not in the area files.
- **No diagrams** in OpenAPI, screen specs, test cases, the project map, the domain model, the operations document, the
  implementation plan: its units table already names what depends on what.
- `<process>`, `<role>`, `<object>`, `<scenario>` in file names are English kebab-case (`use-cases-resident.svg`); the
  text on the picture is in the document's language.

## Who draws what

| Diagram | The model decides | The program does |
|---|---|---|
| process, Use Case, states, context, containers, modules, infrastructure | the whole picture: writes the SVG | checks it: `scripts/check_diagram.py` |
| database | which table stands in which column | takes tables, fields, keys and links from the document and draws: `scripts/er.py` |
| sequence | the list of steps | computes every coordinate and draws: `scripts/sequence.py` |

The split follows what each is good at. A model places ten cards well and loses count on a hundred fields; a program
never drops a field and cannot tell which card belongs in the middle.

## Dispatch

The session that owns the document sends one `diagram-artist` (`executor-catalog` → Dispatch contract) with the packet of
`references/artist-prompt.md`, never the document's writer: drawing has its own model and its own rules. All diagrams of
one document go in one packet, except sequences: past ten scenarios, one packet per area. The artist writes only
`diagrams/` and the embed lines, and does not commit.

When it returns:

1. Run the check yourself on every file it names; the report is its word, the exit code is a fact:
   `python3 "${CLAUDE_SKILL_DIR}/scripts/check_diagram.py" <files> --doc <the document>`. A document split into
   files is given as its folder: the names of one picture may lie in several of them.
2. Open each picture and compare it with the document: does every arrow lead where the document says? The program compares
   links only where the document holds them as a table (modules, use cases).
3. Something is wrong — send the same agent back with the file, the place and what the document says. Do not repair the
   SVG in the session: a second hand in the coordinates breaks what the first one lined up.
4. Commit the pictures with the document they show. The subject inside a stage is below; after the stage has closed, or
   outside any stage — `docs: схемы — <что нарисовано>`: under another subject «где я» would call the closed stage open.

A finding about the document itself (a status nobody can leave, a module nobody uses) comes back in the report as a
question. It goes to the document's owner; the picture shows the document as it is.

### Inside a stage

The order when nothing was agreed before the document: the database and the architecture always, the requirements in the cases
of `references/picture-first.md` → When. Requirements whose pictures were agreed first take part from step 2 on: the pictures exist, and the
step asks whether they still say what the document says.

1. The document is written and committed (`pipeline` → Commit each document); requirements have also been grilled, because
   the grill rewrites them.
2. Decide what to draw: the table above against the document and the files in `diagrams/`. Due and absent, or shown and
   changed — draw. Absent happens on an unchanged document too: it was written under an older plugin, or the stage
   stopped right here. No longer due (a scenario stopped being key, one module is left) — delete the files and their
   embed line yourself.
3. Dispatch, check, and commit the pictures, the embed lines and the site together:
   `docs: <document> — схемы, написан, этап не закрыт`. The last words matter: by them `where_am_i.py` tells a draft from
   a closed stage.
4. The review reads the document with its pictures.
5. An edit after that changed something a picture shows — send the artist again before the closing commit: at the close
   the user is shown the pictures, and an old one would mislead.
6. At the close show what the stage drew (`pipeline` → `references/parent-session.md` → The stage's diagrams).

Three documents go another way. Business requirements have no review: pictures agreed first go into the commit of the document, and
those the grill changed, or nobody agreed on before, into the commit of the gate's result. The deployment document has none either: its picture is drawn in `deploy-topology` Step 8, before the kit is
built. A document written from code (`upgrade-docs`) has no close: `upgrade-docs/references/as-is.md` → The diagrams
has its order and its commit.

## A diagram asked for in words

«Нарисуй процесс согласования», outside any stage:

1. Find the kind in the table above and the document that holds the facts.
2. The document states them — dispatch as above, then show the picture in the chat.
3. No document states them — say so in one sentence and offer to write them into the document first: a process goes to
   the business requirements, a status rule to the SRS (`pipeline` → `references/decision-changes.md`). The user wants
   just a picture — draw it from their words into a temporary folder and show it; `documentation/` stays as it was, so
   the diagram does not become a second source.
4. None of the nine kinds fits (a mind map, a chart) — say that the project's documents have no such diagram, and name
   the nearest kind.

Show a picture with the file tool of the app, with its kind and name as the caption; where no such tool exists, give the
link to the file.

## When a diagram is redrawn

- The document changed something the picture shows. `check_diagram.py` with `--doc` finds every name the document
  no longer has. A name that appeared it finds where the document lists them: modules, tables, use cases, actors,
  stores, external systems, containers of the deployment. A new status, step or container of the architecture, a
  changed link or condition only a reader finds.
- The user asks for another layout: the artist gets the existing file and the user's words, and moves what was asked.
- A new release alone changes nothing: a diagram carries no version.

For the database and sequences, rerunning the program on an unchanged document gives the same file byte for byte.
