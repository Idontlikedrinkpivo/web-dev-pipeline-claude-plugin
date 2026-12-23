# Model economics behind the catalog

Read this before re-pointing a tier, adding a row, or when someone asks why an
agent file holds the alias it does. Dispatching a row does not need it. A
row's model and effort are the `model:` and `effort:` lines of
`_agents/<name>.md`; nothing else in the system names them. When you re-point
a file, check that this page still reads true and fix it in the same edit.

Claude Code accepts `haiku`, `sonnet`, `opus`, `fable`, or a full model id
such as `claude-opus-5-6`; effort is the agent file's own `effort:` field
(`low`, `medium`, `high`, `xhigh`, `max`), never a suffix on the alias.
Re-check an alias against `claude --model` whenever you touch a `model:` line.

The agent files hold aliases, not ids, so the next model of a family comes in
without a release. Which version an alias means is Claude Code's choice:

- from 2.1.354 `opus` is Opus 5.6 and `sonnet` is Sonnet 5.6; an older CLI
  takes the previous ones;
- the chat's own model comes first: when the chat runs on an older Opus, every
  `opus` agent it dispatches runs on that same older Opus, and likewise for
  Sonnet. An agent's log names the model that answered.

A full id goes into an agent file only as a rollback: a row that got worse on
the new version, and a changed effort did not help.

The same effort level means a different amount of thinking on another version,
so a measurement holds for the version it was made on. Those dated before
2026-12-23 on this page were made on Opus 5.5 and Sonnet 5.5 (and Haiku 5.5
where it is named); the ones on 5.6 say so.

## The three rules, in order

1. **No OpenAI models.** A standing policy for this system, not a quality
   judgment. Do not reintroduce a `gpt-*` slug when re-pointing a tier, even
   as a temporary substitute for a rejected one. A request to remap a tier to
   one is refused, not treated as a one-off preference.
2. **Code output stays on Sonnet**, except grade 0 and the last tier of the
   ladder. See below.
3. **A reviewer is not the implementer's alias**, except over
   `impl-critical`. See below.

## Code output is Sonnet, grade 0 is Haiku

The grade rows `work` dispatches are `sonnet`: `impl-lite`, `impl-medium`,
and `impl-hard`. Writing a unit and applying a review fix
that needs judgment are the long output, so both stay on that one alias.

`mechanical-worker` — grade 0 and mechanical review fixes — is `haiku`
since 2026-10-07. Measured on a four-unit mechanical plan (a rename across
code and tests, a config reader with its test, `.env.example` and README,
the manifest version), two runs per model: Haiku 5.5 landed commits
byte-identical to Sonnet 5.5's, tests green, each unit in its own commit
with only its files, at about $0.02 against $0.30 for the row. Its work is
the cheapest to check — the session's own check and the tests confirm it —
and a unit that turns out to need a decision returns `BLOCKED` and goes one
tier up to `impl-lite`, on Sonnet. `haiku` means Haiku 5.5 from Claude Code
2.1.293; an older CLI maps it to Haiku 4.5, which was never measured on
code — update the CLI. A grade still changes the packet, which review roster fires, and the
effort (`low` for grade 0, `medium` for Low, `high` above); it does not
change the model below the last tier.

## `impl-critical` on Opus

A trial since 2026-12-19. While every tier ran on Sonnet, the last one was
the same model at the same effort with a longer packet: a unit that Sonnet had
failed at `impl-hard` got Sonnet again. Few units come this far, so a dearer
model here costs little in all. Not measured: in the owner's 1,700 runs of
code executors before 2026-12-19 `impl-critical` never ran once — executors
almost never call a unit too hard, and no review finding moved a unit up. The
signals of the unit review (`executor-catalog` → Escalation) are what can
bring units here now. The next live iterations are read by `reflect`: how many
units came, how many were closed at the first try, at what cost; not better —
the row goes back to `sonnet`, one line in its file. None came — the trial has
shown nothing yet, and that is not an argument for either side.

Its work is reviewed on its own alias, the one place rule 3 does not hold:
a Sonnet reviewer over Opus's answer to a unit Sonnet failed would be the
weaker check. The High roster makes up for it in part (`code-review-unit` →
Step 3): the second pass does not see the executor's account, but it is the
same model. Two approaches at this tier (`work/references/two-approaches.md`)
are now two Opus executors at once.

## A fix: continue or start again

A continued executor keeps what it read; a new one pays for reading it again.
But the agent's prompt cache lives five minutes, and after that the first call
of a continued one pays for its whole conversation. From the owner's sessions
before 2026-12-19, at Sonnet 5.5's list prices, medians:

| Conversation so far | Continued within 5 min | Continued later |
|---|---|---|
| under 200,000 | $0.18 (58 fixes) | $0.66 (35) |
| 200,000–300,000 | $0.41 (28) | $0.97 (34) |
| over 300,000 | $0.55 (35) | $1.89 (58) |

A new dispatch for a fix cost $0.75 (55 fixes) while executors started at
55,000 tokens; with today's start, after their `tools:` line, the same runs
come to about $0.51. Half the fixes came later than five minutes. Taking warm
and cold ones together, continuing costs no more up to 200,000 tokens and more
above, and that is the limit in `work/references/fix-rounds.md`. These are
different fixes, not the same one done both ways: the numbers give the order
of size. A fix stated in full goes to `mechanical-worker` for about $0.02.

## `impl-ui`

`impl-ui` is `sonnet`, like every other code row. In the 2026-10-01
benchmark (one screen, six runs per model) Sonnet matched Opus on behaviour
and scored 4.1 against 4.4 of 5 on fidelity to the Figma frame, mostly
fonts and weights, at about 2.3 times lower cost. A retry stays on
`impl-ui`. Its review is the grade's `opus` review row, which also catches
visual drift against the frame.

`code-explorer` is `haiku`. It never edits. Beyond grade 0, Haiku is not a
code implementer: a unit with a decision in it is Sonnet.

## Code review is Opus

Code review is `opus` on `review-medium`, `review-hard`, and
`review-full-plan`. Review output is the short part (findings, not a
rewrite), and the reviewer must not be the alias that wrote the diff. Do not
move a code-review row to `sonnet` to save the dispatch — that is the
implementer reviewing its own diff. Grades still decide the roster (a Low
batch, a Mid pass, a High pass plus the risk pass, and one whole-run pass).
They do not pick a cheaper reviewer. `plan-review-hard` and `doc-review-hard`
share `opus` on their own packets.

`security-auditor` is `opus` at `high`, like the whole-run review: it
reads the code that exists, not a diff, and a missed hole is the expensive
failure. Scanners do the cheap, exhaustive part first, so the auditor reads
routes and access checks, not every file. Not measured.

`code-auditor` is `opus` at `high` for the same reason: it reads a whole
module that exists and judges its design against the rules, and the user
decides fixes and rewrites on what it reports. The project's own tools run
first, so it reads the structure, not every line again. Not measured.

There is no second whole-run pass. In the 2026-10-01 benchmark a second pass
on Opus or Fable found nothing the first pass had missed (9 of 9 planted
defects found by the first pass alone) and made the whole-run review 1.5–2
times as expensive, so it was removed.

The structural passes — `plan-review-medium` and `doc-review-low` — are
`sonnet`, like `doc-review-medium`. They were `haiku` until 2026-10-02: haiku
kept answering in free prose instead of the required findings format and
raised unmeasured P0s on plans; a structural check that the orchestrator
cannot read reliably is not cheap. That was Haiku 4.5; Haiku 5.5 was not
measured on review. `haiku` is on `code-explorer` and `mechanical-worker`
only.

`docs-consistency-checker` is `sonnet` at `high`. It reads the whole
document set and writes short findings, so input is the volume and Sonnet
carries it; `high` because a contradiction between two documents is found
by holding both in mind, not by matching text. Not measured; raise it to
`opus` only after a missed P0 on a real set.

`screen-writer` is `sonnet` at `high`: it reads frames and the contract and
writes long, exact tables; the decisions were made on the frames.
`ui-test-writer` (`medium`) and `ui-test-runner` (`high`) are `sonnet`:
cases are transcription from the documents, and the runner writes test
code, which stays on the code alias. Not measured.

## What an agent starts with

Measured 2026-12-19 in `claude -p` with the owner's servers, the packet
included, tokens of the agent's first request; before — the deny-list, after
— its `tools:` line. A line without `Skill` also drops the listing of every
skill, the larger part of the saving.

| Agent | Before | After |
|---|---|---|
| `impl-medium` | 35,300 | 12,900 |
| `impl-hard` | 35,600 | 13,300 |
| `design-medium` | 34,400 | 14,300 |
| `plan-medium` | 33,400 | 11,100 |
| `srs-author` | 32,800 | 8,700 |
| `screen-writer` | 33,400 | 11,100 |
| `impl-ui` | 35,400 | 13,300 |
| `ui-test-runner` | 35,300 | 13,200 |

In the desktop app the same agents started at 55,000–60,000 in December; the
size after the change there is not measured yet. `figma-sonnet` and
`figma-opus` keep the deny-list (`_agents/README.md`).

## Writers: Sonnet and Opus — Opus's documents printed by Sonnet

Design and plan writers: Low is `sonnet`, Mid is `opus` at `high`, High is
`opus` at `xhigh`;
`srs-author` is `sonnet`. There are at most three writer dispatches per
greenfield run. A long contract's output tokens are the expensive part, so
an Opus writer's file is printed by `doc-typist` on `sonnet`, nested after
the decisions exist. A writer already on `sonnet` (`srs-author`,
`design-lite`, `plan-lite`) prints itself: the nest saved nothing there and
cost two minutes a document (live run 2026-10-31: 2 min 18 s of a
6.5-minute OpenAPI stage) and a fresh agent's start — about 64,000 tokens
then, some 10,000 since the typist has its own `tools:` line. Haiku stays off that row. Measured 2026-10-07 with a blind audit of
each print against its packet: Haiku 5.5 printed the SRS and OpenAPI as
faithfully as Sonnet 5.5 (9–10 of 10 both, nothing major), but an
architecture with 15 minor slips against Sonnet's one — table rows turned
into prose, a cited token translated, two documents disagreeing on where a
type lives. Each one costs a `doc-review` round, more than the print saves,
and one agent file cannot hold two models. A writer that pastes the
finished file into the typist's prompt has already spent the tokens the row
exists to save.

No arena on design writers. Measured 2026-10-14 on the same Full-trigger
ledger, two runs per arm: two independent High candidates (Opus + Opus, or
Opus + Fable `medium`), a blind Opus judge scoring both on a checklist, the
winner taking the other's right items. The Fable candidate never won (Opus
6 of 6); the judge gave every winner zero risk marks, so grafting moved 4
minor items in 8 arenas. Two Opus on the architecture won both blind pairs
against one writer, only slightly, and scored lower depth against the key
(4 against 5); the schema and the API were even. At 2–2.5 times the cost
($14 against $7 a schema, $32–38 against $15 an architecture) one writer
stays. What the measurement did show — two independent writers miss
different risks — is used where tests can pick the winner: two approaches
at `impl-critical` (`work/references/two-approaches.md`).

## Effort

Effort buys thinking where a row decides, not where it types:

- `low` — nothing to decide: `mechanical-worker`, `doc-typist`, `code-explorer`;
- `medium` — transcription and the structural passes: `impl-lite`,
  `plan-review-medium`, `doc-review-low`, `figma-sonnet`, `ui-test-writer`,
  `session-reviewer`, `handover-checker`, `diagram-artist`;
- `high` — every row that closes decisions: the other implementers
  (`impl-medium`, `impl-hard`, `impl-critical`, `impl-ui`), the Low and Mid
  writers (`design-lite`, `design-medium`, `plan-lite`, `plan-medium`),
  `srs-author`, `screen-writer`, `ui-test-runner`, `figma-opus`, and the
  remaining reviewers — `review-medium`, `review-full-plan`,
  `doc-review-medium`, `doc-review-hard`, `docs-consistency-checker`,
  `security-auditor`, `code-auditor`, and, since 2026-11-05, `review-hard`
  and `plan-review-hard` (they were `xhigh`: over two iterations
  they were ~25% of those roles' spend, $61–137 an iteration, and the one
  measurement, `review-full-plan` below, showed `xhigh` at 1.6× `medium`
  adding only P2 findings; no P1 evidence for `xhigh`. The first live
  iteration on `high` is compared through reflect's «Принятие задач» — units
  sent back and P1 found — and the effort goes back to `xhigh` if P1
  findings drop);
- `xhigh` — the High writers `design-hard` and `plan-hard` (measured
  below);
- `max` — not used.

On the 5.6 models the lower level was tried on 2026-12-23 for the dearest row,
the whole-run review and the Mid implementer (table below), and no level
moved. The High writer and the reviewer did slightly worse on it. `impl-medium`
met the bar set beforehand (reference tests pass, no more P0 or P1); keeping
`high` there is a judgment on its missing tests. Two to four runs a side show only a visible difference;
the first live iterations on 5.6 are compared with those on 5.5 through
reflect — cost, units sent back, P0 and P1 found.

Checked against `_agents/*.md` on 2026-12-23; when an `effort:` line moves,
move its name here in the same edit.

What was measured, and what was not:

| Row | Effort | Evidence |
|---|---|---|
| `review-full-plan` | `high` | 2026-10-01: the planted defect found 12 of 12 times at `medium`, `high`, `xhigh`, `max`, no false blockers; `xhigh` cost 1.6× `medium`, `max` 2.8×, adding only P2 notes |
| `review-full-plan` | `high`, kept | 2026-12-23, Opus 5.6, `high` against `medium` on three planted defects, one run each, judged blind: both found all three as P0 with a blocking verdict, no false blockers. `medium` wrote fewer valid remarks (10 against 12) and saved little: $0.32 against $0.38 a review |
| `impl-medium` | `high`, kept | 2026-12-23, Sonnet 5.6, `high` against `medium` on two Mid units, two runs each, judged blind: the reference tests passed 8 of 8, no P0 or P1 in either. On both units the two `high` runs took the first two places: the code was the same, but at `medium` rules went without a proving test (8 P2 against 1), and one of the two `medium` reports on the second unit named neither of its design gaps. `medium` cost $0.20 a unit against $0.36 |
| `design-hard` | `xhigh`, `opus` | 2026-10-09, a Full-trigger ledger (money, partner API, tenant isolation, 54-ФЗ), two runs per arm, blind: Opus 5.5 `xhigh` against Fable 5.1 `medium`. DB schema — Opus won both pairs clearly, depth 4 against 3 (it puts tenant isolation, refund caps and audit into constraints); architecture — Opus won both clearly, depth 4–5 against 4 (Fable had a lock-order contradiction and a transaction held across a provider call); OpenAPI — one pair each, equal depth. Opus cheaper on the API and architecture ($3.5–4.9 and $14–15 against $6.2 and $17–19), dearer and about twice as slow on the schema ($7–8 against $5–6) |
| `design-hard` | `xhigh`, kept | 2026-12-23, Opus 5.6, the architecture of the same ledger, `xhigh` against `high`, two runs each, judged blind: `xhigh` won both pairs, each time slightly, and again with the two sets shown in the other order; depth 4 in all four, no P0. What `high` left open, one in each run: a paid top-up lost when the provider's events contradict each other; a queue lease shorter than its batch (a double refund if the provider does not deduplicate). `xhigh` cost $9.0 with the printing against $7.2 and took 23 minutes against 16. `plan-hard` was not measured on 5.6: it keeps `xhigh` by assumption, to be checked on the first live version |
| `mechanical-worker` | `low`, `haiku` | 2026-10-07: Haiku 5.5 at `low` matched Sonnet 5.5 at `low` byte for byte on a four-unit mechanical plan, two runs each |
| `doc-typist` | `low`, `sonnet` | 2026-10-07: Haiku 5.5 equal on SRS and OpenAPI, 15 minor slips against 1 on an architecture — kept on Sonnet |
| `plan-hard` | `xhigh`, `opus` | 2026-10-09, the same ledger, two runs per arm against Fable 5.1 `high`: equal depth (4) and assertions, Fable won both blind pairs only slightly (it closed decisions the inputs allowed; Opus raised some as blocking questions); review findings noisy both ways. Opus ~25% cheaper ($25–29 against $32–47 a plan with its review); the owner chose one model for every writer |

## What this produces on a typical plan

Code output, `impl-ui`, and every review fix that needs judgment run on
Sonnet, a unit that reached `impl-critical` on Opus; grade-0 units and
mechanical fixes on Haiku. Code review runs on Opus: the screen is written once, and review runs
once per reviewed unit (twice when the risk pass fires), and the whole run
once. Design, SRS, and plan writers stay Sonnet and Opus.
If a plan's Opus spend is dominated by transcription-sized diffs that are
not screens, the review roster is firing High passes on Low units.
