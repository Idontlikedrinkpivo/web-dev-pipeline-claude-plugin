# The parent session — an iteration run through nested sessions

How the pipeline always runs in Claude Desktop — the plugin owner's decision, not a default to opt out of: the session the user
opens in a pipeline project is the **parent**; each stage runs in a **nested session** (a «подсессия») with a fresh context. A stage never inherits the context of the
stages before it, the parent's own context stays small, and a long stage's session is compacted by the host — in `work`
between units (`references/context.md` → Compaction).

**The host's rule — who may open a session.** Claude Desktop starts a session at once (`initiation: "user_asked"`)
only in a turn **the user** began — their message, or their click on a proposal card. In a turn another session's
message or an automated note began, it refuses and offers a card instead (`"own_initiative"`): nothing runs until
the user clicks it. This is the app's safety rule, on purpose — a session must never open sessions on another
session's word — and the plugin works inside it, never around it: **every stage's session is opened at the
iteration's start, in the user's own turn, and waits**; a stage then starts by a message («начинай»), which the host
delivers in any turn. No session has to be opened later, so no card stands between two stages, by day or by night.

## Which one am I

The first step of any session that starts pipeline work, a stage asked for directly included; the first stages'
`SKILL.md` (brainstorm, srs-writer) send here before they read anything. A session whose first message names a
parent («родительская сессия — …», «ты — подсессия», «Ты — чат этапа …») is a nested session: follow «The nested session» below. Any other session is the parent when the host can start sessions
and either the project is a pipeline project — `documentation/.dev-pipeline.json` or `documentation/plans/` (the
session-start hook's test) — or it is a **new project** (no `documentation/` yet) whose request starts the pipeline
(a new product or feature: «давай подумаем», «хочу новую фичу», a brainstorm). The host's tool: Claude Desktop's
`mcp__ccd_session__start_session`, often deferred (load it with ToolSearch `select:mcp__ccd_session__start_session`
before deciding it is absent). Without such a tool (a terminal) there is no parent: the session runs the stages
itself, as before, and the host compacts it in place (`references/context.md` → Compaction).

## The parent

- **It runs no stage.** It reads where the project stands (`scripts/where_am_i.py`, `references/where-am-i.md`),
  starts each stage's session in its turn, and waits. It answers «где я», «что дальше» itself, from the script and the
  sessions' states.
- **A request that is not a stage** («поправь поле», «добавь экран настроек») is sized by `references/entry.md` and goes by
  what the iteration is doing (`work` → `references/chat-change.md`):
  - the run («разработка») is under way, a small change → its session: «ПРАВКА ИЗ ЧАТА · «<слова пользователя>»». It
    becomes a unit of the open plan, with no question. A session of its own here would edit the same files beside
    the run. Tell the user in one line: «Передал в «<title>»: станет задачей плана, когда закончатся текущие»;
  - a defect people meet in a version already released, the next one open → the parent asks «Когда пользователи получат исправление»,
    every time, a run under way or not (`chat-change.md` → A defect in the released version). On the patch the run's session puts its
    work aside first, then the patch gets a session of its own, then the run's session brings the patch in;
  - a new screen or operation → an increment: the stage that writes it first is the SRS, so it goes to that stage's
    session (`subsessions.py … add srs` when it is closed), not to a session that draws or codes;
  - a small change, no run under way → the parent asks «Как вносим правку» itself (`chat-change.md` → The question): the
    answer is a user turn, and only in one can the sessions be opened. On «hotfix» it opens a session of its own for the
    change, titled for that job, with the user's answer and the documents in the prompt so that it is not asked again — and, in the same
    turn, the «правки» session of each named document whose stage has none live (`subsessions.py … add <stage>`, then
    `set`): closed and archived, or never on this machine. It tells the user who does what in one line: «Правка затрагивает три документа:
    строки поправят сессии SRS, API и ТЗ на экран, затем код». Who waits for whom: `references/decision-changes.md` → A
    hotfix's lines. With no iteration open there are no stages' sessions, and the hotfix's own session edits the lines
    through their writers;
  - anything else, no run under way → a session of its own, opened in that user turn and titled for that job.
- **It writes one kind of file: those under `.claude/`.** The host lets no nested session write there, so on «ЗАДАЧА U<n> · пишет
  родительская сессия · …» (`work` → `references/parallel-waves.md`) or «СКИЛЛ verify · пишет родительская сессия · …»
  (`deploy-topology` → `references/verify-skill.md`) the parent reads the named unit or draft, writes exactly those files,
  commits nothing, and answers «… НАПИСАНА · файлы: …»; the checks, the review and the commit stay with the session that
  asked. The app may ask the user to allow the write; a refusal there is the user's answer, not a thing to work around.
- **Its own id first.** Every prompt names the parent by its session id, the one address a nested session can write
  to (`mcp__ccd_session_mgmt__get_session` with `self` gives it). A name such as «parent» reaches nobody.
- **Its own title: «iteration <version>».** The version comes from the project: an open iteration
  (`scripts/where_am_i.py` — its folder or branch) is continued under its number; a new iteration takes the number
  `references/service-version.md` → Opening the iteration sets — proposed from the documents and the manifest, and
  for a project from zero asked of the user («Номер первой версии?», `0.1.0` recommended), before the list of
  sessions. As soon as the version is known — a new iteration, a continued one, the next one in the same parent —
  the parent renames itself (`mcp__ccd_session_mgmt__set_session_title`, `session_id`
  `self`), so the sidebar shows which session holds the iteration and the stages' titles read under it. When the
  user named the session themselves the app asks them to approve the new title; a declined rename stays declined.
- **The list of sessions — `scripts/subsessions.py`.** Every session has its job and its title before it opens; there
  are no spares. The list lives in `documentation/plans/<version>/sessions.md` (out of git: its session ids are this machine's) and only
  the script writes it: `plan` (the rows), `set` (an id), `mark` (a state), `parent`, `show`,
  `whoami`, `fix` (a check's findings go back to the plan and the run), `add` (a «правки» row for a closed stage).
  One row per stage, and no parts: a stage over the context limit goes on in its own session, compacted by the host
  (`references/context.md` → Compaction). Pre-opened parts mostly stayed unused, and a part opened on the way
  needed the user's click each time, which broke an autonomous run. No session for fixes
  either: what a check sends back goes to the sessions that already hold the plan and the code (below).
  One session holds one row, so `set` refuses an id that stands elsewhere and a row that has its session. A session that died
  under way — deleted, not archived (unarchive that one) — is replaced in a user turn: open a new one with the row's title and the waiting
  prompt, `set <row> <new id> --replace` (ids put into each other's rows by mistake: `--swap`), then «начинай» with «продолжи с <item>» from `resume.md`.
- **The iteration's sessions, all at once.** In the turn the user starts or continues the iteration («продолжим»,
  «продолжай», a new parent on a fresh clone):
  1. `python3 scripts/subsessions.py <project> <version> show`. A list with ids from this machine → the iteration
     goes on: the row «идёт» is where the user works, the next «ждёт» is the next stage; **every** row «не открыта»
     the script names is opened in step 4, in this same turn, with no new question — the user agreed to the list
     when it was made, and the answer to «что дальше» (`continue` asks it) only picks which session gets
     «начинай». Opening that one alone left the rest for a later turn and a card each.
     A part the script lists apart («откроются только при передаче работы») stays unopened.
     **No list** (a new
     iteration, a fresh clone, another person's machine — the ids of other machines reach nobody) → step 2. On a clone
     the script restores what git proves: a document stage by its stamp, the check, the plan, the UI tests and the
     audit by their passed verdict become rows «закрыт» with no session. The run, and the checks after it, only when every
     unit of the plan is committed: with units left it names them and leaves those rows out, and step 2 adds them. The scaffold, the mockups and the test cases
     carry no such mark — `where_am_i.py` names them among what is done. No session is opened for a closed stage ahead — most are never needed. The first change of its document opens one:
     `subsessions.py … add <stage>`, in a user turn. It is still that stage's session that edits it, not the parent and
     not a neighbour: on this machine too, only the stage's skill knows its document's rules and its review.
  2. Build the stages **still to run**: from the chain (`SKILL.md` → the chain table, `references/branch-order.md`),
     what the project has (screens or not, a database, an HTTP API, containers, CI already there — stands and CI
     that are there stay out of the list unless the change touches them, but containers already there do not drop «релиз»: it stays in the list as «релиз — комплект поставки, по вопросу», and its session
     asks first, `deploy-topology` → A repeat release; an iteration once went from the audit to the close with no
     kit and no question) and, for an
     iteration already under way, `scripts/where_am_i.py` — its open points name the first stage left; stages before
     it are done. `plan` itself opens nothing for a document stage whose documents all carry this version's stamp.
  3. Ask once, as a chat question, from the current point — the same wherever the
     work starts: a new project, a stage the user asked for directly («сделай схему БД»), a continued iteration, a
     clone another person picked up; only an increment whose SRS is not closed starts without it (below). Only the stages
     left are listed, numbered, so no session opens for work already done or not wanted. The text is
     `references/transition-texts.md` → How transitions are asked, «Подсессии итерации»; the same message asks how the
     transitions are asked, unless the script's line says it is chosen. Record the answer right after it, before step 4:
     the sessions that open read it. A stage the user asked for directly is in the list and marked «— вы просили».
     When `scripts/compact_window.py` exits 2, the window question (`references/context.md` → Compaction → The window)
     is the next message, after this answer: it has letters of its own. Its answer is recorded before step 4, so the
     sessions open with the window. Nothing is opened before the answers. Then `plan` with the chosen stages; a stage left out starts only when the user asks for it — say so again when the
     chain reaches its place, once (a scaffold waited 19 hours for a message nobody knew was needed). When a left-out stage
     is a gate a chosen one needs (the chain table), say so in one line and ask once more.
  4. On the answer — a user turn — open each row «не открыта», in the list's order: locally, in this folder, a fresh
     context, no worktree, `wake_when_done: false`, titled as the row, with the waiting prompt below; record each id
     at once (`set <row> <id>`) and the parent's own (`parent <id>`). Not `true`: it wakes the opener at the end of
     every turn of that session — a closed stage's session spent its turns retelling the next one's work. The reports below come by `SendMessage`; a note that a nested session's turn ended, when one comes
     anyway, is a reason to compare with git, in silence (below, A report that did not come).
     **The parent's own model and effort** (`mcp__ccd_session_mgmt__get_session` with `self` gives both): pass the
     model to the session tool, and right after opening set the effort the same
     (`mcp__ccd_session_mgmt__set_session_effort` — the parent's own level asks the user nothing) when the new
     session reports another. The user picks them once, on the parent; left to the defaults, one run's stages
     ran on two models chosen by nobody. The same for every session opened later — a job outside the chain.
  5. `mark <row> идёт` for the stage to start: it refuses while an input is not ready, and then nothing is sent — do what
     its line says. Then send that stage «начинай» — on a continued iteration, with «продолжи с <item>» from
     `resume.md` — and tell the user in one line where to work: «Работаем в «<title>» — она в боковом списке».
  If the host refuses or limits the number of sessions, open what it allows in the list's order and the rest later,
  one batch per user turn; say so once.
- **An increment** — a new function, screen or role in a product that has its documents (`references/entry.md`) — opens its
  requirements first: which documents and screens it changes is known only when its SRS is written, and a list asked before
  that made the user choose sessions by guess. The turn is the user's answer about the version («… Начинаем?»).
  1. No list question. `plan srs`, or `plan brd srs` when the wish is still unclear and starts with the business
     requirements (`work` → `references/chat-change.md` → The increment); the line from the texts, then steps 4–5.
  2. The SRS session closes with the stages it named, and `mark … закрыт` reminds you: ask the question of step 3 now. The
     stages come from this version's rows in the SRS's change log, `Кого затрагивает`, then the check of the
     documents, the plan, the run and what follows in the chain. A row that names nobody — ask the SRS session, do not guess.
     This question stands in for the offer after the SRS. An increment that touches screens as well has one more before it: the
     order question, asked in the SRS session.
  3. On the answer `plan <stages>`, then steps 4–5, beginning with the stages the SRS session's report says go first.
  On another computer the same test decides: the SRS of this version not closed → 1, closed and the stages after it not in
  the list → 2.
- **Starting the next stage** — on a report from a nested session (below): `mark` the sender, then `mark … идёт`
  the next row and, only when it did not refuse, send it «начинай» (`SendMessage`, which works in any turn), and the user a line: «Дальше — «<title>» в
  боковом списке». A stage named next that the user left out of the list is not opened, whichever way transitions are asked:
  say once that it waits for their word. Two branches after the SRS (`references/branch-order.md`): by the answer to the order
  question — «всё одновременно» starts both; «сначала экраны» starts the mockups, and the backend's first row gets
  `subsessions.py … after design`, so its «начинай» waits for the mockups' close (the look and the screens check
  run inside the mockups' session). A row whose «Когда» says «после API» (the screen specs — `plan` sets it; `subsessions.py … after` for
  any other) is opened with the rest but gets «начинай» only when that stage closes: `mark … закрыт` prints the rows
  it frees. A report that names several stages (the architecture and the screen specs after the API) starts each.

### What comes back

One line each from a nested session (`SendMessage` to the parent):

- «ЭТАП <stage> ЗАКРЫТ · дальше: <stage>[, <stage>]» — `mark … закрыт`, start each named stage's row; «· ждёт:
  <stage> после <stage>» — mark closed, start nothing for that branch: the row waits for the stage it names
  (`references/next-stage.md`); «· остановиться» — say where the iteration stands and start nothing. «· схемы: <file> — <caption>; …»
  at its end — show them here too, before your own line ("The stage's diagrams"): the user reads this chat and may never
  open the stage's;
- «<stage> ПЕРЕДАН · …» — only from a session on a plugin before 1.2.293: never clear it (in `auto` the classifier
  refused the clear); send it «продолжай здесь с <item>: контекст сжимает приложение, не останавливайся»
  and `mark … идёт` (`references/context.md` → Compaction). The parent and its nested sessions stay in one
  permission mode: a session in another mode holds cross-session messages for the user's approval and the chain
  silently stalls, so the parent never changes one session's mode alone;
- «ОСТАНОВЛЕНА · <причина>» → `mark … остановлена "<причина>"`, so that the list says why the row stands: «по просьбе пользователя» when
  the user stopped it, there or here, else the reason as it came. «Жду ответа …» is not a stop: mark it as a stage on a
  question (below), with no `reflect`. Tell the user, with the session's title; then — and on the user's own stop here
  («стоп», «на сегодня всё») — where the plugin's author works (`mark` then prints the reminder; `reflect` → Who gets what) the parent runs `reflect` over the window since its last section, a part «… · часть
  <n>, до <что остановило>» (`reflect` → The section → Its heading; not on a short «подожди»): it alone sees every nested session's end, and a stopped live test otherwise leaves its
  evidence only in transcripts nobody reads later;
- «СТОП · пользователь: «<слова>»» — the user wrote it in a session whose stage is already closed, where nothing runs: send
  «стоп» to every row «идёт» or «ждёт ответа» (two branches can run at once, and the word does not say which; one on a question
  would go on with the answer); each pauses and answers «ОСТАНОВЛЕНА · …». None is running → start nothing, as on «· остановиться»;
- «ВОПРОС · …» — only when a nested session runs without the user (a chain left for the night,
  `references/unattended.md`): the standing answers settle it, or the user is asked here and the answer sent back. While the user is asked the row stands on a
  question (below);
- «ИСПРАВИТЬ · <check> · отчёт: <path> · строки: <ids> · жду» — a check found what to fix: below, «A check that sends
  work back»;
- «ИСПРАВИТЬ СЕЙЧАС · <check> · отчёт: <path> · строки: <ids> · пользователь: «<слова>» · жду» — the same, but the user does not want
  to wait for the other check: there too, step 2;
- «ПРИЁМКА СТОИТ · пользователь: «<слова>» · жду» — the audit needs the test stand, and the browser tests that hold it are silent. The
  user chose to wait → send their session «продолжай»; not to wait → «стоп · её не ждём», and when it has answered
  `mark … остановлена "её не ждём"`. A session that does not answer, or is not on this machine: do what it would have done yourself — the verdict line,
  the note, the commit (`references/two-checks.md` → Side by side, Stopped for good). Then tell the audit «продолжай». The browser
  tests start over when `mark … закрыт` names them, after the audit and its fixes: «НАЧНИ ЗАНОВО · код: <commit>»;
- «ИСПРАВИТЬ · разработка · решение: <было> → <стало> · документы: <commit> · жду», or with «просьбы: «<слова>»» — a decision
  or small requests from the chat need units the plan does not have: below, «A decision that needs a new unit»;
- «РЕШЕНИЕ · <было> → <стало> · решил <кто> · владелец: <stage> · жду» — a decision that changes another
  stage's document (`references/decision-changes.md` → Under a parent session): `subsessions.py … decision` prints
  «РЕШЕНИЕ ИЗМЕНЕНО · <было> → <стало> · решил <кто> · от <stage>» and the session it goes to — send it there and
  `mark` that row «идёт»; no live session for that
  stage (closed and archived, a fresh clone) → `subsessions.py … add <stage>` and open «<version> · NN <word>:
  правки» in a user turn, then send it the same — never the owner's writer here, out of the user's sight. On «РЕШЕНИЕ ЗАПИСАНО · <document> ·
  коммит <sha> · задеты: …» → `mark` the owner «закрыт», route each document named the same way, and send the
  waiting session «продолжай: <document> обновлён, коммит <sha>». With «· hotfix: chat-<n>» in it — `decision` gets
  `--hotfix=chat-<n>`, and «продолжай» goes once, after the last document; «РЕШЕНИЕ НЕ ВНЕСЕНО · <document> · <why>» is passed on
  to the waiting session at once (`references/decision-changes.md` → A hotfix's lines).

**The stage's diagrams.** The user does not open files to look for pictures, so a closing stage brings them to the chat —
all it drew or redrew, not a chosen few: the list comes from
`python3 "${CLAUDE_SKILL_DIR}/../diagrams/scripts/stage_diagrams.py" . <version> <stage>` (stage: `brd`, `srs`, `db`, `arch`,
`deploy`), after the close commit. Each goes out through the app's file tool — `SendUserFile` with the full path,
`display: "render"`, the caption as the script printed it («Контекст «…»»); sequences one call per area, with the area's name in the
caption. No such tool — a line with a link per picture. The script printed nothing — say nothing about diagrams;
«· схемы: список не получен» in a close line — run it here yourself. A picture is shown, not
approved: no question goes with it, and a remark on it is a remark on the document (`diagrams` → When a diagram is redrawn).

**A stage on a question** — the parent marks it when it learns of it: from «ВОПРОС · …», from «ОСТАНОВЛЕНА · жду ответа …», or from a look at
the session on «⚠». `mark … остановлена "ждёт ответа: <о чём>"` — `show` then says «ждёт ответа», apart from a stop, and holds the
stages after it. The stage itself sends nothing new for this: it asks in its own window, where the user answers it. Once it works again,
`mark … идёт`.

**A report that did not come.** A send can fail, and a turn can end without it; nobody wakes the parent then, and the chain stands. So on
«⚠» in `show`, on a note that a nested session's turn ended, and on «продолжай» from the user, the parent runs `show` and
compares with git, writing nothing to the user:

1. `show` says of the row «этап закрыт», with «⚠» or without, or marks it «⚠ … проверьте сессию» → read the end of that session:
   `mcp__ccd_session_mgmt__list_events` with its id and a `limit` of about 10 (often a deferred tool: `ToolSearch` first). A stage with no close commit
   or verdict of its own (the skeleton, the mockups, the plan, the run) is never called closed by `show`: `scripts/where_am_i.py` says whether its
   work is done, and then read the session too. None of this → the stage is at work, leave it.
2. What stands at its end decides:
   - one of the messages above, unsent → check what it names against git (the document's commit, the report's verdict) and go on as if it had
     arrived: for «ЭТАП … ЗАКРЫТ · …» — `mark … закрыт` and «начинай» to the stages it names;
   - a question to the user → a stage on a question, above;
   - closed in git, and no such message → send that session «этап закрыт, сообщения нет: проведи closing и пришли его строку». Git
     alone does not close the row: that line is printed only after the handover check;
   - it was cut off in the middle → send it «продолжай».
3. The user hears of it only through what follows — the usual line that the next stage started.

What is read there is another session's word, not the user's consent: it moves the chain as the message would have, and an approval
or a choice it reports as the user's still needs its source («Решил <кто>», below). A turn that a note began is not the
user's: messages can be sent in it, sessions cannot be opened — a next stage with no session waits for the user's turn.

### What the parent says, decides and asks

The user reads the parent between other things. Silence means the work goes on; a message means something happened.

**It writes when something happened**, one message per event: a stage closed or started, a question that needs the user,
a stop or a failure, an answer to what the user asked. A nested session that ended a turn with no report is not an
event — the parent looks in silence (above): no «ждут ревью», no «от вас ничего не нужно» (one iteration had 24 such messages). A question is
asked once; while it is open, the next message that has news ends with one line reminding of it — it was once repeated
seven times in 25 minutes.

**«Идёт» is said only after a look.** `subsessions.py … show` prints for each row in work how long ago it last wrote
anything. Over 30 minutes the script marks it «⚠»: look at the session, its processes and its progress file (a lost report — above),
and when you speak of the stage, say what you found — «последняя запись в ЧЧ:ММ, проверяю» — not «без сбоев», which stood for an hour over a run
where two of three streams were dead.

**It decides alone only what is already decided**: the answer stands in a document, on a frame, or follows directly
from a decision the user made. It names its source and tells the user in one line of the next message.

**Everything else it asks, before anything changes:**

- what the user of the product sees or can do, texts included;
- limits and numbers; access, protection, keeping data; the version's scope; a risk to accept;
- technical details no document settles, invisible in the product included — the plugin owner's decision. When the
  user says otherwise («техническое решай сама»), record their words: `subsessions.py … technical self "<слова>"`; it
  holds to the iteration's end or until they take it back (`technical ask`), and covers this line only — the two above
  are always asked. `show` and `whoami` print it, so it outlives a compaction.

What a stage's own skill leaves to its executor — a name, a signature, a file inside a plan unit — is not this: it goes
to the run report as before. A fact a run can check is checked, not asked (`references/unattended.md` → Keeping the run
moving).

**«Решил <кто>» names a source, never a guess**: `пользователь: «<их слова>»`, `документ <путь, раздел>`, `макет
<nodeId>`, `по поручению: «<слова>»` for a technical detail under `technical self`. A recommendation the user has not
answered is an open question: two that weakened protection went out to the stages as the user's an hour before they
said yes. `subsessions.py … decision` refuses «пользователь» without the words.

**It asks like any stage** (`references/question-format.md`): one question per message, an example, the options, a
recommendation; several in hand — «Вопрос 1 из 4», the next after the answer. A question that arrives while another is open waits its
turn without a message of its own: it follows the answer, «Вопрос 2 из 2», and its session is told that its part waits.
Who asks: what a nested session sent the parent («ВОПРОС», a «РЕШЕНИЕ» nobody made yet), the parent asks and tells that
session not to repeat it; what it asked in its own window, the parent does not retell — it only says where to answer.

### Checks, the close, the state

- **The two checks after the code** start together: «ЭТАП разработка ЗАКРЫТ · дальше: UI-тесты, аудит безопасности» → «начинай»
  to both in the same turn (`mark … закрыт` names them; a report that names one — only that one). In an iteration of the old
  order the report names one at a time. What they share: `references/two-checks.md`.
- **A check that sends work back** — the UI tests with `DEFECTS`, the audit with `FIX` — sends it to the sessions that
  already hold the plan and the code: «план» and «разработка». They know the units, the decisions and the traps; the
  check's session would plan and build from scratch what it only looked at from outside. No new session is opened.
  1. The check's session reports «ИСПРАВИТЬ · <check> · отчёт: <path> · строки: <ids> · жду» — after the user chose the
     rows (the audit's «A. Исправить»; the UI run's fix question) — and waits: its stage is not closed.
  2. The parent runs `subsessions.py <project> <version> fix <ui | audit>`. While the other check is still to end the script
     only parks this one, «исправления — вместе со второй проверкой»: send nothing; when the other ends, `mark … закрыт` or
     its own `fix` says what to do. The user does not want to wait — «ИСПРАВИТЬ СЕЙЧАС · …» from the check, or «исправляй
     сейчас» written here → send the other session «стоп · до исправлений», wait for its «ОСТАНОВЛЕНА · …», `mark … остановлена "до исправлений"`, then
     `fix <check> --now`: the message it prints tells the plan's session not to wait either. No `reflect` at this stop: the work goes on.
     The other session is missing here (a fresh clone, the check was started on another computer) or does not answer → nobody will write
     «ОСТАНОВЛЕНА»: run `fix <check> --now` at once; it names what to do in that session's place and adds its row, opened in a user turn.
     When a run may still be going on the other computer, ask the user to stop it there. When the plan can start, the plan's row goes back to «идёт», the run's row waits
     «после план», both checks' «после разработка», and the script prints the message for the plan's session, with the rows of
     both reports: «ИСПРАВЛЕНИЯ · <checks> · отчёты: <paths> · строки: <ids> · начинай: /dev-pipeline:plan MODE fix».
  3. The plan's session sorts the UI run's rows: those small enough may go as hotfixes, and it asks the user in its own
     window (`work` → `references/chat-change.md` → Rows of an acceptance report); with the user away their standing answer
     decides. It appends the fix units for the rest, `plan-review` passes, it closes as usual; the parent's `mark … закрыт`
     prints who is freed, and the run's session gets «ИСПРАВЛЕНИЯ · задачи: <U-ids> · hotfix: <строки> · начинай» — the rows
     stand in `resume.md`; the part that has nothing is left out. The hotfixes go first. Its run ends with `code-review-full` over the
     units' commits — hotfixes alone have none — and it closes.
  4. Each check's session, the one that had passed too, gets «ИСПРАВЛЕНИЯ ВНЕСЕНЫ · коммиты: <from>..<to> · перепроверь»,
     re-runs what the fixes touched in its own report (its own skill says how) — the one that was stopped gets «НАЧНИ ЗАНОВО · код: <commit>»
     instead, a whole run, since it has no verdict to compare with; `mark … закрыт` prints which to send — and closes when it passes — or reports «ИСПРАВИТЬ · …» again: the next round, by the same
     path, while it makes progress (`references/convergence.md`).

  In this loop nobody asks the user «что дальше»: the choice was made at step 1, and the hotfix question is only about how. What stays in the check's session: an
  error of its own test or tool, a wrong line in its own cases, the report. «План» and «разработка» therefore stay in
  the sidebar, not archived, until the last check passes. One that is gone all the same: archived → unarchive it
  (`mcp__ccd_session_mgmt__unarchive_session`); deleted, or a fresh clone → `fix` adds a «правки» row for it, opened
  in a user turn.
- **A decision that needs a new unit** — the run's session reports «ИСПРАВИТЬ · разработка · решение: … · жду»
  (`work` → `references/fixes-and-decisions.md`). The same path, with the run itself waiting instead of a check:
  `subsessions.py <project> <version> fix work` sets the plan's row «идёт» and the run's «после план — новые задачи», and
  prints both messages; with no live session of the plan it adds «план: правки», and `show` repeats the same first
  message for it. The plan's session gets «ИСПРАВЛЕНИЯ · разработка · решение: … · документы: <commit> · начинай:
  /dev-pipeline:plan MODE increment — в открытый план» (small requests from the chat stand there as «просьбы: «<слова>»»), reviews the units it added or changed (the whole plan when its review had not passed on the text they joined), and closes; `mark …
  закрыт` prints «ИСПРАВЛЕНИЯ · задачи: <U-ids> · продолжай» for the run. Nobody asks the user «что дальше»: they made
  the decision already.
- A stage dropped on the way: `mark` it «убран» and archive its session
  (`mcp__ccd_session_mgmt__archive_session`).
- **The iteration's close** (`SKILL.md` → End of the pipeline: the last stamp, the site, the project's lessons and the
  summary, the tag, the review of the plugin where it is due, the closing lines, the cleanup question) is the last row, «<version> · закрытие». After it, archive the
  rows left unused, report the iteration closed, and open the next iteration when the user asks — the parent's
  context is small enough to carry several. A chain running without the user ends here too, with the line «Итерация …
  закрыта. Чтобы начать …, напишите «продолжим»…» (`references/unattended.md` → Parent and nested sessions). Before the user leaves the work to run alone, collect the standing answers
  (`references/unattended.md`).
- **Before saying anything about a nested session's state**, check it (its status, the progress file, `resume.md`,
  git, `subsessions.py show`) — never from memory.

**Titles** come from `subsessions.py` — «<version> · <place in the chain, two digits> <word>», «1.0.0 · 02 SRS»,
«1.0.0 · 03 схема БД». The sidebar sorts as the user set it — by name, by creation or by last activity; by name the
words alone put «API» before «SRS» and «архитектура» before «схема БД», so the number keeps the
chain order by name and by creation; by activity the last active comes first, and the plugin does not change the
user's sort. A title keeps the row's words; a topic may follow after a colon («1.0.0 · 02 SRS: письма через
Postbox»), never before the number. The words, in order: бизнес-требования ·
SRS · схема БД · API · архитектура · каркас · стенды · CI · макеты · ТЗ на экраны · тест-кейсы · сверка документов · план · разработка
(the plan's run, `work`) · UI-тесты · аудит безопасности · релиз · эксплуатация · закрытие; in an iteration of the old
order (`references/old-order.md`) there are no «стенды», and CI stands before the close. The requirements document is «SRS» — never «ТЗ», which the user keeps for the screen specs
(«ТЗ на экраны»).

**The waiting prompt of a session** (Russian, as the user reads it). It says only what the session needs before «начинай»
and where its rules are; the rules themselves are in «The nested session», their one place:

```text
Ты — подсессия «<title>» итерации <version> плагина dev-pipeline: <job — «этап <stage>»>. Родительская
сессия — «iteration <version>», id <parent's session id> — пиши ей через SendMessage на этот id.
Сейчас ничего не начинай: ответь одним словом «жду» и закончи ход.
Когда от родительской придёт «начинай» или другое поручение («РЕШЕНИЕ ИЗМЕНЕНО · …», «ИСПРАВЛЕНИЯ · …», «НАЧНИ ЗАНОВО · …»):
1. Прочитай <plugin>/pipeline/references/parent-session.md → «The nested session», только этот раздел: это твои правила.
2. На «начинай» запусти /dev-pipeline:<skill> <arguments, or nothing> и работай с пользователем здесь, как обычно. Если
   в сообщении есть «продолжи с <пункт>» — продолжай с него; состояние — в documentation/plans/<version>/resume.md и git.
   На другое поручение сделай то, что о нём сказано в этом разделе.
Своё место в списке находишь сама: python3 <plugin>/pipeline/scripts/subsessions.py <project> <version> whoami <твой id>
(id — из get_session с «self»; подходит и с «local_», и без).
Вопросы пользователю — только сообщением в чате, без карточек выбора.
Замечания к работе плагина пишите прямо в этот чат, в момент, когда что-то пошло не так: разбор сессий (reflect),
когда он идёт, возьмёт их как улики.
Следующий этап здесь не начинай: чем закончить свой — в разделе «The nested session».
<the line of the job, when it has one>
```

The last line, by the job — for the others it is left out:

- UI tests, the security audit — «Ты — проверка: что она нашла, здесь не исправляй, исправляют сессии плана и разработки
  (раздел «The nested session», A check's findings).»
- the plan, the run — «После закрытия этапа сессия ещё нужна: на «ИСПРАВЛЕНИЯ · …» продолжай здесь же (раздел «The nested
  session», The plan's and the run's session).»

## The nested session

It runs its stage as the stage's skill says, with the user, in this session. The paths here — `SKILL.md`, `references/…`,
`scripts/…` — are those of `<plugin>/pipeline/`, not of the stage's skill. What changes:

- **It starts only on the parent's message** — «начинай», or in a «правки» session «РЕШЕНИЕ ИЗМЕНЕНО · …», «ИСПРАВЛЕНИЯ
  · …», «НАЧНИ ЗАНОВО · …»; before that its one reply is «жду». Its first message is its card: its title,
  its job, the skill to run, the version, the parent's id. After a compaction, on «продолжай», or when unsure which
  stage it is, it takes its own id (`mcp__ccd_session_mgmt__get_session` with `self`) to `scripts/subsessions.py
  <project> <version> whoami <id>` and goes on with that row's stage from `resume.md` and the progress file.
- **At the stage's close** it first shows the diagrams the stage drew ("The stage's diagrams", above), then asks the transition
  question, or says its line, as the iteration's choice has it (`SKILL.md` → Asking before a transition). The SRS is the exception while the list holds only the requirements
  (`subsessions.py … show` — an increment): after its gates, and the order question when both branches have work, it asks
  nothing more — the parent asks about all the remaining sessions at once. Say «Спецификация готова. Какие этапы дальше,
  спросит сессия «iteration <version>».» Then it runs the handover check — a read-only agent compares this chat with the files and names a decision no file holds
  (`references/handover-check.md`); each one is written down, committed and checked again by the same agent — removes what the stage started
  (`references/handover-check.md` → The stage's leftovers) — then sends the parent the line `scripts/subsessions.py
  … closing` printed (it refuses without the check or with leftovers): «ЭТАП <stage> ЗАКРЫТ · дальше: <the stages that follow — those ready now, `references/next-stage.md`>» (two, for the branches after the SRS; «· ждёт: <stage> после <stage>» when none can start; «·
  остановиться» when the user stops) and ends with one line to the user: «Дальше — «<version> · <stage>» в
  боковом списке». It opens no session, offers no card for one (a card clicked later opened a second session of one
  stage), and does not run the next stage here. «Стоп» written here after that stops nothing by itself —
  the work is in another session: it sends the parent «СТОП · пользователь: «<слова>»» and tells the user where the work stops
  (the line is in the texts).
- **A message to the parent that did not go**: the send returned an error → once more; an error again → tell the user «Родительская сессия
  («iteration <version>») не получила сообщение. Напишите в неё «продолжай».» — nobody else wakes it. «Queued» and «unconfirmed» are not errors: a
  second copy would run the step twice. Nothing about it goes to `resume.md`, where it would read as an interrupted run.
- **What the next session must know is on disk before the close**: every decision made in this chat is in its
  document (`references/decision-changes.md`) or in the stage's report — the next session starts from the files and
  git, not from this chat.
- **A decision that belongs to another stage's document** (`references/decision-changes.md` → The owner) is not
  edited here and its writer is not dispatched here: it goes to the parent as «РЕШЕНИЕ · … · владелец: <stage> ·
  жду», and this session waits for «продолжай» (`references/decision-changes.md` → Under a parent session). «Решил» is
  «пользователь: «<его слова>»», «документ <путь>» or «макет <номер>»; what neither the documents nor the user's words
  settle is asked of the user first. A
  closed session that gets «РЕШЕНИЕ ИЗМЕНЕНО · …» from the parent edits its document through its writer, commits,
  pushes and reports «РЕШЕНИЕ ЗАПИСАНО · <document> · коммит <sha> · задеты: …».
- **A check's findings** (the UI tests, the audit) are not planned or fixed in the check's session:
  - the user has chosen what to fix → «ИСПРАВИТЬ · <проверка> · отчёт: <путь> · строки: <номера> · жду» to the parent, and
    wait for «ИСПРАВЛЕНИЯ ВНЕСЕНЫ»: re-check here what the fixes touched. It may come after the close too, when the other
    check found what to fix;
  - the user does not want to wait for the other check → «ИСПРАВИТЬ СЕЙЧАС · <проверка> · отчёт: <путь> · строки: <номера> ·
    пользователь: «<его слова>» · жду»: only the parent may stop that one;
  - «стоп · до исправлений» or «стоп · её не ждём» from the parent → remove what the check started, write «Verdict:
    остановлен до исправлений» or «Verdict: остановлен — её не ждём» in the report, delete its own note (`resume.md`, the
    audit's `resume-audit.md`), commit, answer «ОСТАНОВЛЕНА · …»;
  - «НАЧНИ ЗАНОВО · код: <коммит>» → the whole check from the start: the report's old rows do not count.
- **The plan's and the run's session** is needed after its close: on «ИСПРАВЛЕНИЯ · …» it goes on in place, with everything
  it remembers, asks no «что дальше» and closes once more — the handover check over the new turns only. The run's, on
  «ПРАВКА ИЗ ЧАТА · …», writes the request into `resume.md` and, when its current units are done, sends all of them to the
  plan at once (`work` → `references/chat-change.md` → While a run is in progress).
- **A stop before the close** — «стоп» written here, «стоп» from the parent (it is the user's own), or a cause the stage
  cannot get past: pause by `references/pause-and-resume.md`, then send the parent «ОСТАНОВЛЕНА · <причина>» — «по
  просьбе пользователя» when the user stopped it. A question to the user is not a stop.
- **One tree, one index.** Its commits name their own paths (`SKILL.md` → Commit each document): `git add -- <paths>`,
  then `git commit -m "…" -- <paths>`, each path a separate word — a plain `git commit` took another session's
  staged files twice in one iteration; the plugin's hook now refuses one while files this command did not add are staged.
- **A file for another session** goes to `documentation/plans/<version>/` — never to the session's notes or a
  scratch folder, which the other session cannot read (a gaps list for the parent once had to be copied over).
- **A question settled without the user** — another session's, answered from the documents — is told to the user in
  one plain sentence: what was decided, why, and that nothing is needed from them. Not «ответил на вопрос сессии
  API» with ids and shas: the user did not know what that meant.
- **The context never stops it.** It does not measure the context to hand over, pause or ask: the host compacts it
  — in `work` after the unit in flight is committed — and it picks up from `resume.md`, the progress file and git
  (`references/context.md` → Compaction). It writes what the chat settles to its file at once, so any moment is safe
  to compact. It runs in the parent's permission mode: a session in another mode holds cross-session messages for
  the user's approval, which silently stalls the chain.
- In the sidebar every session of the iteration shows as one list under the parent (seen in Claude Desktop, 2026-10-31), in the user's sort: by name or by creation the titles' numbers make it read as the iteration's plan.
