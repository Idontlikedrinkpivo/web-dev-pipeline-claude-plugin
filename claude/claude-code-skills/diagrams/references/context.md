# Context

**Draw** always. It answers one question: who and what the product deals with.

**Source:** architecture §1 — «Акторы» and «Внешние системы»; the product's name from the document's title.

**Example:** `assets/examples/context.svg`.

## What to show

- The product as one blue block in the middle, type «Программная система», without an icon. Two to five things it does,
  each a short sentence, an empty line between them.
- Every actor and every external system of §1, each with one line about it.
- The user's own application (a browser extension, a messenger) — only when it is somebody else's program and people reach the product
  through it. Then the person is joined to it, not to the product.
- A link says what one gives the other or asks from it. Protocols belong to the containers.

Not shown: frontend, backend, database, queue — anything inside the product. The product's own store is not an external
system.

## Layout

- Three columns: people on the left, the product in the middle, as high as both sides together, external systems on the right.
- Links are straight horizontals into the product's side. A neighbour whose row has no pair on the other side still gets its own height.
- More than four on a side: the product grows in height, the cards stay the same size.
