# Embedded copy: what changed against the original

- **Original:** UI UX Pro Max, https://github.com/nextlevelbuilder/ui-ux-pro-max-skill,
  folder `.claude/skills/ui-ux-pro-max`, version 2.13.0, commit `477bcb2`
  (3 October 2026).
- **Licence:** MIT, `LICENSE` in this folder (copied from the repository
  root). The changes below are distributed under the same licence.
- **Why the changes:** the copy is one part of a single rule set with
  `ux-patterns`. A rule that disagreed with it was rewritten to agree, by
  the decisions in the reconciliation (Р1–Р22); what does not apply to the
  pipeline's web products was removed. The mapping of every rule is in the
  plugin repository, `claude/ux-sources/сверка.md`, appendices А and Г.

## Removed

| What | Why |
|---|---|
| `data/app-interface.csv`, `references/pro-rules.md` | native iOS / Android / React Native rules |
| `data/motion.csv` (GSAP presets), the `gsap` domain, the `--motion` dial | motion only answers an action or shows a change (UX-61, Р1) |
| the `web` domain | it searched `app-interface.csv` |
| `data/stacks/` (every stack), `--stack` and the stack search in `scripts/core.py` and `scripts/search.py`, with its version tables | a second copy of the rules of `react`, `frontend` and `web-design-guidelines`, which no skill searched |
| `data/react-performance.csv`, the `react` domain | a second copy of the `react` skill |
| `data/ux-guidelines.csv`, the `ux` domain, the UX rows and «Component Overrides» of a `--page` file in `scripts/design_system.py` | a second copy of `ux-patterns`, kept in step by hand |
| the records of those files in `data/data-provenance.json` | they described data that is gone |
| `scripts/tests/`, `scripts/validate_data.py` | maintenance of the original data, not used at run time |
| `data/phosphor-icons-upstream.json`, `data/catalog-summary.json` | maintenance snapshots of the original's catalogue, read by no script; `data/data-provenance.json` still names them as the sources it was built from |
| the short list of every UX rule in `references/` | a second copy of `ux-patterns`, kept in step by hand and read by nobody |

## Changed

- `SKILL.md` — rewritten for the pipeline: its place among the skills, the
  search contract, how the design-system output maps onto the tokens, no
  `--persist`.
- `data/charts.csv` — to agree with UX-47: part-to-whole is a 100 %
  stacked bar or horizontal bars with values (was pie or donut);
  performance against a target is a bullet chart or a progress bar (was a
  gauge); sunburst, nested donut and gauge removed from the secondary
  options; row 22, 3D spatial data, removed; the streaming chart's
  acid-green-on-dark guidance replaced by the theme's tokens.
- `data/products.csv` rows 37, 65 and `data/landing.csv` row 4 — «Mobile-
  first» → desktop first (UX-74); `data/products.csv` row 91 — category
  shares as 100 % stacked bars instead of pie and donut charts;
  `data/styles.csv` row 37 — gauges replaced by progress and bullet charts.
- `scripts/core.py` — the `gsap` and `web` domains dropped from the
  configuration; `search()` answers an unknown domain with an error naming the
  domains, instead of searching `style`. The UX and React words no longer
  take part in domain auto-detection: a query with no other domain's words
  goes to `style`, the fallback.
- `scripts/design_system.py` — the motion dial is off (`motion_info =
  None`; the GSAP code paths remain but never run); a font pairing is
  chosen only when every family has the `cyrillic` subset in
  `google-fonts.csv`; headings say that a landing pattern is only for a
  public page and that suggested effects are proposals; the checklist items
  and the decorative-motion warning cite `UX-n`.
- `scripts/search.py` — the `--motion` dial and `--stack` dropped from the
  arguments and the usage text; `--product-type b2b|b2c` added.
- `scripts/design_system.py` — the font pairing is chosen among every
  Cyrillic pairing of `typography.csv` for the product type (B2B: sans
  body, no display or script heading; never a display face as body; no
  face made for another script), scored by the brief's words and the
  search order, instead of the first Cyrillic row of the search; the dead
  fallback search (74 results against a maximum of 20) is gone; the output
  names the product type it picked for.
- `data/styles.csv` rows 1, 15 and `data/ui-reasoning.csv` (12 rows) —
  hover durations of 200–400 ms → «≤150ms» (UX-63).

## Updating from the original

Diff the new upstream folder against commit `477bcb2`, apply what changed
in the data and scripts, and repeat the steps above for new rows: give each
a `UX-n` (a new rule goes into `ux-patterns` first), rewrite a disagreeing
row, drop what is native or AAA. The UX, React and stack data stay removed.
Then update the version and commit at the top of this file.
