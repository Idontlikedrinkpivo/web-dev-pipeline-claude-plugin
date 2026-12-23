# Containers

**Draw** always, for a single process too: then the frame holds the application and its store. It answers what the product consists of when it runs, and
how the parts talk.

**Source:** architecture §1 — «Стек» for the applications, «Хранилища», «Внешние системы», «Акторы», «API».

**Example:** `assets/examples/containers.svg`.

## What to show

- Everything that runs or stores separately: frontend, backend, a worker, a scheduler, a database, Redis, a file store.
  A library, a module or a layer is not a container.
- Type — «Контейнер · <технология>» or «База данных · <СУБД>», name — as in the document, description — what it is responsible for.
- The frame of the product around them. Outside it — people and external systems with the names of the context diagram.
- A link says what is asked for; the protocol joins it when the document names it and it helps: «Отправляет запросы по API».
- A person is joined to what they open, usually the frontend. An external system is joined to the part that calls it, not
  to the frame.

Not shown: ports, addresses, replicas, start order. They are on the infrastructure diagram.

## Layout

- The path of a request runs left to right in the upper row: person, frontend, backend, external system.
- Stores and workers stand in the lower row: a store under the part that uses it most.
- Two parts reach one store from two sides, so that their lines do not meet.
- A link between parts that are not neighbours runs in the gap between the rows.
