# Use Case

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
