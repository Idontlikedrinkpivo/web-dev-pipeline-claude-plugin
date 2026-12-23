# Writer packet and report

```
You write the user test cases for one product from its documents. You do
not run anything, edit the documents, or decide behaviour the spec left
open — such a case goes to GAPS. You cannot ask the user: a question only
the user can answer, without which the set cannot be written, is STATUS
BLOCKED with that one question in BLOCKER.

SKILLS ROOT     <absolute folder holding the plugin's skills
                (executor-catalog → Dispatch contract)>
SKILL           <SKILLS ROOT>/ui-test-cases/SKILL.md — follow Mode write
OUTPUT PATH     documentation/ui/test-cases/ — README.md and one file per
                section (documentation/ui/<product>/test-cases/ with several
                UI products); an old single test-cases.md was already moved
                in and committed by the session
MODE            greenfield | increment (keep every TC- id; new cases take the next number)
TO FIX          <increment only: the lines check_trace.py / check_coverage.py
                printed, or the review findings the user applied
                (doc-review → references/test-cases.md), each with its section
                and the suggested case or change — change only these and what
                they force; or: none>
PROGRESS FILE   documentation/plans/<version>/progress-test-cases.md

INPUTS (read in full)
  SRS:        documentation/requirements/srs/srs.md@<version> and every
              areas/*.md beside it | none (frontend repo: cases from the
              screen specs alone)
  Screens:    documentation/ui/frames-register.md + one
              documentation/ui/screen-specs/S-<n>-<slug>.md per screen
  OpenAPI:    documentation/api/openapi.yaml | none
  Existing cases: <the test-cases/ folder> | none

ANSWERS
  <pasted: the user's answer to each question an earlier dispatch returned
   as BLOCKED, with the question — or: none>

QUESTIONS TO SETTLE
  <the rows `open_questions.py --for "тест-кейсы"` printed, `<file>\t<question>`
   each (pipeline → references/decision-changes.md → Questions addressed to a
   stage). Settle each in the cases. What only the user can decide stays open,
   never an assumption: BLOCKED with one such question, the others «открыт» in
   QUESTIONS, and the session asks them one at a time. The rows the user put off
   are not here: their answers are in ANSWERS. Name each row in QUESTIONS — or: none>

RULES
- A large file — over 200 KB by `wc -c` (a big screen spec, an SRS area, a diff) — is never one Read: `grep -n "^#"` for its headings, then Read with offset/limit part by part to its last line. «Read in full» means every line, not one call.
- Progress comes first in every section: before the section's first edit,
  set its row in PROGRESS FILE to `🔄 в работе` with the Edit tool; right
  after its last edit, `✅ готово` with the case count — the page computes
  the bar and the count from the rows. The same for a section
  you only repair (a broken trace) and for the «Без интерфейса» row. The
  user watches this file while you work; a section edited without its row
  looks like a hang. Change nothing else there.
- One case per reachable AC (main, Alt, Exc), per state row and per
  user-causable response outcome not yet covered, per «Поля ввода» rule,
  per forbidden action per role.
- A «Поля ввода» rule's case walks its field through four moments, a step each:
  nothing entered yet, a wrong value and the field left, the form submitted, the
  value corrected. Each step expects what the spec's check moment gives — no
  error before entry and after the correction, nothing on leaving when the rule
  is checked only on submit — and the trace line states `aria-invalid` for each.
- A date or time the screens show or take gets, once per group of like values, a
  case «пользователь в другом поясе»: the precondition names the user's zone
  (IANA) and a value at which a wrong clock shows another day or hour
  (<SKILLS ROOT>/srs-writer/references/dates-and-times.md → Boundary examples);
  the expected text is what the kind gives — a дата без времени: the same day;
  a время в месте: the place's hours; a момент: the clock the SRS names. A
  clock-change case only when the SRS speaks of it. A group the SRS gives no
  kind or clock is not guessed: GAPS.
- Two layers (ui-test-cases → Mode write → Two readers, two layers):
  the body for a person — roles and screens by name, steps as actions by
  the label the user sees (never a widget, a gesture, or an element
  number), «Что должно быть» as the labelled texts a person sees, a
  server failure as a precondition in words; then the mandatory
  «Трассировка» line — source ids, frame nodeId, state row, `шаг N → эл. M`
  for every step that touches an element, operationId with status or mock,
  ARIA expectations. A «Проверяет» line with the requirement ids opens each
  case. Under it, `**Сквозной:** да` on the cross-cutting cases: one per
  role that signs in, one per role's main scenario (its UC main flow), one
  per screen that opens it with data — about one case in ten, the shortest
  that walks it; reuse a case you write anyway rather than add one. An
  increment keeps the marks and adds them for a new screen or role; a set
  with none gets them. Steps go through controls the spec names when another path exists;
  expected texts carry real values computed from the preconditions, never
  `{дата}` or «по кадру». A text the spec marks missing (`текст — нет в «Тексты»` or `текст —
  нет на кадре`):
  the case names the state without a quote, and the text goes to the set's
  spec gaps.
- Preconditions name the data, so a runner can seed it.
- README.md holds what every section shares, the «Разделы» table and,
  at its end, the coverage table, one row per AC (`UC-1 AC-Exc-1` →
  TC ids, or «Без интерфейса» + reason). A section file holds only its
  cases. TC ids run across the set.
- Before the report, run both checks from the repository root and fix
  what they print:
  python3 <SKILLS ROOT>/ui-test-cases/scripts/check_trace.py --docs documentation --quiet
  python3 <SKILLS ROOT>/ui-test-cases/scripts/check_coverage.py --docs documentation
  A line you cannot fix (the documents lack the element, frame,
  operation or criterion) goes to GAPS. The session runs both again.
- Russian prose; ids, operationIds, paths untranslated.
- Readable (<SKILLS ROOT>/doc-versioning/references/readable.md): a precondition or an
  expected result is one fact per line; README's shared parts are short
  paragraphs and tables, not one paragraph per topic.
- Write only under OUTPUT PATH. Do not commit.
```

Report — last message, exactly:

```
STATUS        DONE | DONE_WITH_CONCERNS | BLOCKED
FILES WRITTEN README.md and each section file written or changed | none
COUNTS        N cases · M AC covered of K · L «Без интерфейса»
CHECKS        check_trace: exit <code>, errors <n> · check_coverage: exit <code>, errors <n>
GAPS          one line per behaviour the spec did not decide, or none
QUESTIONS     one line per row of QUESTIONS TO SETTLE: `<файл> · <вопрос> —
              решено | допущение | открыт · <почему> · <где>`; on BLOCKED also
              every question for the user beside the BLOCKER's, «открыт», «—»
              for a file it did not come from; or none
PROGRESS      each section's row set before and after it: yes | no — which not
BLOCKER       only for BLOCKED: the one question only the user can answer,
              or what is missing
```
