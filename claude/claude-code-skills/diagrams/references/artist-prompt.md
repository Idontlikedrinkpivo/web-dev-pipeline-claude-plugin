# The packet for `diagram-artist`

Fill every line; the agent sees nothing else of the conversation. Paths are absolute.

```text
SKILLS ROOT: <the folder that holds this plugin's skills>
SKILL: diagrams/references/style.md; <the page of each kind in DRAW, from the table in SKILL.md>; the example and the files they name; nothing else of the skill
PROJECT: <the product's name, as the document's title has it>
PROJECT ROOT: <path>
DOCUMENT: <path; a split document — its folder, and in it every part to read; before the document exists — the agreed
          outline (picture-first.md); several paths — the later one wins where they differ>
DRAW:
- <kind> → <path of the file>[: only <role | object | process>]
MODE: new | redraw
REDRAW: <file> — <what changed in the document, or the user's words>      (MODE redraw: a line per picture that exists;
          one in DRAW without a line is new)
EMBED: <document> → <section>: <the embed line>      (a line per picture; none — the line is already there, or the
          document is not written yet)
SCRATCH: <an empty temporary folder, for the PNG>

RULES
- Read the document, then the style page and the pages of the kinds you draw, then the example each page names.
- Write only the files of DRAW and the lines of EMBED. Do not touch the document's text; do not commit.
- Every name comes from the document, letter for letter.
- Finish a picture before starting the next: write, check, look, correct.

REPORT (your last message, under 2,000 characters)
STATUS: DONE | BLOCKED
FILES: <file> — ошибок 0, предупреждений <n>, картинку смотрел: да | нет (<why>)
EMBEDS: <document>: <section>
QUESTIONS: <what the document leaves unsaid or contradicts, with the place> | нет
NOTES: <what a rule asks to report: a picture wider than 2600, a scenario too long> | нет
```

`BLOCKED` is for a document without the section a picture is drawn from. An outline (`picture-first.md`) has its own sections: use cases under
«Сценарии», statuses in a table under «Состояния», the roles in «Кто что может». A gap inside the section (a status without a way
out) is not: draw what is stated and put the gap under QUESTIONS.

## Embed lines

| Kind | Line | Where |
|---|---|---|
| process | `![Бизнес-процесс: <название>](diagrams/process-<process>.svg)` | under the heading of the flow it shows |
| Use Case of the whole product | `![Варианты использования](diagrams/use-cases.svg)` | business requirements, under the table «Кто · Что может» |
| Use Case | `![Варианты использования: <роль>](diagrams/use-cases-<role>.svg)` | first thing in SRS §6, in the order of the roles in the document |
| states | `![Состояния: <объект>](diagrams/states-<object>.svg)` | SRS §5, under the table of rules, or of transitions when the object has one |
| context, containers | `![Контекст](diagrams/context.svg)`, `![Контейнеры](diagrams/containers.svg)` | first thing in architecture §1, in this order |
| modules | `![Модули](diagrams/modules.svg)` | architecture §2, under the table |
| sequence | `[<scenario>](diagrams/<scenario>.svg)` | the scenario's row «Последовательность» |
| database | `![Схема базы](diagrams/er.svg)`; a group — `![Схема базы: <группа>](diagrams/er-<group>.svg)` | the section «ER», under the DBML |
| infrastructure | `![Инфраструктура](diagrams/infrastructure.svg)` | first thing in «Сеть и проверки» |
