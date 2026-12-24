# Use Case

Two pictures of one kind. In the SRS — one per role, with the numbers of the use cases: the page up to «The whole product». In
the business requirements — one for the whole product, before any number exists: [The whole product](#the-whole-product).

**Draw** always when the SRS has use cases: one picture per role that starts them, and one per external system that
does. Over 12 use cases of one role — split by the group of requirements: `use-cases-<role>-<group>.svg`.

**Source:** SRS §2 for roles, §6 and the area files for the use cases: `### UC-<n>. <Название>` and its row «Кто». A role gets
exactly the use cases where it stands in «Кто». A deprecated one is not drawn.

**Example:** `assets/examples/use-cases-resident.svg`.

## What to show

| Element | How | Type |
|---|---|---|
| The role | the UML figure outside the frame, its name under it, inside an invisible border | `actor`, id `A-<n>` |
| The product | a frame with a solid border, its name on the top edge | group |
| A use case | a blue oval 460 × 128: `UC-<n>` in 17, under it the name in 20 bold, one or two lines, exactly as in the SRS | `usecase`, id `UC-<n>` |
| A use case included in another | a white oval with a border `#A1BADF` and dark text | `usecase` |

- The role is joined to each of its use cases by a plain line without an arrow.
- «include» — a dashed arrow with an open head from the main use case to the included one, the word above it — only when
  a step of the main one names the other's id. «extend», generalisation and use cases of other roles are not drawn.
- Steps, errors and rules stay in the text.

## Layout

- The figure on the left, at half the height of the column of ovals. Ovals in one column, 150 between centres, in the
  order of their numbers.
- Links share a trunk: from the figure's hand to the trunk, along it, then into the oval's left point.
- Seven to twelve use cases take two columns. The lines to the second one go over the top of the first column, down
  between the columns and into the ovals from the left.
- An included use case stands to the right of the one that includes it.

## The whole product

`use-cases.svg` in the business requirements: who comes to the product and what for. The user agrees on it before the document
is written (`picture-first.md`), so it must be readable at one glance.

**Draw** when the document has the table «Кто · Что может» — three actions or more, or two roles.

**Source:** that table, and nothing else. An action is a verb and an object, as the table has it: «Отменить бронь». No numbers: they are born in the SRS.

**Example:** `assets/examples/use-cases.svg` — two roles, a shared action, an external system.

- Every role of the table stands outside the frame as a figure, `data-node="role-<n>"`; an external system that starts something — the
  same, with its name. People on the left; the second column of figures, on the right, only when three or more stand on the left.
- An action is one oval, `data-node="act-<n>"`, `data-type="usecase"`, `data-doc` — its words. The name alone, in 20 bold, centred: there is no
  number above it.
- An action of two roles is still one oval, with a line from each: that they share it is what the picture is for. It stands between their own ones.
- Roles go in the order of the table, their ovals beside them, so that lines do not cross.
- Up to fourteen ovals, in one or two columns. More means the table names steps instead of purposes («Ввести дату», «Выбрать комнату» →
  «Забронировать переговорную»): report it in QUESTIONS and draw what is there.
