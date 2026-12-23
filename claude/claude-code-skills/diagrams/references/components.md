# Modules (components)

**Draw** when architecture §2 has two modules or more. It opens one container, usually the backend, and answers which module
does what and which one leans on which.

**Source:** the table of architecture §2. «Область» gives the modules, «Берёт у других областей» — the links, all of them and
no others. What a module does comes from its requirement groups and its scenarios.

**Example:** `assets/examples/modules.svg`.

## What to show

- A card per module: type «Компонент · <область>», name — in the document's language, by the group of requirements
  («Бронирование»), description — one or two duties. The id of the element is the module's name from the table:
  `data-node="bookings" data-doc="bookings"`.
- The arrow goes from the module that takes to the module it takes from. `bookings` takes `Room` from `rooms` — the arrow
  is `bookings → rooms`, the label «Проверяет переговорную».
- A label says what is taken in the document's language: «Берёт смету», not «Берёт Estimate». The reader of the picture
  does not know the types.
- The opened container is the frame, named «backend · Контейнер».
- Neighbours outside the frame, named as on the containers diagram: the frontend, the store, external systems. An external system is joined to the
  module that calls it. The frontend and the store are joined to the frame, once: ten lines to a database say no more than one.

Not shown: classes, ports, layers, tables, folders.

## Layout

- Count the links of each module. The one with the most goes to the centre of the frame, those joined to it — around it, so
  that most links are one straight line between neighbours.
- Two or three columns of 360–400 × 228 cards, 180–220 between columns, 120–130 between rows. An empty cell is better than a
  line around a card.
- An arrow of the whole container meets the frame where no card stands behind the point — in the gap between two rows.
  Level with a card it reads as that card's link.
- A module beside the external system it calls stands at that edge of the frame.
- Links to a module two cells away run in the gaps between rows and enter from above or below.
- A shared module that everyone takes from stands in the middle of the bottom row; lines into it may share a trunk.
