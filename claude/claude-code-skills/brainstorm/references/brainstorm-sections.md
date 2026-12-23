# Brainstorm Sections

## Contents

- [The outcome](#the-outcome)
- [Business requirements document contract](#business-requirements-document-contract)
- [Decide whether a doc is warranted at all](#decide-whether-a-doc-is-warranted-at-all)
- [Match depth to content](#match-depth-to-content)
- [Prose economy](#prose-economy)
- [Ready for SRS Check](#ready-for-srs-check)
- [Product Contract hard floor](#product-contract-hard-floor)
- [Include when material](#include-when-material)
- [Agent agency](#agent-agency)
- [Brainstorm metadata fields](#brainstorm-metadata-fields)
- [ID and content rules](#id-and-content-rules)
- [Discipline: Summary vs Problem Frame](#discipline-summary-vs-problem-frame)
- [Rendering](#rendering)

This reference describes what makes a great business requirements document
artifact produced by `brainstorm`.
It does NOT prescribe how the doc looks on the page — rendering is handled by
`markdown-rendering.md`.

## The outcome

A great brainstorm produces a business requirements document that the SRS
stage (`srs-writer`) reads next, and the design stages (schema, API,
architecture) build on after it. It enables three audiences to act:

- **The SRS writer** (`srs-writer`, or a human) turns it into numbered
  requirements without inventing user behavior, scope boundaries, or
  success criteria — the brainstorm answered those.
- **The reviewer** sees the framing choices, distinguishes pinned from open,
  and catches scope gaps before the SRS.
- **The future reader** traces why the proposed thing matters, who it's for,
  and what success looks like.

Sections earn their place by serving one of these audiences. Omit padding.

## Business requirements document contract

For customer-facing presentation, `business-audience.md` specializes this contract: the section names below describe roles, identified by semantic comments, rather than mandatory English headings. Stable IDs and links remain in the same document; they need not be printed as codes. A separate decision index is optional when the owning requirements carry the decision metadata.

New `brainstorm` outputs live under `documentation/requirements/`:

- **Path:** `documentation/requirements/business-requirements/business-requirements.md` — one living document per project, edited in place; no date and no topic in the path.

A business requirements document is kept **light and standalone-readable**. It
includes:

- `## Goal Capsule` with objective, product authority, and open blockers. When
  the coherent-work gate split a broader request, the objective names the
  current area and product authority says the surrounding areas are not active
  scope.
- `## Product Contract` containing the brainstorm sections below.

Nothing else: no technical, planning, or index sections — the SRS and the
later stages own those. The next step is conveyed by the Phase 4 closing
summary, not by a section in the doc.

## Decide whether a doc is warranted at all

Brainstorm dialogue does not always need to produce a durable document.
Skip document creation when **both** hold:

- The user only needs brief alignment — no exploration produced novel scope,
  framing, or decisions worth preserving in IDed shape.
- Any durable decisions made during the dialogue can reach the SRS stage
  (`srs-writer` reads them from the chat) without a brainstorm doc as an intermediary.

The trigger for creating a doc is when the dialogue surfaced enough
structural decisions, scope boundaries, or acceptance criteria that
downstream consumers (SRS writer, reviewer, future reader) need them in a
durable, IDed form — not just as conversational artifacts.

**Stress test:** a brainstorm about a tiny bug fix where the user asks "fix
this with a null check or with upstream validation?" and the agent confirms
"upstream validation, here's why" doesn't need a brainstorm doc. The
decision flows directly to the commit message without a brainstorm artifact in the middle.

Conversely, a brainstorm about a multi-actor feature with contested scope
and several behavioral conditions probably does need a doc — the planning
agent needs the structured content the dialogue produced.

## Match depth to content

When a doc IS warranted, depth matches what the dialogue produced. A
brainstorm with sparse content produces a sparse doc; one with rich content
produces a rich doc. Don't add ceremony to make a slim brainstorm look
substantial.

## Prose economy

Match-depth-to-content sizes *which* sections appear and how deep each goes.
This sizes *how the kept prose reads*. A section can be material and still be
written loosely — the failure mode is a material section padded into a wall of
text where contradictions hide and a downstream agent loses the thread. Length
that earns its place is fine; wordiness around that length is not.

Hold every kept section to these:

- **Lead with the decision or outcome.** Put the conclusion first, then the
  reason, then background; keep one claim plus its support per paragraph. Don't
  bury the chosen scope, an open blocker, or a Key Decision beneath its
  rationale. This does not override section roles — Summary stays proposal-only,
  Problem Frame stays motivation-only and never restates the remedy.
- **One idea per sentence.** A Summary is a handful of sentences, not one
  sentence with five semicolons and four parentheticals. If a sentence needs a
  second parenthetical to stay true, split it.
- **A requirement is one sentence of intent plus at most one qualifier.** When
  a requirement would specify two outcomes ("either A or B, planning decides"),
  state the intent and send the fork to `open-questions.md` beside the file — don't write both
  arms in full inside the requirement.
- **Cut hedges and intensifiers.** "Critically", "deliberately", "explicitly",
  "genuinely", "actually", "simply" carry nothing a downstream agent acts on.
- **Prefer the verb to the nominalization.** "Demote the grid", not "the
  demotion of the grid is the deliberate change in this brief".

Precision is not padding: keep IDs, dates, actor names, domain terms,
conditionals, and exact thresholds verbatim; when a concrete anchor is knowable
from the work already done, use it instead of a vague abstraction. Economy
targets the connective tissue around precision, never the precision itself.

**Resolve in place; don't stratify.** When a later decision answers a parked
question or supersedes earlier text, rewrite or remove the original entry —
don't append a separate "resolutions" layer that leaves the superseded text
standing, and don't keep superseded prose as strikethrough. Version control
holds the history. Stacked question/resolution strata double the reading surface
and hide which text is live.

**One owner per rule; cite, don't restate.** A normative rule — a gate, cap,
threshold, or output contract — is stated in full at exactly one owning
entry: the R-ID that carries it. Every other section that needs the rule
cites the owning ID (`Covers R4`, `Governs R5, R7`, "per R6") and adds only
what is local to that section. Linked projections are sanctioned — an AE
restating behavior under a `Covers R…` marker, a Flow citing the Rs it
sequences. **Unlinked sibling restatement** — the same rule written out again
in a Key Decision, Flow, or Scope bullet with no ID link — is the defect:
each copy drifts independently and the doc has no rule for which one wins.

**Bind external authorities; don't summarize them.** When a requirement or
decision adopts an external document (a field guide, spec, standard), state
the commitment, cite the path, and record only this work's deltas. A
multi-sentence summary of the cited document is restatement of an owner that
lives outside the doc.

## Ready for SRS Check

Run this against the written artifact before declaring it written or presenting
the Phase 4 closing summary:

1. **Complete** — no placeholders, `TBD`s, or half-written sections remain;
   every open question is a row of `open-questions.md` beside the document,
   classed «Блокирует старт», «Решить при: <этап>» or «Отложено» (`doc-versioning` → Открытые
   вопросы); the document has no independently edited question register. Customer-facing documents may include generated topic-local question projections per `business-audience.md`. When the coherent-work gate split a broader request,
   the `work-relationships` section is present and carries the marker for the
   marker `<!-- ce-section: work-relationships -->`.
2. **Consistent** — Goal Capsule, Requirements, Key Flows, Acceptance Examples,
   Scope Boundaries, and the `work-relationships` section do not contradict one
   another. Could a reader find a contradiction in each section in one pass? A
   sentence with more than one parenthetical or a requirement that specifies two
   outcomes, or a rule stated in full in more than one section, fails this check
   — split it, defer the fork, or replace the duplicate with its owning ID.
3. **Focused** — the Product Contract owns one coherent work unit. Surrounding
   work appears only as context, deferred work, or an explicit non-goal; it does
   not leak into active Requirements, Flows, or Acceptance Examples.
4. **Usable by the SRS stage** — `srs-writer` can write the numbered
   requirements of the current work without inventing product behavior,
   scope, actors, or success criteria. A deferred question that still requires the SRS author to choose behavior fails this check; a readable draft for customer agreement may therefore remain blocked for SRS.

Fix a failed check in place when the correction preserves settled intent, then
rerun the failed checks. When a fix would choose or change product behavior or
scope, ask one targeted question and update the artifact after the answer. If
the user is unavailable, keep the artifact blocked rather than letting the SRS
stage invent the answer. Do not emit this checklist into the Product Contract; the
corrected artifact is the output.

## Product Contract hard floor

When a business requirements document is warranted, these are present inside
`## Product Contract`.

- **Summary** — what is being proposed, in 1-3 lines. Forward-looking.
  Orients the reader before they invest in detail.
- **Requirements** (with stable R-IDs) — what must be true about the
  proposed thing. For very sparse brainstorms (≤3 simple items where the
  bullets ARE the summary), plain bullets without IDs are acceptable; the
  trigger for R-IDs is whether downstream consumers will reference them.
  When requirements span distinct concerns (e.g., "Packaging" /
  "Migration and compatibility" / "Contributor workflow"), group them
  under bold inline headers within the Requirements section — group by
  capability or concern, not by the order requirements were discussed.
  The trigger is distinct concerns, not item count — even four
  requirements benefit if they cover three different topics. Skip
  grouping only when all requirements are genuinely about the same thing;
  a long flat list is a smell that subgroups were missed. R-IDs stay
  continuous across groups (R1, R2 in the first group; R3, R4 in the
  second; never restart at R1 per group).

## Include when material

The agent decides per brainstorm whether each section carries information
that isn't covered elsewhere. Filling a section with placeholder prose is
worse than omitting it.

- **Problem Frame** — include when motivation isn't obvious from Summary
  alone (the *why* needs paragraphs, not a sentence). Backward-looking /
  situational. Does NOT restate the proposal; the remedy lives in Summary.

- **Key Decisions** — include when the brainstorm produced opinionated
  framing choices (defaults, scope narrowings, foundational technical picks)
  that constrain Requirements / Flows / Scope below. Sits high in the
  rendered doc so readers encounter the framing choices before descending
  into detail. Each entry is a **provenance index entry, not a second
  statement of the rule**: the decision in bold, at most one line of
  rationale, and — when the decision constrains specific requirements —
  exact `Governs R5, R7` links naming them. The full normative rule text
  lives on the governed Rs; an entry that would write the rule out again
  cites them instead. A pure framing decision with no governed R carries
  its rationale and no links.
  An entry recording a decision settled in the invoking conversation may
  carry the inline annotation
  `(session-settled: <class> — chosen over <alternative>: <reason>)`, with
  exactly two classes — `user-directed` (the user chose against or between
  surfaced options) and `user-approved` (the agent proposed with the
  tradeoff surfaced; the user assented). An agent never labels its own
  unexamined proposal. Preserve the label on the Product Contract Key
  Decision and its exact `Governs R…` links. A later design
  document may inherit the label into its own decision entry only when that
  entry makes a distinct how-level choice and cites the governed R-IDs; it
  must not create an entry that merely mirrors the product decision.

- **How This Work Fits Together** — required when the coherent-work gate split
  a broader request; otherwise include when this plan is one part of a larger
  body of separately planned work and the relationship materially orients a
  cold reader. Give this section the semantic role `work-relationships`, which
  remains stable even if its visible heading is renamed: place
  `<!-- ce-section: work-relationships -->` immediately before the heading.
  The role identifies meaning, not wording, and is the downstream discovery
  contract. Lead with the one area this plan owns and state that the broader
  breakdown is the current understanding, not a committed roadmap. Then use a
  shallow indented bullet list for later areas, with explicit relationship
  phrases such as `Depends on`, `Enables`, `Shares`, `Can proceed independently
  of`, and `Still to decide`; indentation groups the prose but never carries the
  relationship by itself. Future areas are contextual candidates, never
  Requirements or implied Implementation Units. A later plan may revise, split,
  merge, or discard them and cite the earlier plan with a repo-relative path;
  do not create or synchronize a separate master map. Keep Scope Boundaries as
  the authority for what this plan excludes rather than duplicating the full
  relationship list there. Use no diagram by default. Add one only when
  non-linear cross-links, fan-in, or fan-out would make the nested list
  misleading, and keep the bullet text complete without it.

- **Actors** — include when the proposed thing has multi-party behavior
  (multiple humans, agents, or systems meaningfully involved). Skip for
  non-behavioral brainstorms (naming briefs, data-shape briefs, pure
  research, decision frameworks).

- **Key Flows** — include when the proposed thing has multi-step behavior.
  Expected by default for behavioral brainstorms unless the proposed thing
  is genuinely non-flow-shaped (pure API surface, policy, artifact output)
  and Actors / Requirements / Scope Boundaries / Acceptance Examples
  together prevent downstream invention of paths. When omitting from a
  behavioral brainstorm, note the reason in the doc.

- **Visualizations** — a brainstorm earns a visual when a concept has a
  **structure worth showing**, and that decision turns on whether the
  structure exists, *not* on whether your own prose reads clearly. Calling
  your prose "clear enough" is the trap that quietly under-produces the
  visuals a reader actually uses — decide on the shape, not the wording.
  Shapes that warrant one: a data-shape transformation (before/after schema
  or field mapping), a source-of-truth fan-out (one authority feeding many
  derived surfaces), state-or-lifecycle logic, a multi-step flow, an
  entity/relationship structure, a decision boundary, a quantitative
  comparison — and, for any requirement that changes a UI, screen layout,
  component placement, or screen flow, a **wireframe**. This applies to
  backend and conceptual work, not only visual products: a data model, sync
  protocol, or agent workflow earns a conceptual diagram exactly as a UI
  requirement earns a wireframe. Match the visual to the shape — a UI/layout
  shape takes a D2 grid or prose (`markdown-rendering.md` → Diagrams), any other structure
  takes a conceptual diagram. A visual is cross-cutting, not a section of its
  own — it sits next to the Key Decision, Requirements group, or Flow it
  illustrates. **A point with nothing structural to show gets no visual** — a
  single-field add, a rename, or a one-line change has no structure, and a
  before/after of one changed line is decoration. One visual per load-bearing
  concept, never decoration or ceremony.

  **Diagrams complement prose; they never replace it.** A diagram is an
  on-ramp to the prose it illustrates, not a substitute. The IDed prose
  (Requirements, Key Decisions, Acceptance Examples) stays complete and
  standalone — a reader who ignores every diagram still gets the full
  content in text, and a downstream agent that reads the artifact as linear
  text is never left with a relationship that exists only in an SVG. Adding
  a before/after diagram is not license to thin the requirement or decision
  prose it depicts.

- **Acceptance Examples** — include when any requirement has a
  state-dependent or conditional shape ("When X, Y") where prose alone leaves
  ambiguity about edge cases. **Always include AEs covering
  behavioral-conditional requirements** — that's where the ambiguity bites
  hardest. Skip when all requirements are unconditional and unambiguous.

- **Success Criteria** — include when there are quality / metric / handoff
  signals that Requirements don't already carry: quantitative metrics ("p95
  latency under 200ms"), qualitative criteria ("the agent's output reads as
  one voice"), process / handoff quality ("planning can act on this without
  follow-ups"). Skip when Requirements ARE the success criteria (every R is
  "done when the R is true").

- **Scope Boundaries** — include when scope is contested or there are
  tempting non-goals worth naming explicitly. When the brainstorm is about
  positioning a product against adjacent ones the team could have built but
  is rejecting, split into "Deferred for later" (eventually but not v1) and
  "Outside this product's identity" (positioning decision). Otherwise, a
  single list is fine.

- **Dependencies / Assumptions** — include when material upstream
  dependencies exist or when load-bearing assumptions need to be surfaced.

- **Unresolved items** do not get a section in this document. Write them in
  `open-questions.md` in the same folder. Class a row `Блокирует старт`
  (`· решает: <этап>` when the stage is named) when planning cannot start, `Решить при: <этап>` when a named later stage
  settles it (SKILL.md rule 8), or `Отложено` when no stage is named.

- **Sources / Research** — surface research that orients the SRS writer or
  justifies framing choices. The test: *"if I were the SRS writer reading this
  cold, would this breadcrumb help me make better choices?"* Yes → surface
  (code locations, external docs, RFCs, constraints, prior plans — the
  category is inclusive, not enumerated). Process exhaust (reading the
  user's prompt, glancing at obvious files) → omit.

## Agent agency

The catalog is a floor, not a ceiling. When the brainstorm's content doesn't
fit any catalog section, introduce a new one — don't force the content into
a section it doesn't belong in. Content drives section choices, not vice
versa.

The agent also picks per artifact:

- Whether Acceptance Examples render as a separate section or embed in each
  requirement
- How much depth each present section gets

(Requirements grouping is covered above in the Hard Floor item — group by
concern by default, rendering a flat list only when all requirements are
about the same thing, with continuous R-IDs across groups.)

## Brainstorm metadata fields

Every business requirements document carries a small set of stable metadata
fields, as YAML frontmatter at the top of the file.

### Required

- **`title`** — the artifact's descriptive name with a ` - Business
  Requirements` suffix (e.g., `Highlighter Tool - Business Requirements`),
  matching the H1. No conventional-commit prefix (`feat:`/`fix:`) and no
  `type` field: the document describes a product, not a commit; a `type:`
  line left by an older write is deleted on the next one.
- **`date`** — creation date in ISO 8601 (`YYYY-MM-DD`), ASCII digits only.
  Not part of the path: the file is always
  `documentation/requirements/business-requirements/business-requirements.md`.
- **`topic`** — kebab-case slug naming the product the document describes
  (e.g., `room-booking`). Frontmatter only — never in a file or folder name;
  resume detection goes by the fixed path.
- **`updated`** — ISO date of this write. Moves on every save.
- **`sources`** — `stated-directly` or an unpinned path. Never a
  `@<version>` pin (this document has no version). Never a singular `source:` key.
- **`grilled`** — ISO date the grill gate closed; omit until it has.

No `version`, no `## Журнал изменений` table: the document is unversioned
(SKILL.md → Artifact Root).

### No status field

Business requirements documents have no `status` field and no
`active → completed` lifecycle. No artifact carries mutable progress
state; whether work shipped is derived from git, not stored in the doc. Do
not introduce one.

### Field-name stability

Field names are stable across brainstorm revisions: a new brainstorm uses
these exact names and never repurposes one, because other stages and
`doc-review` read these keys by name — renaming `topic` to `subject` or
`date` to `created` hides them from those readers. Adding a new field is fine.

## ID and content rules

- **Stable IDs.** R-IDs (Requirements), A-IDs (if Actors fire), F-IDs (if
  Flows fire), AE-IDs (if Acceptance Examples fire). No other ID namespaces.
- **Plain prefix.** `R1.`, `A1.`, `F1.`, `AE1.` as bullet prefixes. Do not
  bold; the prefix is visually distinctive on its own.
- **Bold leader labels** inside Flows and Acceptance Examples
  (`**Trigger:**`, `**Covers R4, R8.**`) provide structure without deeper
  heading levels.
- **Repo-relative paths.** Always. Never absolute paths.
- **No process exhaust.** No "captured at Phase X" notes, no `## Next Steps`
  section, no italic provenance lines. Engineering process metadata belongs
  in commit messages and tool output, not the artifact.
- **No implementation details by default** — SKILL.md → Core Principles 4.

## Discipline: Summary vs Problem Frame

When both sections are present, they earn separate sections only by holding
to different purposes:

| Section | Question it answers | Time direction | Length |
|---|---|---|---|
| `## Summary` | What is this doc proposing? | Forward-looking | 1-3 lines |
| `## Problem Frame` | Why does this proposal exist? | Backward-looking / situational | Paragraphs |

- **Summary doesn't need problem context.** A reader scanning Summary gets
  the proposal at a glance.
- **Problem Frame doesn't restate the proposal.** It establishes the
  situation, the specific moment of pain, and the cost shape — then stops.
  The remedy lives in Summary; restating it in Problem Frame is the
  duplication that makes the two sections feel redundant.

## Rendering

This reference is about WHAT the brainstorm contains; how it is presented on
the page is `references/markdown-rendering.md`.
