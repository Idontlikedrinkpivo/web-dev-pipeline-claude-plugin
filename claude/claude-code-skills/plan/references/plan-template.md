# The plan document

Read at writer Step 7, before settling: the file `doc-typist` renders from the
settlement, and the pins it carries. The unit block itself is
`writer.md` → Step 4.

## Pins

Pin what the plan was built from as `path@<version>`, the version already
written in each source file. Do not mint a version to make the pin current:

```yaml
sources:
  - documentation/architecture/architecture.md@1.1.0
  - documentation/architecture/domain.md@1.3.0
  - documentation/architecture/scenarios/invoices/01-invoices.md@1.3.0
  - documentation/requirements/srs/srs.md@1.3.0
  - documentation/api/openapi.yaml@1.3.0
  - documentation/db/schema.md@1.2.0
```

Pin the OpenAPI root and the schema whenever they exist: a plan built on
an operation or a column that later changed is otherwise never seen to be
stale.

## Template

```markdown
---
name: implementation plan <version>
date: YYYY-MM-DD
sources:
  - documentation/architecture/architecture.md@<version>
  - documentation/architecture/domain.md@<version>
  - documentation/architecture/scenarios/<area>/<group>.md@<version>   # one per SRS group in scope
  - documentation/ui/screen-specs/S-1-<screen>.md@<version>           # one per screen in scope
  - documentation/requirements/srs/srs.md@<version>
  - documentation/api/openapi.yaml@<version>                          # when it exists
  - documentation/db/schema.md@<version>                              # when it exists
routing: executor-catalog
---

# План реализации: <version>

## 1. Кратко
Version · level · reason (Step 1) · the changes, when several · architecture
level and budget · stack · the unit spine this produced · what the scaffold
already provides · on an increment with gaps the operations stage left, the line
«Пробелы эксплуатации: взято — …; отложено — …: <причина>» (`modes.md`) · with API operations this version
leaves unbuilt, the line «Отложенные операции: `deleteOrder` — <причина>; `exportOrders` — <причина>» (each by its
`operationId`; none — no line) · when LESSONS was filled, the line
«Уроки прошлых версий: учтены — У-2 (U3), Н-1 (U5); не про эту версию — У-1».

### Общие правила
Only when a rule spans units (`writer.md` → Step 2 → Rules that span units); otherwise no subsection.
| Правило | Где записано | Операции и места | Владелец | Соблюдают |
|---|---|---|---|---|

## 2. Карта юнитов
| U | Юнит | Сложность | Исполнитель | Вложенный | Зависит от | Параллельно |
|---|---|---|---|---|---|---|

Then, when useful, a D2 dependency graph of the same table at the
packet's DIAGRAM PATH (`diagrams/deps.d2` plus the rendered `.svg`).

## 3. Юниты
One `### U<n>.` block per unit, per Step 4.

## 4. Волны
Which units may run together, derived from «Зависит от» + «Параллельно». A wave
is a claim about contention, so name the contention that keeps units apart.
For each wave, also name which use case (UC id) first runs end-to-end after
it, or `—`. Independent chains of five or more units are streams (`writer.md` →
Step 3):

| Поток | Юниты | Своё (БД, стенд, бакет) | Часов по грейдам |
|---|---|---|---|

then one line: «Критический путь: <units> — <N> ч; последовательно <M> ч».
No stream — no table.

## 5. Критерии готовности
The plan-wide gate: lint contracts from the foundation §6 pass, the end-to-end path
runs, every quoted invariant row has a test, every AC is covered.
When the backend has the contract test, the command that fails on an operation nobody built. `CONTRACT_PENDING` holds the operations of
§1's line «Отложенные операции» by `operationId`, separated by spaces; no such line — the empty value, never no
variable: without it the test only lists them. The test reads the whole contract, so on an increment run the command
once with the empty value before the plan is settled: every operation it names is in a unit of this plan or in §1's
line, one an earlier version left included. A test file without `CONTRACT_PENDING` in it is an old one and stays green
whatever is missing: the plugin change `contract-pending` is then this plan's first unit. Of the three, the backend's
own, from its folder:
- `CONTRACT_PENDING="deleteOrder exportOrders" npx vitest run tests/contract/openapi.contract.test.ts` (Fastify)
- `CONTRACT_PENDING="deleteOrder exportOrders" uv run pytest tests/contract/test_openapi_contract.py` (FastAPI; with Poetry — `poetry run`)
- `CONTRACT_PENDING="deleteOrder exportOrders" go test -count=1 -run TestContractOperationsNotServedYet ./internal/bootstrap` (Go)
```
