# Third-party notices

The dev-pipeline plugin embeds or adapts skills from other authors. A folder
that holds the original licence also holds a `VENDORED.md` with the source,
the upstream version or commit where it was recorded, and the changes made
for this plugin; where the folder has no licence file, the row links to it.

| Folder | Original | Licence | Copyright |
|---|---|---|---|
| `ui-ux-pro-max/` | UI UX Pro Max, https://github.com/nextlevelbuilder/ui-ux-pro-max-skill (v2.13.0, commit `477bcb2`) | MIT — `ui-ux-pro-max/LICENSE` | © 2024 Next Level Builder |
| `web-design-guidelines/` | Vercel Web Interface Guidelines, https://github.com/vercel-labs/web-interface-guidelines (commit `434b7f9`) | MIT — `web-design-guidelines/LICENSE` | © 2025 Vercel Labs |
| `web-design-guidelines/` (rules marked in `VENDORED.md` → Added from Modern Web Guidance), `frontend/` (Which element to use, Browser support), `srs-writer/references/dates-and-times.md`, `srs-writer/references/srs-template.md` («Поддерживаемые браузеры») | Modern Web Guidance by Google Chrome, https://github.com/GoogleChrome/modern-web-guidance (v1.0.0, commit `4dd9683`) — ideas and rules adapted, no text copied | Apache License 2.0 — the licence in that repository | © Google LLC |
| `zod-skill/` | a Zod skill by Anivar Aravind, https://github.com/anivar/zod-skill (v1.1.0) — adapted, see `zod-skill/VENDORED.md` | MIT — `zod-skill/LICENSE` | © 2026 Anivar Aravind |
| `fastapi/` | the official FastAPI agent skill, https://github.com/fastapi/fastapi (`fastapi/.agents/skills/fastapi/SKILL.md`) — parts of the text follow it closely, see `fastapi/VENDORED.md` | MIT — `fastapi/LICENSE` | © 2018 Sebastián Ramírez |
| `frontend-design/` | Anthropic `frontend-design`, https://github.com/anthropics/skills (commit `683bc88`) | Apache License 2.0 — `frontend-design/LICENSE.txt` | Anthropic (Apache 2.0, no separate copyright line in the licence file) |
| `playwright-cli/` | the playwright-cli skill, https://github.com/microsoft/playwright-cli (`skills/playwright-cli/`, commit `8eebb9a`) — adapted, see `playwright-cli/VENDORED.md` | Apache License 2.0 — `playwright-cli/LICENSE` | © Microsoft Corporation |
| `brainstorm/`, `doc-review/` | Compound Engineering by Every, https://github.com/EveryInc/compound-engineering-plugin (`ce-brainstorm`, `ce-doc-review`) — adapted | MIT — the licence in that repository | © 2025 Every |
| `grill-me/` | `grill-me` by Matt Pocock, https://github.com/mattpocock/skills (`skills/productivity/grill-me`) — adapted | MIT — the licence in that repository | © 2026 Matt Pocock |
| `pipeline/references/pause-and-resume.md`, `deploy-topology/references/verify-skill.md`, `reflect/` | pstack by Lauren Tan, https://github.com/cursor/plugins/tree/main/pstack — ideas and parts adapted | MIT — `pstack/LICENSE` in that repository | © 2026 Lauren Tan |

`ui-ux-pro-max/data/` also carries data its authors collected under their
own terms, recorded in `ui-ux-pro-max/data/data-provenance.json` and
`ui-ux-pro-max/data/google-font-licenses.json` (Google Fonts families are
under the SIL Open Font License or Apache 2.0, per family).

The rest of the plugin is under the licence in the repository's `LICENSE`.
