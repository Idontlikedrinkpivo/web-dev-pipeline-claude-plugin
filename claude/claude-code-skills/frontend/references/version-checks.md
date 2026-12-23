# Frontend — version-sensitive points

Facts that change between releases. Each point is a question for the installed version (read it from the
lockfile); an answer written beside a point is a dated hint, so confirm it against that version before relying on it.
`work` asks once per run (`work/references/context7.md`); elsewhere, Context7 or a quick probe in the project.

- **Rendering and data fetching** — where data loads (server, client, both), what is cached, for how long, and how
  to invalidate after a mutation.
- **Router APIs** — file conventions, params, navigation calls, loading/error boundaries, redirects.
- **Forms and validation** — how the form library binds a schema, and whether the schema library's installed major
  is the one its resolver supports.
- **OpenAPI client generator** — config file name and keys, output path, client flavour, how errors and non-2xx
  statuses are typed.
- **React major** — whether the installed React takes `ref` as an ordinary prop (no `forwardRef`) and renders
  `<Context>` as its own provider (both from React 19).
- **UI kit defaults** — whether the installed shadcn/ui version's stock theme passes contrast: its light
  `destructive` variant and its neutral `outline` and input borders against their backgrounds (4.5:1 for text, 3:1
  for boundaries; earlier versions fell below it). A failing pair is fixed in the project's theme (`SKILL.md` →
  Accessibility baseline).
- **Focus in Windows high contrast** — whether the installed kit's components hide the outline (`outline-none`) and
  draw focus with a ring alone: a ring is a `box-shadow`, which forced colours remove, so focus vanishes there. If so,
  the project's theme gives them an outline that only forced colours show (Tailwind v4: `outline-hidden` instead of
  `outline-none`, or `forced-colors:outline`) — `web-design-guidelines` → Focus.
- **Collapsed content found by search** — whether the installed kit's accordion and collapsible can keep closed
  content as `hidden="until-found"` (a prop of the primitive, if any), and take the browser's own opening
  (`beforematch`) into its open state; if not, the rule in `web-design-guidelines` →
  Long content is not applied, and the report says so.
- **Build target** — how the installed bundler takes the versions of the browsers row (Browser support in `SKILL.md`):
  Vite — `build.target`, a list (`['chrome125', 'edge125', 'firefox127', 'safari17.5', 'ios17.5']`); its default
  `baseline-widely-available` is fixed to a date in each major (Vite 7 — `2025-05-01`, from Chrome 107; Vite 8 — `2026-01-01`,
  from Chrome 111). Next.js — `browserslist` in `package.json`, a list too (`chrome >= 125`), and its default when there
  is none. The versions of Baseline on a date, when the architecture does not name them: the browserslist query
  `baseline widely available on YYYY-MM-DD` (browserslist 4.26 or newer).

Of the two profile sections below, ask only the one the architecture's §1 «Стек» names (`SKILL.md` → Pick the stack
profile).

## React major

Asked for any React project; `react/SKILL.md` names its lint rules by what they check, the ids live here.

A rule that any lint plugin here or in a profile below lacks at the installed version is neither invented nor silently
left out: take the installed version's rule that checks the same, and where there is none the reviewer checks it and
the report names it. No library is updated for the sake of a rule.

- `eslint-plugin-react-hooks`: its major and the rule ids of its `recommended` set (v7: `purity`, `refs`,
  `set-state-in-render`, `immutability`, `globals`, `set-state-in-effect`, `static-components`, `rules-of-hooks`,
  `exhaustive-deps`).
- `@eslint-react`: the ids of the index-key rule (`no-array-index-key`) and of the DOM rule against
  `dangerouslySetInnerHTML`, as the installed major names them.
- `eslint-plugin-testing-library`: that it loads with the installed ESLint major, and the config name for the React
  preset.
- Whether the installed React takes `ref` as an ordinary prop (no `forwardRef`) and renders `<Context>` as its own
  provider (both from React 19).
- Whether the React Compiler is on (its Babel or Vite plugin in the build config): if so, no hand memoization.

## Profile: Next.js (`nextjs.md`)

- Caching and revalidation defaults for `fetch` and route segments; refresh after a mutation.
- Route file conventions (loading, error, not-found), params typing, and
  navigation hooks in the installed major.
- Server Actions: form integration, returned errors, pending state hooks.
- Which env variables reach the browser; how rewrites/proxies to the API are configured.
- The generator's config and output; how its client runs on server and client.

## Profile: React + Vite (`react-vite.md`)

- TanStack Query: query-key and invalidation API, option names and defaults
  (stale time, retries) in the installed major.
- Router: data-router vs component-router API, lazy routes, error elements;
  which package the installed React Router major is imported from
  (`react-router-dom` was folded into `react-router` in a recent major) and
  the React version it requires.
- openapi-fetch / generator: CLI flags, output file, how non-2xx bodies and
  `response.status` are typed.
- Vite: which env variables reach client code and how they are typed; the
  test environment key in the Vitest config.
- React Hook Form resolver: support for the installed Zod major.
- eslint-plugin-jsx-a11y: that it loads with the installed ESLint major — it
  has lagged ESLint releases; if it does not, say so in the report rather
  than pinning ESLint back.
