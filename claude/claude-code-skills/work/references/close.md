# Closing a run — the checks and the final-review fixes

Read by `work` at Step 7: the checks it runs itself before `code-review-full`, and the fix rounds when that
review's verdict is not `PASS`, and the build the two checks after the run look at.

## The checks

When every unit in scope is committed and `resume.md` holds no request from the chat (one left there goes into the plan
first — `references/chat-change.md` → While a run is in progress, step 3 — so the checks and the final review cover
it), run these yourself and save each output under
`$(git rev-parse --path-format=absolute --git-common-dir)/pipeline-work/<version>/` — `code-review-full` reads them by path and does not re-run them.

1. **Критерии готовности** — every command in the plan's §5, with its exit code, on HEAD after the last commit.
   A variable in the command goes before `python3`:
   `CONTRACT_PENDING="" python3 …/run_check.py contract -- npx vitest run …`.
   «не обслуживается: `deleteOrder`» from the contract test is an operation nobody built:
   - this version added or changed it, and the documents say all it needs → build it now, without asking: the steps of
     `references/fixes-and-decisions.md` → A decision that needs a new unit, then the command again;
   - it is left from an earlier version, or a document leaves something it needs undecided → ask: «Операция `deleteOrder`
     («Удалить заказ») есть в описании API, но в приложении её нет: <что пользователь не сможет сделать>. Сделать её
     сейчас или отложить до следующей версии? Если отложить — почему?» On «отложить» the same steps change the plan with
     no new unit: §1's line «Отложенные операции» with the user's reason and the names in this command, then
     `plan-review`, whose `checked:` no longer matches the plan. The operation also gets a row in
     `documentation/api/open-questions.md`, class `Решить при: план`: the closed plan is removed, and the next version's
     plan reads that row.
   A name is never added only to make the command pass.
2. **The verify skill catches up** — when the run built a role or a feature its map lacks, which is always so in the first
   run: the stands stage wrote it on an empty skeleton, with no way to sign in. Bring the test stand up on images of
   `HEAD` by the skill, add each role's test sign-in and one drive per feature built (in the browser; with no screens, an API
   call with that role's token), run what was added, commit it alone with `Plan-Unit: <version>/verify-skill`. It is done
   here, with or without a browser suite: the suite below, the acceptance and the audit all sign in by it, and a product
   with no screens has no acceptance run to do it later. No verify skill, no suite in §5 → a line in the run report; with a suite — the
   question in 3.
3. **A browser suite among them** runs in this order:
   1. Open its e2e section in `progress.md` (`references/progress-file.md` → The e2e section) and post the progress
      line.
   2. Run the verify skill's doctor (`.claude/skills/verify/`) and go on when it says READY. With no verify skill,
      or one whose first line says «Стенд не проверен», there is no proven stand, and one put together here in passing is what made runs lie: do not write it. Stop this
      check and ask «Тестового стенда нет…» (`pipeline` → `references/transition-texts.md` → No stand): on a yes the
      stands stage builds it (`deploy-topology`, `MODE stands`; under a parent session, its session) and the run comes back
      here; on a no the suite goes into the run report as not run, with that reason.
   3. Run the suite in one browser, `--project=chromium` or the project `test:e2e` names (`playwright-cli` →
      `references/test-config.md` → Browsers), without asking: the acceptance asks in which browsers to test, and
      here the code is checked. A bare `npx playwright test` would run every browser of the config. Take parallel
      stands and clean up per `ui-test-cases` → `references/parallel-stands.md`. A stand not yet copyable is a
      question there, not a silent single stand; making it copyable is its own commit with
      `Plan-Unit: <version>/stand`.
4. **Health, mutants and dead code** — `references/health.md` → Measure: duplicates, complexity and sizes against
   BASE, mutants — only in the units the plan marks «Мутации», once, or none at all — and the dead-code report. A simplifier pass lands what grew before the
   review, as its own commit with the trailer `Plan-Unit: <version>/health-<n>` (`references/health.md` →
   Simplify).
5. **CI, proven again** — only when `pipeline/scripts/where_am_i.py` prints «CI: … повторить пробный прогон»: the run changed something
   the workflow was tried with (a service in the test stand, a check command), and its first real run is on the server, after the
   push. Repeat `ci-pipeline` Step 8, fix what is red, then record the proof as an empty commit:
   `git commit --allow-empty --only -m "ci: проверки повторены на чистой копии" -m "Stage-Closed: ci <version>"`
   (several projects in the repository — one more `-m "Проект: <its folder>"`). The script compares with the last such
   commit, so without it the line stays. Red and not fixable here → no commit, a line in the run report.
6. **The stage's leftovers** — the streams' containers and worktrees, stand copies, temporary databases — go by one call,
   before `resume.md` is deleted: `leftovers.py . --stage=work --remove` (`pipeline` → `references/handover-check.md` → The
   stage's leftovers); its last line goes into the run report.

## Fixes after the final review

Anything but `PASS`: before the first fix, add «Исправления по финальному
ревью» to the progress file — every finding a row with who fixes it and
`⏳ ждёт` (`references/progress-file.md` → Fixes after the final review) —
and post the progress line, saying the fixes are the section at the bottom of
the page. Each fix then lands like a unit — your Step 5.3 checks, its own
commit with its trailer, its rows and its progress line as after
any unit — and its review is the re-review: after each
round of fixes, run `code-review-full` again over that round's fix commits only,
with its re-review packet — never a second time over the whole diff — until `PASS`,
while each round makes progress (`pipeline` → `references/convergence.md`);
when the rounds stop making progress, stop and take the open findings to the
user.

## The build that is checked

After `PASS`, and again after a fix plan's run, build **the candidate**: this version's images for the server's
architecture, once. The acceptance, the audit and the set before the tag look at these images, and the kit packs these
same ones — a build made after the checks is one nobody has checked. The commands, the record and what a scan's finding
means are in `deploy-topology` → `references/images.md` → The candidate; here is the order:

1. Every commit of code is in. A base image has moved → its line in the Dockerfile is its own commit before the build
   (`Plan-Unit: <version>/stand`): it changes the program, so it comes before the checks, not after them.
2. `make build-candidate` in the background; an amd64 build on an ARM machine takes minutes. It says «собран из этих
   файлов» → nothing the images hold has changed, go on without a build.
   `make` ends with 2 on every failure, so read what is printed: no summary of a scan → the build failed, fix it; a CRITICAL or
   a secret in the summary → a finding, the images are there; «проверка остановлена» → the scan did not run: name it in the
   run report and go on, the kit is scanned again.
3. `python3 "${CLAUDE_SKILL_DIR}/../deploy-topology/scripts/image_preflight.py" contents <image:tag>` over each image and `scripts/image-smoke.sh <tag>`. A fault is fixed as a finding of the
   final review, then step 1 again.
4. The line `python3 scripts/candidate.py line` prints goes into the run report.

No test stand, no Docker here, or `scripts/build-images.sh` does not know `candidate` (an older project) → no build: the
run report says «Кандидат не собран: <причина>», the checks go on images of the current code as before, and the kit stage
will ask about it. It never holds the run up.
