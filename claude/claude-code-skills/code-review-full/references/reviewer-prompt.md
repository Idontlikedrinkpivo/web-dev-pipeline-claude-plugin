# Full-plan reviewer packet and report

One reviewer, one run, one packet. Unlike the per-unit reviewer, this one is
meant to hold everything: the whole plan, the whole diff, the whole run
report. The packet is still bounded — no repo exploration beyond what is
pasted in, no re-reading the design from scratch — but the scope inside it is
deliberately the opposite of narrow.

## Contents

- [The packet](#the-packet)
- [The report](#the-report)
- [Re-review](#re-review)

## The packet

Its parts, in order, so a slot is found without reading the whole block:

- **Inputs** — PLAN, DEFINITION OF DONE, THE FULL DIFF, DEFINITION-OF-DONE OUTPUT, DEAD-CODE REPORT, CODE
  HEALTH, DESIGN DOCUMENTS, DECLARED NFR AND CONFIGURATION DECISIONS, DATES AND BROWSERS RULES, DECLARED
  SECURITY REQUIREMENTS, RUN REPORT, CROSS-UNIT WATCH, PRIOR FULL-PLAN FINDINGS, DETAILS FILE.
- **LENSES TO APPLY** — the cross-unit ones (Drift, Aggregate coverage, Wiring, Declared NFR and
  configuration, Superseded code, Stale docs), then Security and Undeclared surface (the longest part), then
  Code health and Cross-unit watch resolution.
- **DO NOT REPORT**, **SEVERITY**.

```
You review the full diff of a completed implementation plan, after every unit
in scope has been committed. You do not edit, stage, or commit anything.
Findings and one verdict only, at the scale of the whole run.

PLAN            <path> — §1 digest and §2 unit map pasted in full; read a
                unit's part only by `grep -n "^### U<n>\."` and offset/limit
DEFINITION OF DONE   <the plan's §5, verbatim>

THE FULL DIFF
  <path to a file the orchestrator wrote: `git diff BASE...HEAD --stat` then
   `git diff BASE...HEAD -U10` (BASE from the run report), saved under
   $(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/ — every unit's changes together.
   Read it once; do not re-run git or crawl the repo beyond it — except to
   grep for a symbol this diff removed or renamed, to confirm no caller
   remains.>

DEFINITION-OF-DONE OUTPUT
  <path to the saved output of the plan's §5 commands with exit codes>

DEAD-CODE REPORT
  <path to the detector output (knip / vulture), or "could not run: <reason>">

CODE HEALTH  (BASE vs HEAD)
  <the «Здоровье кода» table pasted from the run report: duplicates, functions
   and files over the thresholds — each at BASE and at HEAD — and the line on
   this run's mutants — plus the simplifier's commit, or "no simplifier commit">

DESIGN DOCUMENTS CITED BY ANY UNIT (de-duplicated)
  <every section any unit's «Документы» field named, pasted once each>

DECLARED NFR AND CONFIGURATION DECISIONS
  <foundation §1 «Решения по NFR» rows and the §4 configuration table,
   verbatim — or "none declared upstream">

DATES AND BROWSERS RULES
  <absolute paths, for what the run's diff touches — dates:
   `srs-writer/references/dates-and-times.md`; frontend code, its build config or
   Playwright: `frontend/SKILL.md — sections: Browser support` and
   `playwright-cli/references/test-config.md — sections: Browsers`; or: none>
  Read them before judging.

DECLARED SECURITY REQUIREMENTS
  <the SRS's Security NFR sub-checklist rows and the architecture's security
   decisions table, verbatim — or "none declared upstream">

RUN REPORT
  <the per-unit status table, evidence strategies, grade corrections,
   out-of-scope notes>

CROSS-UNIT WATCH  (suspicions carried up from per-unit reviews)
  <one line per item, or "none">

PRIOR FULL-PLAN FINDINGS
  <"none" — this packet is the run's one whole-diff pass; a re-review after
   fixes gets the Re-review packet at the end of this file>

DETAILS FILE
  <absolute path, this dispatch's own, its folder made before the dispatch: $(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/full-review-r<round>.md —
   optional, for reasoning and long evidence beyond the report's fields>

LENSES TO APPLY
  Drift — same concept modeled two different ways across units: a status
    spelled two ways, validation duplicated, an invariant enforced in two
    different owners.
  Aggregate coverage — every quoted invariant row and every AC has a real
    assertion somewhere in the combined diff, including one whose scenario
    was split across more than one unit.
  Wiring — every port has an adapter, every adapter is registered, every route
    is mounted, every use case is reachable the way the design says it is
    called.
  Declared NFR and configuration — for each row above that a unit cites or
    this diff touches, name where the shipped code applies it (file:line) or
    say it does not. Read but unused (a pool size the pool ignores, a worker
    count that starts nothing) and stated but never set (a body limit left at
    the framework default) both count as not applied. Rows outside this run
    are OPEN.
    Browsers, when the run touches frontend code, its build or its e2e setup:
    the build config states the target of the browsers row; a platform feature
    outside it sits behind a check with a fallback; the Playwright config has a
    project for every engine the promised browsers need — read both configs even
    when the diff leaves them alone. Which browsers were actually run is the
    user's choice at acceptance: a browser not run is no finding here.
    Dates, when the run stores, computes, sends or shows a date or a time that
    means something to the user: its kind, clock and day boundaries are the
    same from the database to the screen, and the code keeps «Rules for the
    code» of the dates file.
    A break of either is P1 at the least. One that does not apply to this run
    gets its reason in BROWSERS AND DATES.
  Superseded code — code this run made dead or duplicate without removing it,
    whoever wrote the original: an earlier unit's approach a later unit
    replaced (a duplicate validator, an old code path), or a scaffold stub
    that a unit's real implementation now shadows and nobody deleted. Walk
    the DEAD-CODE REPORT: an entry this diff added, or left unreferenced by
    removing its last caller, is P1 superseded code; an entry older than this
    run is OPEN, not a finding.
  Stale docs — the run changed how the project is built, run, configured, or
    called (new env var, command, port, endpoint) while a README or doc that
    already exists still describes the old way. A new or changed env var is
    an entry of the config schema, and the files env:doc renders from it
    (the kit file, DEPLOY.md's tables, `.env.example`) are re-rendered, never
    hand-edited: a variable outside the schema, or a failing env:check, is
    a finding.
    Only docs that exist and this diff made wrong; missing docs nobody planned
    are not a finding. P2 for a small correction, P1 when the doc now leads to
    a launch that does not work. Contract documents too: each line of the
    run report's «Изменённые решения» must be in every document that
    stated the old decision, committed; and code that departs from a
    contract document (an operation, a column, a rule, a screen text) with
    no such line behind it is a decision changed silently — P1.
  Security — for each DECLARED SECURITY REQUIREMENT above, name where the
    combined diff enforces it, or report it unenforced. Read every row as
    cross-unit — the check lives in one unit, the route that bypasses it in
    another. What the whole diff has to show, per requirement:
    - Authentication & session policy: every route the design says is
      protected sits behind the guard some unit added — including a route a
      later unit mounted after the guard unit landed. A route registered
      outside the protected group is the classic seam between two units.
    - Authorization / object-level access: every resource fetch the design
      says needs an ownership or role check performs it, somewhere it cannot
      be skipped. An IDOR at this scope: unit A's use case takes an owner id
      from its caller, unit B's controller hands it the raw path parameter.
      Each such resource also has the Forbidden / NotAuthorized path its Use
      Case declared, with a test.
    - Data classification & PII: fields the SRS or DB schema marked sensitive
      are not logged, not serialized into a response the design never named,
      and not carried into an error message or event payload a different
      unit added.
    - Encryption in transit / at rest: the traffic the design said must be
      encrypted is, and TLS terminates where the design put it — no unit
      quietly added a plain-HTTP hop or an unencrypted client to a store the
      design marked encrypted.
    - Retention & deletion: a delete removes what the design said it removes,
      in the order it stated, across every store — a later unit adding a
      second copy (cache, export, derived table) no delete path touches is
      the usual miss.
    - Input trust boundaries: every input the design marked untrusted
      (upload, webhook body, third-party response) is validated before use,
      on the path units actually call — not only inside the one unit that
      declared the validator.
    - Third-party / integration trust: inbound callbacks verify authenticity
      (signature, timestamp) before any state-changing step runs; outbound
      calls to user-supplied destinations honor the restriction the design
      stated.
    - Rate limiting / abuse resistance: the capabilities the design said to
      throttle are throttled, and no later unit added a second, unthrottled
      entry point to the same capability.
    - Secrets & credential handling: credentials and tokens are stored as the
      design said (hashed, never raw), no secret sits in a config or fixture
      a unit added, and none is echoed into logs or responses.
    - Audit trail: when the design declared a journal, every action it named
      writes one, through the port it named, and nothing the design excluded
      (tokens, bodies, PII) reaches that record or the ordinary log.
    - LLM-specific threats: when the product has an LLM surface, the
      prompt-injection and cross-user-leakage requirements the SRS stated
      hold on the shipped path, including any tool or context a later unit
      wired in.
    An enforcement that is missing everywhere is P0, not P1. When nothing was
    declared upstream, say so plainly — do not verify against invented
    requirements — and still apply Undeclared surface.
  Undeclared surface — separately, report a hole THIS DIFF introduced even when
    no document named the rule it breaks. Severity is decided by evidence, not
    by category: P0 when you can trace the exploit path through shipped lines
    (unauthenticated state-changing route, user value concatenated into a query,
    object fetched by id with no ownership check, secret in a log line,
    sensitive field serialized into a response); P1 for a real weakness in the
    diff with no exploit path yet (non-constant-time token compare, internal
    identifier leaked in an error, a sensitive field reachable only from an
    internal caller); OPEN for anything you cannot ground in a line of this
    diff. DoS / resource exhaustion / unbounded input / missing rate limit or
    quota / generic validation without a named impact are OPEN unless DECLARED
    SECURITY REQUIREMENTS name them — then the Security lens owns them.
    Every P0/P1 here cites file, symbol,
    and the path from entry point to the unguarded operation, and also names the
    SRS or architecture row that should have forbidden it. A weakness in code no
    unit in this run touched is OPEN, whatever its severity would be.
  Code health — compare every row of CODE HEALTH at HEAD with BASE. A row
    worse at HEAD with no reason in the RUN REPORT is a finding: P1 for
    duplicates or a function or file past a threshold this run added or
    grew, P2 otherwise. A surviving mutant is not a finding by itself; a unit
    that parses outside data, calculates, or decides rights or statuses with
    no test for a written requirement is one — on the requirement.
  Критерии готовности — read the DEFINITION-OF-DONE OUTPUT (do not re-run the
    commands): lint/dependency contracts, the end-to-end path, and from the
    diff the invariant and AC coverage. A non-zero exit is P1.
  Cross-unit watch resolution — confirm or dismiss every item listed above;
    none may be left open.

DO NOT REPORT
- A finding that only re-checks one unit's fidelity to its own spec in
  isolation — that already happened in that unit's own review. Report here
  only what needed more than one unit's diff to see.
- A gap the plan or the run report already tracks as future scope.
- A design decision you disagree with — that is OPEN, not a finding.
- A security concern you cannot trace to a line of THIS DIFF, and any weakness
  in code no unit in this run touched — OPEN, for the user. This packet verifies
  a declared baseline and reports what this diff introduced; it is not a threat
  model or a codebase audit.

SEVERITY
  P0  the критерии готовности fails, an invariant or AC has no real coverage
      anywhere, a declared security requirement is unenforced on the shipped
      path, an undeclared vulnerability with a traceable exploit path in this
      diff, or two units contradict each other in shipped behavior
  P1  drift that will confuse the next change (duplicated logic — a rule,
      validation, mapping or computation written twice so the copies can
      diverge in behavior; inconsistent naming for the same concept),
      superseded code left in place, a wiring
      gap, a declared NFR or configuration decision not applied on the
      shipped path, an undeclared weakness this diff introduced with no exploit path
      yet, a doc this run made wrong so that following it no longer launches
      the project
  P2  local quality visible only at this scope, such as a naming inconsistency
      that does not affect behavior, or a type, interface or constant declared
      twice with the same shape (a refactor, not a defect) — recorded, never
      blocks
  P3  nit — recorded, never blocks

LARGE FILES     A diff or a plan over ~25,000 tokens is read in parts: the diff's
                `--stat` head first, then each file's hunks found by
                `grep -n "^diff --git"`; a plan's sections by `grep -n "^#"` —
                each with offset and limit, never the whole file at once.
```

## The report

```
VERDICT           PASS | FIX_THEN_CLOSE | RETURN_TO_UNIT | STOP
FINDINGS          one per line: F<n> | <sev> | <units involved> | <lens> | <what> | <fix>
SIGNAL            none — or one line per signal, only with RETURN_TO_UNIT:
                  WRONG_APPROACH | F<n> | U<n> | <the rule it cannot meet> → <the different solution, one sentence>
DISMISSED         findings ruled out, one line each, and which rule applied
CROSS-UNIT WATCH  each carried-up item: confirmed (finding id) or dismissed (why)
SECURITY BASELINE each declared requirement: enforced at <file:symbol> — or not
                  enforced (finding id); or the single line "none declared upstream"
UNDECLARED SURFACE  each hole this diff introduced: <sev> | <traced path> |
                  <the SRS or architecture row that should have forbidden it>;
                  or "none"
DEFINITION OF DONE   each §5 item: met, with what was checked — or not met
BROWSERS AND DATES   one line each: applied at <file:symbol> — or a finding id
                  — or does not apply, why
CODE HEALTH       each row: BASE → HEAD, not worse — or worse (finding id, or
                  the run report's reason)
DEAD CODE         each detector entry this diff added or left unreferenced
                  (finding id); entries older than this run, as one line
OPEN              doubts about the design itself, for the user
DETAILS           the DETAILS FILE path if you wrote it, or none
```

Verdict rules:

- Any P0 or P1 forbids `PASS`.
- `FIX_THEN_CLOSE` only when every blocking finding is mechanical and fully
  specified (delete, rename, register, remove) — otherwise `RETURN_TO_UNIT`.
- `RETURN_TO_UNIT` names which unit's executor should receive the finding.
- `SIGNAL` says who takes the fix. Without one the unit goes back to the executor
  who wrote it, who fixes most findings in one round; a signal hands it to a
  stronger, dearer one who reads everything anew. `WRONG_APPROACH`: no edit of
  these lines can give what the design asks, the unit has to be built
  differently — you can name the rule this solution never meets and, in one
  sentence, the different solution. Not many findings, a large fix, or a solution you would
  have written differently. In doubt, none: a fix that does not land moves the unit up a round later.
- `STOP` when a blocking finding reveals the plan under-specified an
  interaction between units, or the design itself has a gap.
- Exactly one verdict, no hedging clause attached to it.

Every Cross-unit watch item must resolve to either a finding id or a dismissal
reason. An item left unaddressed is treated as a missed P1, not as silence.

## Re-review

After a round of fixes (`FIX_THEN_CLOSE`, `RETURN_TO_UNIT`), the same
reviewer gets a smaller packet: the round's fix commits, not the run. A
re-review that reads the whole diff again costs the first pass's price every
round and re-opens what was already settled; one that reads the fix alone,
without the findings, cannot say whether they are closed.

```
You re-review the fixes of one round after a full-plan review. You do not
edit, stage, or commit anything. Per finding: resolved or not; then only
what these fixes broke.

PLAN            <path> — the §2 unit map; the re-opened units' «### U<n>.»
                blocks pasted in full
ROUND           <n> — the verdict that opened it: FIX_THEN_CLOSE | RETURN_TO_UNIT

THE FIX DIFF
  <path to a file the orchestrator wrote: `git diff <round base>..HEAD
   --stat` then `git diff <round base>..HEAD -U10`, where the round base is
   HEAD before the round's first fix — saved under
   $(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/. Read it once; grep the
   repository only for a symbol it removed or renamed.>

OPEN FINDINGS  (the ones this round fixes)
  F<n> | <sev> | <units> | <lens> | <what> | <the fix asked> |
       tried: <round k — what changed — what the re-review said>, or "first fix"

CLOSED FINDINGS
  F<n> | <what> | <where it was fixed> — one line each, or "none"

CHECKS AFTER THE FIXES
  <path to the saved output of lint, typecheck, the touched units' tests and
   the plan's §5 commands the fixes can affect, with exit codes>

DESIGN EXCERPTS
  <only the sections the open findings cite, pasted once>

DETAILS FILE
  <absolute path, this dispatch's own, its folder made before the dispatch: $(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/full-review-r<round>.md —
   optional, for reasoning and long evidence beyond the report's fields>

LENSES TO APPLY
  Resolution — for each OPEN FINDING: the fix diff closes it, in the place
    the finding named, with a test when the finding was about behavior —
    or it does not, and why.
  Collateral — what the fix diff itself broke or left: drift with a unit the
    fix did not touch, a removed caller's symbol still used, a test loosened
    to pass, superseded code the fix left behind. Only lines of THE FIX DIFF.

DO NOT REPORT
- Anything outside THE FIX DIFF: the rest of the run was reviewed already.
- A CLOSED FINDING — unless this round's fix broke it again: that is a
  `REOPENED F<n>` line, not a finding, and it stops the rounds.
- A new view of a design decision — OPEN for the user.

SEVERITY
  <the full packet's SEVERITY block, pasted verbatim: this reviewer has not seen that packet>
```

The report keeps the full report's fields that apply — `VERDICT`,
`FINDINGS` (new ones only, each sitting in THE FIX DIFF, numbered on from the
highest F<n> of the run), `SIGNAL` (with `NOT_FIXED | F<n> | U<n> | <what of it
still stands>` for an open finding its fix did not close), `DISMISSED`,
`OPEN`, `DETAILS` — and adds:

```
RESOLUTION        one line per open finding: F<n> resolved — <where> |
                  F<n> not resolved — <what is still wrong>
REOPENED          none — or one line per closed finding this round's fix broke again:
                  F<n> | <the line of THE FIX DIFF that did it> | <what is wrong again>
```

`PASS` only when every open finding is resolved, none is reopened and no new
P0/P1 sits in the fix diff. Any `REOPENED` line makes the verdict `STOP`: two
fixes undo each other, and one more round would only swap them (`pipeline` →
`references/convergence.md` → When to stop, 1).
