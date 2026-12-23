# Quality gates

The checks every project carries from its first commit, and that `work` runs after every unit and `ci-pipeline`
runs on every push. They exist because an agent writes code fast and drifts in predictable ways — functions that
grow past understanding, copied blocks, swallowed errors, pages that become monoliths, tests nobody type-checks.
A deterministic gate catches these at once and for free; a reviewer catches them late, if at all. Rules a machine
can check are gates, not prose in a prompt.

## The gates — every part of the repository (backend, frontend, each service)

| Gate | What it refuses | Why |
|---|---|---|
| Code linter | the rules below | the cheapest check; the agent sees the error and fixes it in the same unit |
| Types, tests included | a type error anywhere, test files too | tests that drift from the code stop telling what broke |
| Boundaries | an import across a layer, for the frontend too | the architecture's layers hold only while a machine checks them |
| Dead code | an unused file, export or dependency | leftovers of a rewrite hide the live path |
| Duplicates | duplication above the threshold | an agent copies sooner than it reuses; copies drift |
| Test hygiene | a committed `.only` / `.skip` / `todo`; a test reading a `.css` or source file | a skipped test is a silent hole; a test of the stylesheet breaks on harmless edits |
| Contract | an operation the backend serves that differs from `documentation/api/openapi.yaml` — method and path, `operationId`, statuses, request and success-response schemas | the route schemas (Zod, Pydantic) are a second copy of the contract; without a test they drift silently, and the screens and generated clients are built from the contract |
| Coverage | the full suite's line coverage below the threshold — the foundation §6 number, otherwise 80% | one total, checked by the tool itself; a number nobody checks is not a rule |
| Dependency audit | a high or critical vulnerability in a production dependency (development tools — a warning) | a known hole shipped with the release |

### Linter rules and thresholds

| Rule | Threshold | The message says how to fix |
|---|---|---|
| cyclomatic complexity per function | 15 | «вынеси ветки в именованные функции или в метод сущности» |
| function length | 80 lines in production code | «раздели на шаги; у компонента — данные в хук, вид отдельно» |
| file length | 500 lines in production code, 800 in a test file | «раздели по ответственности; тесты — по поведению, общее — в помощники» |
| nesting depth | 4 | «ранний выход вместо вложенного if» |
| parameters | 5 | «объект параметров» |
| empty `catch` / bare `except` / `except: pass` | forbidden | «запиши причину в лог или верни именованную ошибку» |
| a promise nobody awaits | forbidden | «await или явный void с причиной» |
| a `switch` over a union that misses a case | forbidden | «добавь ветку — новая ошибка или статус не должны уходить молча» |
| React hooks rules | on, for a React frontend | — |

The numbers are the defaults; foundation §6 may tighten them, never loosen them without a reason in a row.

### By stack

- **TypeScript (backend and frontend):** `tsconfig` with `strict`, `noUncheckedIndexedAccess`,
  `noImplicitOverride`, `noImplicitReturns`, `noFallthroughCasesInSwitch` and `verbatimModuleSyntax` (the
  `typescript` skill's machine checks; `erasableSyntaxOnly` too where Node runs the `.ts` files directly). ESLint
  10.7 or later, flat config, with `typescript-eslint` `recommended-type-checked`
  as the base (type-aware, `projectService`) plus `no-floating-promises`, `no-misused-promises`,
  `switch-exhaustiveness-check`, `only-throw-error`, `prefer-promise-reject-errors`, `no-unsafe-type-assertion`,
  `use-unknown-in-catch-callback-variable` (both outside `recommended-type-checked`), `no-non-null-assertion`,
  `return-await` (`in-try-catch`), `no-unnecessary-condition`; core `preserve-caught-error` with
  `requireCatchParameter: true` and `errorClassNames` listing the project's own error classes (by default it checks
  only the built-in `Error` types; a plain name assumes the options object is the constructor's second argument —
  `typescript` → «Every named error is its own type»). Whether the installed ESLint has `errorClassNames` is a version check (the plugin could not confirm the release that added it): run `npx eslint --print-config` on a file with the option set, and when it is unknown, keep `requireCatchParameter` alone and say so in the closing report.
  An existing repo that cannot leave an older ESLint configures the rule without the option, and the
  reviewer checks the cause on the project's own classes;
  `no-restricted-syntax` against an empty error subclass, an empty `catch` block and `TSEnumDeclaration`; on the frontend
  `no-restricted-syntax` against a regex literal in components and `no-restricted-imports` / `no-restricted-globals`
  keeping `fetch` and the API client inside the data layer; `@eslint-community/eslint-comments`
  (`require-description`, `no-unlimited-disable`) so a rule is never silenced without a reason; the rule set the
  `typescript` and `react` skills name; core `complexity`, `max-lines`, `max-lines-per-function`,
  `max-depth`, `max-params`, `no-empty`; core `no-console` over the backend's `src/` (it logs through the app's pino
  logger, so stdout carries only JSON lines — SKILL.md §5); `eslint-plugin-react-hooks` v7 with its `recommended` config on a React
  frontend (it carries the compiler rules: purity, refs, set-state-in-effect, static components), with
  `@eslint-react/eslint-plugin` for `@eslint-react/no-array-index-key`;
  `eslint-plugin-testing-library` and `@vitest/eslint-plugin` (focused and disabled tests, tests without an
  assertion) for the tests; a `tsconfig` for tests (or
  tests in the main one) so `typecheck` covers them; `dependency-cruiser` per part (its rules from the
  architecture's sketch; `application/` and `domain/` import no framework, ORM or validation package — `zod`
  included, `zod-skill`; the layer rules leave out the tests beside the code,
  `from.pathNot: "\\.(test|spec)\\.tsx?$"` — a domain test imports the test runner — and production code imports no test
  file: `clean-architecture-design/references/machine-checkable-boundaries.md` → TypeScript / JavaScript); `knip` per
  part; `jscpd` with `--threshold` (3 for production code, 8 for tests). The TypeScript major is a decision, not
  `latest`: pin the newest one `typescript-eslint` supports in its peer range
  (TypeScript 7 is not yet in it as of 2026-10), and record it in foundation §1 «Стек».
- **Python:** Ruff with `C901` (max-complexity 15), `PLR0912`, `PLR0913`, `PLR0915`, `E722`, `BLE001`, `S110`, `B`
  (including `B904`, `raise … from`), `TRY`, `ASYNC`, `RUF006`, `FAST`, `PT`, `DTZ`, `UP`, `T20` (no `print`:
  stdout carries only the JSON log lines — SKILL.md §5); `mypy --strict` with
  `enable_error_code = ["exhaustive-match"]` (outside `--strict`), or pyright `strict` (it has
  `reportMatchNotExhaustive`), over `src` and `tests/` — ty only beside them while it is in beta; `import-linter`;
  `vulture`; `jscpd`; pytest without committed `skip` marks except with a reason.
- **Contract test, both stacks:** one test file in the backend's suite, copied from the stack skill's template —
  `typescript-fastify/references/contract-test-template.ts` or `fastapi/references/contract-test-template.py`. It
  builds the app's own OpenAPI with no database, compares it with the contract per operation, and lists the contract
  operations not served yet without failing, so it is green on the scaffold and turns red only when a route differs.
  With `CONTRACT_PENDING` set, even to an empty value, an operation it does not name fails too: the plan's §5 runs it so
  (`plan/references/plan-template.md`). `make test` and CI leave the variable unset.
- **Coverage, both stacks:** the threshold lives once, in the tool's config — `coverage.thresholds` in the Vitest
  config, `fail_under` in `[tool.coverage.report]` — and applies only to a run with coverage on.
- **Go:** the gates come with the skeleton — `references/stack-go.md` → The gates.
- **Other stacks:** the linter the stack file names, configured to the same table.

## Tests that prove something

- **Property tests** — `fast-check` (TypeScript) or `hypothesis` (Python) installed from the start; the plan gives an
  invariant over many values a property scenario.
- **Mutation testing** — Stryker (TypeScript, incremental mode, the default sandbox — never `inPlace`) or `mutmut`
  (Python) installed; `work` runs it once, at the run's close, only where a mistake is silent — parsing outside data,
  important calculations, access rights, status transitions — and only on the lines the run changed
  (`work/references/health.md` → Mutation runs). Never a threshold in CI.

## A project that already has code — the ratchet

Turning every threshold into an error on an old codebase stops all work at once. Instead:

1. Measure once and write the offenders into the linter config as a named legacy list: the files over a threshold get
   that rule as a warning; every other file gets it as an error.
2. A file leaves the list when it is fixed; the list never grows — a new or changed file meets the full rules.
3. The duplicate threshold starts at today's figure and only goes down.
4. Type errors in tests are fixed, not listed — they are real defects.
5. Tightening is silent, loosening is loud. A file leaving the list, a threshold going down — just done. A threshold
   going up, a file added to the list, a rule switched off or a suppression without a reason is never a side effect
   of a unit: the unit's spec names it, or the review flags it. Each exception carries an owner and an expiry on its
   line — `ratchet: <who>, until <version or date>` — and an expired one is a finding of the next run's review.

## Where the gates run

- `lint` runs the linter, boundaries, dead code and duplicates; `typecheck` covers tests; `test` runs the suite —
  the same three commands in every part (`repo-scaffold`).
- `work` runs `lint` and `typecheck` after every unit, before the review; an error in the unit's files is a return.
- `ci-pipeline` runs the three commands for every part; a part without one of them is a stop, not a pass. Its
  `test` step runs the full suite with coverage on (`vitest run --coverage`, `pytest --cov`), so the threshold
  fails the job; a unit's focused run in `work` is not measured. The contract test is part of `test` everywhere. The
  dependency audit runs in its advisory `security` job (production dependencies at high and critical fail that
  job, the rest warn) until the team makes it required.
- At a run's close `work` measures duplicates, the longest and most complex functions and files against the run's
  base, and a simplifier pass removes what grew without changing behaviour (`work/references/health.md`).
