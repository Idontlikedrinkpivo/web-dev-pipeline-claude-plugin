---
name: brainstorm
description: >-
  Turns an idea or feature into the business-requirements document (goal, scope, product contract); a clear request
  gets a short confirmation. Use for «давай подумаем», «что строим», «хочу новую фичу». Numbered SRS: srs-writer.
---

# Brainstorm a Feature or Improvement

## First step: the parent session

Before reading the user's materials, the project or any reference of this skill: read `pipeline` →
`references/parent-session.md` → «Which one am I» and do what it says. A session that turns out to be the parent runs
no stage here — it opens this stage in a session of its own, which then reads the materials. A brainstorm
that read the attached requirements first went on to its questions, and no stage sessions were opened.

Brainstorming helps answer **WHAT** to build through collaborative dialogue. The durable output is a **business requirements document** — a lightweight PRD / feature brief: goal, scope, R-requirements, key flows, and acceptance examples, so the SRS and the design after it do not need to invent product behavior, scope boundaries, or success criteria. Numbered FR / NFR / use cases are `srs-writer`'s job, the next reader of this document: a draft shaped like an SRS here gets rewritten there.

This skill explores, clarifies, and documents product decisions. Its document feeds the stage `pipeline` names after this one; numbered requirements, design, and code come later in that chain (Core Principles 3–4).

**Implementation request.** If the user asks to write code, a service, controllers, or tests **now**, decline and name the stage `pipeline` names after this one: code written before the SRS and the design has to invent the behavior those stages settle, and is rewritten when they land. Do not start those skills.

## One document for the customer and the next stage

Before writing or restructuring the business requirements, read `references/business-audience.md`. It owns the customer-facing structure and the non-rendered IDs, provenance and traceability in the same Markdown file; it specializes the presentation rules below without changing product decisions.

## Core Principles

1. **Assess scope first** - Match the amount of ceremony to the size and ambiguity of the work.
2. **Be a thinking partner** - Suggest alternatives, challenge assumptions, and explore what-ifs instead of only extracting requirements.
3. **Resolve product decisions here** - User-facing behavior, scope boundaries, and success criteria belong in this workflow.
4. **Keep implementation out by default** - Libraries, schemas, endpoints, file layouts, and code-level design belong to the design stages after the SRS; keep them out of the dialogue's decisions and the Product Contract unless the brainstorm itself is inherently about a technical or architectural change.
5. **Right-size the artifact** - Simple work gets a compact business requirements document or brief alignment. Larger work gets a fuller Product Contract. Do not add ceremony that does not help the SRS stage (`srs-writer`).
6. **Apply YAGNI to carrying cost, not coding effort** - Prefer the simplest approach that delivers meaningful value. Avoid speculative complexity and hypothetical future-proofing, but low-cost polish or delight is worth including when its ongoing cost is small and easy to maintain.
7. **Do not turn coverage into decomposition** - For software brainstorms, treat named devices, providers, and data sources as coverage requirements, not automatically as separate integration workstreams. Split them only when a shared access path cannot satisfy a named requirement. Leave connector selection to the design stages unless that choice materially changes product scope or behavior.
8. **Keep one coherent work unit per artifact** - When a request contains independently valuable outcomes that can be planned and delivered separately, choose one as the current focus before deep exploration. Preserve how the surrounding work is currently understood without turning tentative future areas into requirements for this plan.

## Interaction Rules

These rules apply to every brainstorm.

1. **Ask one question at a time** - One question per turn, even when sub-questions feel related. Stacking several questions in a single message produces diluted answers; pick the single most useful one and ask it.
2. **Prefer single-select multiple choice** - Use single-select when choosing one direction, one priority, or one next step.
3. **Use multi-select rarely and intentionally** - Use it only for compatible sets such as goals, constraints, non-goals, or success criteria that can all coexist. If prioritization matters, follow up by asking which selected item is primary.
4. **The question is one chat message** — shown as `pipeline` → `references/question-format.md` says: what a person will see, with an example, first; then the real terms with what they mean here, the options, which one you recommend and why, and «Ответьте сообщением: буква или свой текст.» Then stop. The user answers by sending a message. Do not call `AskUserQuestion` or any other question card. This holds for opening and elicitation questions too, not only narrowing. Never silently skip the question. On a visual topic, the Phase 1.3 visual-probe gate comes before this rule.
5. **Use an open-ended question only when the question is genuinely open** - Ask it in the chat with no options when the answer is inherently narrative, when presented options would steer a diagnostic or introspective answer, or when you cannot write 3-4 genuinely distinct, plausibly-correct options without padding. The test: if you'd be straining to fill the option slots, the question is open — ask it open-ended. Rule 1 still applies: one question per turn.
6. **Open-ended questions earn their place only when they're specific enough to elicit a substantive answer** - Apply Rule 5 silently: just ask the question, never narrate the form choice. The question must give the user something concrete to anchor on. Good: *"What's the most concrete thing someone's already done about this — paid for it, built a workaround, quit a tool over it?"* — it names what counts as an answer. Too thin: *"What's your take?"* — nothing to bite into, and framings that imply a short answer ("briefly", yes/no) waste the open question the same way.
7. **A list as input is kept as a ledger** — When the input is a list of tasks, requests or requirements (a release backlog, a stakeholder's bullet list), write it down line by line first, each with its fate: «в релизе», «снят пользователем», «уже сделано», with the reason — in the file `python3 "${CLAUDE_SKILL_DIR}/../grill-me/scripts/ledger.py" open --kind input` names (it says too whether one is already there from this iteration), so a compaction does not lose it, and show it once in the chat. Every «убираю X» and every «остаётся N» updates that file and is recounted against it, and the synthesis summary and the document are checked against it by count before they are shown: an item that silently drops out of a list is the failure this prevents. Close it with the same script's `close --kind input` when the document is committed: it moves to the archive.

8. **Deferring a question continues the stage.** «Запиши в открытые вопросы», «уточним у заказчика», or an equivalent answer defers that decision; it does not ask to pause. Record the question in `open-questions.md` with its context and alternatives, keeping it unresolved; its class is the addressee — `Решить при: <этап>` when the answer names the stage («уточним при макетах»), `Отложено` when none is named, `Блокирует старт · решает: <этап>` (without a stage `Блокирует старт`) when work must not start without the answer; its source is «отложил пользователь, YYYY-MM-DD» (`doc-versioning` → Открытые вопросы) — so that stage reads it at its input and asks the user instead of deciding alone (`pipeline` → `references/decision-changes.md` → Questions addressed to a stage). Then, in the same turn, ask the next material question that can be answered independently. Do not re-ask the deferred question or invent an answer. If no independent question remains, apply the Phase 1.3 exit criteria and continue through the remaining phases, including the synthesis confirmation, document checks and transition questions. A blocking unknown still blocks the relevant step: explain what cannot proceed and ask one concrete question about resolving it or narrowing scope.
9. **A bookkeeping acknowledgement is not a stopping point.** After recording an answer or updating a file, continue the current phase. End the turn only with an explicit question awaiting the user, an explained blocker with the action needed to resume, an explicitly requested pause, or the completed stage's prescribed handoff. «Сохранил OQ-21, всего 21 вопрос» alone is not a complete response. This rule does not authorize the next stage without the transition answer required by `pipeline`.

## Artifact Root

This skill writes one living business requirements document per project, at a
fixed path:
`<repo-root>/documentation/requirements/business-requirements/business-requirements.md`.
The path carries no date and no topic name — the repo already names the project.
Resolve `<repo-root>`
when you first compose a path (run `git rev-parse --show-toplevel`; if that
fails — not a git repo — use the current working directory as `<repo-root>`).
Create that folder if it does not exist yet. There is no config override and
no `docs_root` lookup. Unresolved items go in `open-questions.md` in that same
folder, not in a section of the document.

**The document is unversioned** — a working draft, not a contract; versioning
starts at the SRS. On every write, greenfield or increment: no `version`
or `type` in the frontmatter and no `## Журнал изменений` table; if a
leftover `version`, `type` or changelog is already in the file, delete them
on this write. **A write that changes the text removes `grilled:`**: that
date said the grill covered the old text, and «где я» would read the new
one as grilled too. The grill gate of this run sets it again.

**A feature added to a product that already has a business requirements document
is an increment.** Read the `doc-versioning` skill: keep the existing path,
edit in place, extend the R namespace with unused numbers, set `updated:`
to today. Do not write a second business requirements document for the same
product — the resume path below is the mechanism.

## Feature Description

The **feature description** is the input this skill was invoked with — what to explore, present in the current prompt or conversation, whether the user provided it directly or a calling skill passed it.

**If no feature description was provided, ask the user** in one open question: «Что хотите обдумать? Опишите задачу, проблему или улучшение — своими словами, как есть.»

Do not proceed until you have a feature description from the user.

**Session-settled decisions.** The invoking conversation, or a distilled brief passed as invocation input — from the user or a calling skill — may carry decisions already examined-and-chosen. Read `references/settled-decisions.md` before classifying conversation-carried decisions — it carries the settlement test, the two provenance classes, the annotation shape, and capture rules. Skipping the classification fails in both directions: re-asking a decision the user already made, or promoting an unexamined assertion to settled.

## Execution Flow

### Phase 0: Resume, Assess, and Route

#### 0.1 Resume Existing Work When Appropriate

This resume scan needs `documentation/requirements/`, so it applies only to a repo-backed run. If there is no git repository, skip the scan and continue.

In a repo-backed run, if the user references an existing brainstorm topic or document, or `documentation/requirements/business-requirements/business-requirements.md` or an outline of it (below) already exists:
- Read the document.
- Ask before resuming, one question per Interaction Rule 4:

  ```text
  **Вопрос 1 из 1. Продолжить готовые бизнес-требования или переписать их**

  В проекте уже есть бизнес-требования «<название>» (<дата>): <одна строка —
  что в них решено, например «бронь переговорных для резидентов, оплата
  картой»>. Новая задача <ложится в них / меняет их — одной строкой>.

    A. Продолжить — дописать к ним новое; решённое остаётся, как есть.
       (рекомендую)
    B. Переписать — разобрать продукт заново; старый текст заменяется.

  Рекомендую A: <почему, одной строкой>.

  Ответьте сообщением: буква или свой текст.
  ```

  There is one document per product (Artifact Root), so «заново» rewrites that file; it never starts a second one.
- An outline waits in `.pipeline-work/outline/brd.md` — the last run stopped at the pictures, whether or not the document exists: no question, go on by `diagrams` →
  `references/picture-first.md` → Coming back to it.
- If resuming, summarize the current state briefly, continue from its existing decisions and outstanding questions, and update the existing document instead of creating a duplicate.

#### 0.1a What Earlier Versions Left

In a repo with `documentation/plans/`, run `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/project_memory.py" "$PWD"`: the project's lessons, the last summary's escaped defects, manual fixes and promises, and what was noticed after the release. Without it a version repeats trouble the previous one already paid for. How to use each part is `pipeline` → `references/project-memory.md` → Reading it at a version's start; what matters here:

- The waiting rows of «Найдено после выпуска» are a list as input (Interaction Rule 7). Unless the script says «уже спрошено в <version>», ask which of them this version takes before any question about the new wish: they decide how big the version is. Open that reference → Found after the release first: it holds the question's text and how the answer is written into the file, and an answer left in the chat is asked again by `plan`.
- A promise of the last version is raised as a scope question, not written in as a requirement.
- A lesson decides what you ask and when. The closing report names the ones taken into account and the ones that do not concern this version; nothing was recorded → «прошлых уроков нет», and the dialogue goes on.

#### 0.1b Classify Task Domain

Before proceeding to Phase 0.2, classify whether this is a software task. The key question is: **does the task involve building, modifying, or architecting software?** -- not whether the task *mentions* software topics.

**Software** (continue to Phase 0.2) -- the task references code, repositories, APIs, databases, or asks to build/modify/debug/deploy software.

**Not software, or no brainstorm needed** -- the idea is about something other than building software (this skill writes software requirements only: say so in one line), or the input is a quick-help request, error message, factual question, or single-step task. Help directly in the chat, without phases or a document.

#### 0.2 Assess Whether Brainstorming Is Needed

Requirements are already clear when the opening gives specific acceptance criteria, points to existing patterns to follow, describes the exact expected behavior, and has a constrained, well-defined scope.

When they are clear:

1. Confirm your understanding briefly and offer concise next-step options instead of a long brainstorm.
2. Skip Phases 1.1 and 1.2.
3. Still classify the tier in Phase 0.3 — the tier, not the clarity, decides the Phase 2.5 path, so a clear Standard or Deep opener still gets the full confirmation.
4. Go to Phase 1.3 if something is still open, otherwise straight to Phase 2.5.
5. Write a short business requirements document only when a durable handoff to the SRS stage (`srs-writer`) or later review is worth having (Phase 3 decides).

#### 0.3 Assess Scope

1. **Classify the tier** from the feature description plus a light repo scan:
   - **Lightweight** — small, well-bounded, low ambiguity
   - **Standard** — normal feature or bounded refactor with some decisions to make
   - **Deep** — cross-cutting, strategic, or highly ambiguous

   If the tier is unclear, ask one targeted question, then proceed.
2. **Run the coherent-work gate.** Look for more than one independently plannable product outcome: each has its own user value or acceptance boundary and could ship without the others. Shared actors, one end-to-end outcome, or coverage across named devices/providers do not by themselves justify a split. Keep the work together when the outcomes cannot be independently useful or validated, or when separating them would force this Product Contract to invent the missing shared behavior. When the gate finds several areas:
   1. Propose a plain-language breakdown. State only relationships supported now: which areas depend on or enable others, share a product rule, or can proceed independently.
   2. Ask which one area this brainstorm owns. If the user already chose one, carry it forward instead of asking again.
   3. Make that area the sole source of Requirements, Flows, and Acceptance Examples. Other areas stay contextual candidates, not scope.
   4. Keep the broader picture for Phase 3's **How This Work Fits Together** section. Mark tentative relationships as tentative; later brainstorms may revise, split, merge, or discard them.
   5. Name the current area in the Goal Capsule objective and say the surrounding areas are not active scope.

   The gate narrows the active artifact. It does not create a parent plan or a roadmap.
3. **For Deep, pick the sub-mode** — whether the brainstorm inherits product shape or must establish it:
   - **Deep — feature** (default): primary actors, core outcome, positioning, and primary flows are already established in the product or repo. The brainstorm extends or refines within that shape, with the current Deep behavior unchanged.
   - **Deep — product**: any of those is materially unresolved, including positioning against adjacent products. Existing code lowers the odds but does not rule it out — a half-built tool with ambiguous shape is still product-tier. Product tier adds Phase 1.2 questions and Product Contract sections.
4. **Check the two tripwires.** Each one only loads a reference now; the reference decides when its offer fires, so do not fire anything here.
   - **Visual** — the feature is inherently visual or spatial: drawing/canvas tools, annotation behavior, visual editors, UI layout or navigation, interaction states, charts, diagrams, animation, maps, timelines, spatial flows (strong signals: freehand vs constrained drawing, layout comparisons, state/flow placement). Read `references/visual-probes.md`.
   - **Unfamiliarity** — the user says they lack working knowledge of the territory ("I know nothing about X", "never touched the auth modules", "I don't know what I should be asking"). Read `references/blindspot-pass.md`.

#### 0.4 Surface the Workflow Spine

1. Skip this step for Lightweight.
2. For Standard and Deep, look for the task-tracking tool (`TaskCreate`; in Claude Desktop the app's own plan tool, `update_plan`, when the session has it). If tools load on demand, search for it with `ToolSearch` before concluding there is none — unless the app says its tool is not to be searched for.
3. Found one: read `references/task-spine.md` and create the five-task spine it defines — here, not earlier, because the tier is unknown until 0.3.
4. Found none: continue without simulating a task list in chat — a list the user cannot tick off is noise.

The list is a view for the user; it never changes what a phase requires.

### Phase 1: Understand the Idea

#### 1.1 Existing Context Scan

Scan the repo before substantive brainstorming. **Lightweight:** search for the topic, check whether something similar already exists, and move on.

**Standard and Deep:**

1. **Constraint check (inline).** Use the project's active instructions and conventions already in your context. Use `CONCEPTS.md` terms if the project has one — in dialogue, approaches, and the Product Contract.
2. **Create the scratch directory:** `bash "${CLAUDE_SKILL_DIR}/scripts/scratch_dir.sh" <run-slug>` with a short unique slug; keep the absolute path it prints — the private folder the dossier is saved in.

3. **Dispatch the grounding scout:** `code-explorer` through `executor-catalog` (`subagent_type: "dev-pipeline:code-explorer"`, no `model` — the agent file holds it). Not `Explore` or `general-purpose`, and not the session doing the scout's reads itself: a missing agent is a stop, per the catalog's Dispatch contract — the user installs or updates the `dev-pipeline` plugin. With background dispatch, go on to Phase 1.2/1.3 **without waiting** — the scout runs during the user's think-time on the opening questions. The scout is read-only, so it returns the dossier as its reply and the session saves it. Scout prompt:

   > Gather grounding for a requirements brainstorm about **{topic}** in this repo. Search first with the native file-search and content-search tools, then read targeted sections — budget ~20 reads, preferring ranges over whole files. Find: whether something similar already exists, the most relevant existing artifacts (brainstorms, plans, specs, feature docs), adjacent examples of similar behavior, and the current state of anything the topic would touch (tables, routes, config, dependencies). Reply with a **grounding dossier**: first a gist of 3-5 lines saying what it holds, then at most 150 lines of verbatim quotes and short code snippets, each with a `file:line` pointer. Extraction only — quote what the repo says; do not interpret or propose. If the topic has little footprint, return less rather than padding. Do not write files.

4. **Save it, carry only the gist.** Write the reply to `{scratch-dir}/grounding.md` with the Write tool as it came, so a compaction does not lose it, and keep only its gist in the dialogue. Read the dossier on demand — when the user challenges a claim or an approach needs grounding. It is a verified quote-sheet, always cheaper than re-scanning raw files. If Phase 2 needs it and the scout has not returned, wait for it then.
5. If the scan and scout surface nothing relevant, say so and continue.

Two rules govern technical depth during the scan, for every tier and topic:

- **Verify before claiming.** When the brainstorm touches checkable infrastructure (database tables, routes, config files, dependencies, model definitions), read the source to confirm what exists. A claim that something is absent — a missing table, an endpoint that does not exist, a dependency not in the project's dependency manifest, an unsupported config option — must be verified against the codebase; otherwise label it an unverified assumption.
- **Defer design decisions to the design stages.** Schemas, migration strategies, endpoint structure, or deployment topology belong to the schema, API, architecture and deploy stages after the SRS — unless the brainstorm is itself about a technical or architectural decision, in which case they are its subject.

#### 1.2 Product Pressure Test

Before generating approaches, find the rigor gaps in the user's opening. This is your own analysis, not a checklist shown to the user.

1. Read `references/product-pressure-test.md` and take the lenses for the Phase 0.3 tier (Lightweight / Standard / Deep / Deep-product).
2. Read the opening against them and list only the gaps that actually exist. A fuzzy opening may earn three or four; a concrete, well-framed one may earn zero.
3. Do not count a session-settled decision as a gap — it is already probed. Spend the scrutiny on unexamined assertions instead, so each gets its one examination here rather than being re-litigated downstream.
4. Carry the list into Phase 1.3, which fires each gap as a probe.

#### 1.3 Collaborative Dialogue

Follow the Interaction Rules above: one chat question per Rule 4. **Before each question, check two gates:**

- **Blindspot gate — before the first substantive question into flagged territory.** If the Phase 0.3 unfamiliarity tripwire fired, fire the blindspot offer from `references/blindspot-pass.md` first. Questions about the user's own problem, users, and evidence proceed normally — the gate is territory-scoped. It also arms mid-dialogue without a tripwire: when two consecutive answers show the user *cannot evaluate* the question's substance — not merely has not decided — read the reference and offer the pass then. The offer is one chat question per Rule 4; never silently switch into teaching.
- **Visual-probe gate — before the first shape decision.** If the Phase 0.3 visual tripwire fired, then before raising any decision about shape, behavior, state, layout, flow, or a diagram, fire the text-vs-visual offer from `references/visual-probes.md`. Check it against the decision you are about to raise (offer unless this decision has already been through the gate), not against a "pending gate" remembered since 0.3. It takes precedence over Interaction Rule 4: do not raise the shape decision until the user has declined visual. **An ASCII preview or text mockup inside the choices does not satisfy the offer** — that is the shortcut this gate exists to stop. The offer is one chat question; the reference owns its wording, the cheapest-probe build, helper invocation, and the display-only feedback contract.

**Then work the dialogue:**

1. Ask what the user is already thinking before offering your own ideas — it surfaces hidden context and prevents fixation on AI-generated framings.
2. Start broad (problem, users, value), then narrow (constraints, exclusions, edge cases).
3. Fire each Phase 1.2 gap as its own direct, **open-ended** probe — one probe per gap. A menu would signal which kinds of evidence count and let the user pick instead of producing; an open probe forces real observation or surfaces real uncertainty. The reference's "when present, ask…" line is the probe; phrase it per Interaction Rule 6. Spread the probes across the conversation, interleaved with narrowing moves, and probe every gap before Phase 2. Do not fire them back to back at the start: a pre-flight gauntlet of five hard questions reads as an exam, and the answers get shorter and vaguer with each one.
4. When the attachment gap is present (judged from the opening), make it the last probe before Phase 2 — even if narrowing already produced a shape, because its job is to pressure-test the framing Phase 2 would otherwise inherit.
5. When a probe's answer shows genuine uncertainty, record it as an explicit assumption in the Product Contract instead of dropping the probe.
6. Throughout: clarify the problem frame, validate assumptions, ask about success criteria, and make requirements concrete enough that the SRS stage (`srs-writer`) will not invent behavior. Surface dependencies only when they materially affect scope. Resolve product decisions here; leave technical choices to the design stages. Bring ideas, alternatives, and challenges instead of only interviewing.
7. **Integration check, before exiting.** Combine what the user has said and look for non-obvious consequences one-question-at-a-time dialogue hides: user-stated X plus user-stated Y plus your default Z ("if mute lives on the rule AND we don't warn on delete, then rule-delete silently loses pause state"). Probe each genuine combination effect now, open-ended, one probe each. Phase 2.5's call-outs are a safety net for residuals (silent agent inferences, pre-loaded contexts with no dialogue), not a punt list for consequences you could ask about now.

**Exit Phase 1.3** when all of these hold, or the user explicitly wants to proceed:

- the primary actor/user is identified or marked unknown;
- the desired outcome is stated;
- the in-scope and out-of-scope boundaries that matter are known;
- success criteria or acceptance signals are known or recorded as assumptions;
- every Phase 1.2 gap has been probed or recorded as an assumption;
- no integration-check question is pending.

A session-settled decision counts as already-probed toward every clause — never re-ask it.

**Example — one Standard-tier turn.** The opening was "поддержку будят ночные уведомления, надо дать их глушить"; the counterfactual gap was already probed (open question, no card: «Что поддержка делает сегодня, когда пинг приходит в 3 ночи — выключает телефон, отписывается от канала, терпит?» → «выключают звук у всего Slack»). The next turn narrows:

```text
**Вопрос 1 из 4. Что глушим: одного человека или один канал**

Сейчас в 3 ночи пинг из канала #support-alerts будит всю поддержку
разом: у каждого звенит телефон.

  A. Человека — каждый сотрудник сам выключает себе всё на ночь;
     дежурный тоже может выключить и пропустить аварию.
  B. Канал — пауза ставится на правило уведомлений канала и действует
     на всю команду; остальные каналы звучат как раньше. (рекомендую)

Рекомендую B: будят не одного человека, а всю поддержку, и решать
это настройкой каждого по отдельности — значит пропустить дежурного.

Ответьте сообщением: буква или свой текст.
```

The user answers with a message. That answer becomes "Per-channel over per-user" in the example summary of `references/synthesis-summary.md`. Do not open a question card.

### Phase 2: Explore Approaches

1. **Decide whether there is a choice.** If one approach is clearly best and alternatives are not meaningful, state the recommendation directly, with why, and go to step 7. Otherwise prepare **2-3 concrete approaches** from the research and conversation.
2. **Make them different.**
   - Use at least one non-obvious angle — inversion (what if we did the opposite?), constraint removal (what if X weren't a limitation?), or an analogy from another domain. The first approaches that come to mind usually vary along the same axis.
   - Apply the anti-genericness test: an approach that would appear in a generic listicle for this problem category gets sharpened against the grounding dossier or dropped.
   - At product tier, approaches differ on *what* is built (product shape, actor set, positioning), not *how*. Implementation variants belong at feature tier.
   - When useful, add one higher-upside challenger: the adjacent addition or reframing that most increases usefulness, compounding value, or durability without disproportionate carrying cost. Present it beside the baseline, not as the default. Omit it when the work is already over-scoped or the baseline is clearly right.
3. **Keep the granularity at mechanism / product shape, not architecture.** Name mechanism-level distinctions ("pause as a rule property" vs "pause as an event filter" vs "pause as a separate entity") and product-relevant trade-offs (plan-tier coupling, complexity surface, migration difficulty). Do not name column or table names, file paths, service classes, JSON shapes, or method names — those belong to the design stages after the SRS, and bringing them forward forces architectural decisions on this phase's intentionally shallow research.
4. **For each approach, give:** a 2-3 sentence description, pros and cons, key risks or unknowns, and when it is best suited.
5. **Visual differences.** If the approaches differ spatially, behaviorally, or visually enough that prose would be slower or lower-fidelity, go through `references/visual-probes.md` before presenting them. If the Phase 0.3 tripwire fired and no shape decision has been through the gate yet, the offer fires here. The visual path is opt-in and display-only; text remains a first-class path.
6. **Present all approaches first, then recommend** and say why — a recommendation before the user has seen the alternatives anchors the conversation. Prefer simpler solutions when added complexity has real carrying cost, but do not reject low-cost, high-value polish just because it is not strictly necessary.
7. When relevant, say whether the choice reuses an existing pattern, extends an existing capability, or builds something net new.

### Phase 2.5: Synthesis Summary

The scoping synthesis is the user's last chance to correct scope before the document lands — shaped like what two product collaborators confirm before writing a PRD, not a comprehensive audit and not a one-line preview.

1. **Read `references/synthesis-summary.md` before composing anything.** It owns the two-stage shape, the section keep tests, the bullet budget, the anti-patterns, soft-cut, and routing into the document body; none of that is in this file. Composing from memory reliably produces the known failures: the internal three-bucket draft pasted into chat, implementation detail leaking into the synthesis, the proposal pitch.
2. **Let the reference pick Path A or Path B.** Path A (announce, no confirmation) is **only** Lightweight with no blocking question fired; every other case, including a richly pre-loaded Standard/Deep opener that needed no dialogue, is Path B with an unconditional confirmation. Do not decide the path from memory.
3. **A Standard or Deep scope with a document to follow: the pictures first.** Read `diagrams` → `references/picture-first.md` and follow it: who can do what,
   and each piece of work that passes between roles, are drawn from an outline and shown right above the synthesis, so that one «да» covers both. It names
   the cases with nothing to draw or to agree on.
4. **Compose and present** per the reference. Session-settled decisions — common in rich-context Path B openers — render as `Уже решено:` lines, never as questions or call-outs.

This phase runs for every tier, including Lightweight.

#### 2.6 Claim Verification (inside the Path B confirmation wait)

A fresh-context verifier replaces self-grading: the author confirming its own claims is anchored, and the verifier never saw the dialogue.

1. **Skip** when Path A fired, or when the document will make no checkable claims.
2. **List the checkable claims** the Product Contract will assert, one line each: absence claims ("no retry logic exists"), references to specific files, config, or dependencies, anything the SRS or the design would build on.
3. **Dispatch `code-explorer`** through `executor-catalog` at the same moment the Path B confirmation question goes up, so it runs during the user's think-time. Same dispatch as the scout (`subagent_type: "dev-pipeline:code-explorer"`, no `model`). Pass the claim list, the grounding dossier path if one exists (the path, not its contents), and this instruction: verify each claim directly against the codebase — budget ~15 targeted reads — and return a per-claim verdict: **confirmed** (with `file:line`), **refuted** (with the contradicting evidence), or **unverifiable**.
4. Do not block the confirmation question on the verifier.
5. **At Phase 3,** correct refuted claims before writing and label unverifiable ones as explicit assumptions.
6. A missing agent is a stop, as for the scout. A verifier that returns nothing usable is dispatched once more; claims still without a verdict are written as explicit assumptions — the session does not verify them on its own model.

### Phase 3: Capture the Business Requirements Document

Write or update a business requirements document only when the conversation produced durable decisions worth preserving — see `references/brainstorm-sections.md` "Decide whether a doc is warranted at all" for the criteria and the bug-fix stress test. Skip document creation when the user only needs brief alignment and the decisions can flow downstream (a commit message) without a brainstorm artifact in the middle.

When a doc is warranted, compose it using:

- `references/brainstorm-sections.md` — section contract (business requirements document contract, Product Contract hard floor, include-when-material catalog, agency rules, ID conventions).
- `references/business-audience.md` — read it **now**: the default customer-facing structure, topic-local generated question blocks, examples and readability checks.
- `references/markdown-rendering.md` — read it **now**, before composing: it defines how the sections are presented, and composing without it produces drift the section contract alone cannot prevent.

An agreed outline exists (`.pipeline-work/outline/brd.md`) — its table «Кто · Что может» and its flows go into the document
word for word, with the embed lines under them (`diagrams` → `references/picture-first.md` → The document).

Session-settled decisions land in the Product Contract's Key Decisions section carrying their `session-settled:` annotation (shape in `references/settled-decisions.md`), so the SRS and the design stages can inherit the label into their own decision entries.

**Language.** Write the document in Russian. Do not translate cited tokens.
Frontmatter keys stay as specified. Visible headings and labels follow `references/business-audience.md`; semantic section markers preserve downstream discovery.

**Write tight.** A section being material is not license to pad it. Hold every kept section to the prose-economy discipline in `references/brainstorm-sections.md`: lead with the decision or outcome, one idea per sentence, a requirement is intent plus at most one qualifier, defer forks to `open-questions.md` beside the file rather than specifying both arms, resolve superseded text in place rather than stacking strata. The same holds for chat output: keep the facts, tradeoffs, and caveats the next decision needs; trim introductions, repetition, and optional background first.

**As is** — from `upgrade-docs`, for a running system without business requirements: draft the document from the
code and the project's own documents (`upgrade-docs/references/as-is.md`) — the goal, the users and the scope the
system serves today — instead of discovering them in dialogue, then the grill gate as usual; no iteration is opened.

**Be in the iteration** — the document is committed on the iteration's branch, never on `main`: reuse the open one, or open it as `pipeline` → Service version says (it owns the steps, the number's question and the script's exits). The uncommitted document is safe to write before or after: the branch carries it.

Write to `documentation/requirements/business-requirements/business-requirements.md` (folder, increment, and the no-`version` / no-changelog rule are in Artifact Root). A new project — `documentation/` did not exist when this stage started — also runs `python3 "${CLAUDE_SKILL_DIR}/../upgrade-docs/scripts/project_format.py" born .` and commits `documentation/.dev-pipeline.json` with the document (the script's `born` line says why). Title is `<Name> - Business Requirements` (matching the H1; no conventional-commit prefix). Keep the doc light and standalone-readable: a Goal Capsule (objective, product authority, open blockers) and the Product Contract. Do **not** emit a Goal Launch Block or Reader Index. See `references/brainstorm-sections.md` — which owns the artifact content rules, including repo-relative file paths inside the doc.

**Ready for SRS Check.** Refresh question includes with `scripts/question_projection.py` and validate with `--check` when present. Run the customer-readability check in `references/business-audience.md`; unresolved product decisions must stay visibly unresolved. After writing the actual file, run the four checks in `references/brainstorm-sections.md`: Complete, Consistent, Focused, and Usable by the SRS stage. Fix failures in place when the correction preserves settled intent, then rerun the failed checks. If a correction would choose or change product behavior or scope, ask one targeted question, update the artifact after the answer, and rerun the checks. Do not declare the artifact written or enter Phase 4 while any check fails. When confirming in chat after the pass, report the artifact with its absolute path so the reference is clickable.

#### Grill gate — after the business requirements document, before the closing summary

The document is written first, then interrogated. A written Product Contract is something the user can falsify; a dialogue still in flight is not. Commit the document at once, before any gate (`pipeline` → Commit each document). Ask before the gate, per `pipeline` → "Asking before a transition". Skip: do not run `grill-me`, do not set `grilled:`, say so in the closing summary, and go on to it. Stop: commit the gate's result (below), then end the turn. Run:

1. **Run `grill-me` on the written document.** Load that skill (Skill tool, or read `grill-me/SKILL.md`) and follow it. Do not summarize it and do not invent a shorter interview.
2. **The frontier decides the length, not a quota.** This phase already ran the pressure test and the blindspot pass, so a run that settled everything cleanly has an empty frontier and the gate closes in one turn. That is a pass, not a skipped gate.
3. **Apply what the grill reversed** in this same document, by `grill-me`'s rule (When a pipeline stage invoked this file → the reversals), and each deferred question as an `open-questions.md` row classed by its addressee (`grill-me` → The ledger). Re-run the Ready for SRS Check over anything the grill changed.
4. **Record it in the frontmatter** — `grilled: YYYY-MM-DD` — so a later session can tell the gate closed without replaying this conversation. See the `doc-versioning` skill for the field.

**The pictures after the gate.** Agreed before the document — compare them with it once more: the grill may have changed a role, an action or a
step (`diagrams` → `references/picture-first.md` → The document, step 4). Not agreed, and the document has a table «Кто · Что может» or work that
passes from one role to another — send `diagram-artist` now (`diagrams` → Dispatch). Either way before the commit below, which carries them. The
user stopped at the gate's question — the next session does it.

A paused run that never reached a document skips this gate: there is nothing settled to interrogate. Say so in the pause summary.

**Commit the gate's result** on the iteration's branch once the gate closed, was skipped, or the user stopped at its question: the document and its `open-questions.md` as the gate left them, with the subject `docs: бизнес-требования · допрос: прошёл | пропущен | не запускался` (`не запускался` — the user stopped before answering the gate's question). A gate that changed nothing is committed all the same, with `--allow-empty --only`: «где я» reads its result from the subject. The site is built by the plugin's hook from the first document, so on a new project it exists by now too: wait for its rebuild first (`docs-site` → `rebuild.py . --wait`) and stage `documentation/_web-docs` with the document — `git status` shows it. Nothing of this stage stays uncommitted when the next one is offered.

### Phase 4: Closing Summary

Once the business requirements document is written and its grill question has been answered (or the run ends without a document — brief alignment only), display a closing summary.

After the grill ran, the summary includes what it changed; after a skip, it says the grill did not run. Then read `pipeline` and ask about the stage its table names after this one, per "Asking before a transition". A run with no document to grill asks about that stage the same way. Do not list every remaining stage, do not skip past it (Core Principles 4), and start it only on a yes — to this question, or to questions only at forks and stops for the whole iteration, which that section reads.

Use absolute paths for chat-output file references — relative paths are not auto-linked as clickable in most terminals.

When a document was written, display:

```text
Бизнес-требования записаны.

Документ: <absolute path to the business requirements document>
Коммит: <short sha> на iteration/<version>

Главные решения:
- [Решение 1]
- [Решение 2]

Уроки прошлых версий: [«учтены — У-n (как)»; «не про эту версию — У-n» | «прошлых уроков нет»]
Допрос: [что он изменил | «вопросов не осталось — допущений нет» | «не запускался — пропущен по вашему выбору»]
```

If the user pauses with open items still unresolved, display:

```text
Обсуждение приостановлено.

Документ: <absolute path to the business requirements document>  # omit line if no artifact was created

Осталось решить:
- [Вопрос 1]
- [Вопрос 2]

Продолжить: /dev-pipeline:brainstorm — разговор начнётся с этого документа.
```

When no document was warranted (brief alignment only), skip the «Документ:» line and summarize the decisions reached in the conversation instead.
