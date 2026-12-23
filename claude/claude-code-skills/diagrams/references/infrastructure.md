# Infrastructure

**Draw** always when the deployment document exists. It is for the people who will run the product: what to start, what
is open to the outside, what each part must reach.

**Source:** the deployment document — «Контейнеры», «Сеть и проверки», «Внешние зависимости», «Порядок запуска».

**Example:** `assets/examples/infrastructure.svg`.

## What to show

- Every container of the table, the one-time ones too («Разовый запуск»), with the name from the table. The description says what it is there for or
  its readiness path.
- What stands around the kit on the customer's side: the browser, the outer proxy, the database, mail, file storage. Type — «У заказчика»,
  «База данных» or «Внешняя система», as the document describes it.
- The frame — the kit in the customer's cluster.
- A link carries the protocol and the port: «SQL, порт 5432». The arrow goes from the one who opens the connection.
- The main path, from the browser to the backend, in the class `lm`, labels bold and `#1856AF`.
- One sentence at the bottom, under a thin line: what is open to the outside.

The picture leaves with the kit (`release/<version>/diagrams/`) beside `DEPLOY.md`, so people outside the project see it:
nothing on it may be meant for the team alone.

Not shown: secret values, real addresses of the customer, the test stands, resources and probe timings.

## Layout

- The main path in one row, left to right: proxy, frontend, backend. The browser above the proxy.
- One-time jobs in the row above, over the part that waits for them.
- What the kit needs outside stands in the right column; lines to it leave the backend at different heights and turn in the
  gap between the frame and the column.
