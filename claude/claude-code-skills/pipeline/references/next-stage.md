# What to offer at a close

Read at the close of every stage from the SRS to the meeting point (2–11), before the transition
question (`pipeline` → Asking before a transition). After `work` the offer is the two checks, by `references/two-checks.md`. The chain table's
"Then offer" cell is the default order; the offer itself comes from
readiness, so that a stage is never offered ahead of its inputs, offered
twice, or offered while another session runs it. The design branch once
closed its mockups while the schema was still being written in the other
session and offered the API — a stage out of order and a second copy of the
backend branch.

## Read the state

Run `scripts/where_am_i.py`. Its block «Готовность этапов» says, for stages
3–12:

- **можно начать сейчас** — every input the stage needs is ready
  (`references/team.md` → What a stage needs; what ready means — below);
- **ждёт входов** — which input is missing, and whether that input is being
  written in a nested session, is not committed or is not closed;
- **идёт в подсессии** — a stage a nested session holds now, from
  `plans/<version>/sessions.md` (rows «идёт» or «передан»);
- **не закрыт здесь** — begun and not done: not committed, or its gates and
  close commit are missing.

**A ready input** is a document that is committed, with no edits lying
beside it, and whose stage is closed («написан, этап не закрыт» is open):
the next stage reads the files, and what is still being written changes
under it. The row in `sessions.md` does not decide it: a stage asks what
comes next before the parent marks its row, so a closed document is ready
while its row still says «идёт». A document described «— как есть» or
written by an old plugin has no close commit and is ready too.
`subsessions.py mark … идёт` asks the same question and refuses to start a
stage ahead of its inputs. The user wants it now all the same →
`--anyway="<their words>"`: the list keeps the words, so a later reader
sees whose choice it was. The mockups are done when the frames
register has screens and every one is «готово к разработке» (or dropped
in a redesign); a register holding only the Figma link means nothing is
drawn, and the mockups are offered — once they fell out of the offer after
the SRS that way, and the user saw only the schema. A
nested session opened ahead and waiting for «начинай» is still offered,
with its title, so the answer starts that session rather than a new one. A stage
the product has no use for is left out by the record below; of the screens the
SRS's browsers row speaks too: «Не применимо — нет веб-интерфейса» takes the
design branch out, browsers named there keep it. With no trace either way the
line of the mockups says to look into the SRS, so look there before offering
them — once a system whose SRS said it had no screens was asked «архитектуру
или макеты?».

The stands and CI are in the block too. The stands wait for the skeleton, CI for the stands, and the documents check for
both, so that the first unit of code has somewhere to run and something that checks it. A verify skill that says «Стенд не проверен: …» is a draft,
not a stand; a compose file changed after «Стенд проверен: …» is a hint to run the doctor, and holds nothing. The user refused the stands →
the check waits for neither, and CI is not offered: it repeats the stand. Unless the stands are not needed at all — no
database, queue or store to hold: write that refusal as «не нужны — <почему>», and CI stays on offer, because its checks
run without a stand. The architecture's change on an increment
decides whether they are touched at all (`SKILL.md` → Increments): they are there and nothing new is named → done. An
iteration of the old order has no such stages here (`references/old-order.md`).

The block also holds stages back by the order the user chose
(`references/branch-order.md`): with «сначала экраны» the backend's stages
wait for the mockups and their check against the SRS; with any recorded
order the screen specs wait for that check. A stage shown waiting for
«сверка экранов со спецификацией» is not offered — the mockups' gates are
(`ui-design` → `references/after-frames.md`).

## What the product does not have

No storage, no schema; no HTTP, no API; no screens, no design branch. It is
written down once, or every close offers those stages again and holds the
architecture back waiting for them: `"capabilities": {"storage": false,
"http": true, "screens": true}` in `documentation/.dev-pipeline.json` (Edit,
the file's other keys kept; an absent key says nothing).

- **Who:** the session that closes the SRS, in the commit of that close.
- **From what:** the SRS, or the user's words. A document that is not there
  proves nothing: it may just not be written yet. The SRS does not say → ask.
- **The user hears it:** the block's line «нет у продукта» names the stages
  and the reason; say it with the offer.
- **An SRS version that adds storage, HTTP or a screen** takes the key out in
  the same commit. Forgotten, it shows as «!! запись устарела» once a document
  of that stage exists: settle that first, the record is not followed until then.

The refusal of a stage the product does have is not this record: it goes into
`"declined"`, for one version (`SKILL.md` → Asking before a transition).

## The offer

How it is asked is the iteration's choice (`SKILL.md` → Asking before a transition). «Только на развилках и остановках»: one
stage can start — its line and the start, no question; several — the question of point 1, since the order is a choice;
none — the line of point 4 and the end of the sitting.

1. **Offer every stage that can start now**, the table's order first. Two or
   more ready at once — after the API the architecture and the screen specs
   — are offered together: under a parent session each in its own nested
   session, in one session one after the other, and the user picks one,
   both, or the order.
2. **A stage another session holds is named, never offered**: «схема БД
   делается в сессии «<title>»». Offering it starts a second copy of the
   stage.
3. **A stage that waits is named with what it waits for**: «ТЗ на экраны
   ждут контракт API». Its inputs' stages are the offer when they can start
   here; when they run elsewhere, the line says so.
4. **Nothing can start here** — every stage left waits for work in another
   session: say what is waited for and where it is being done, and end the
   sitting with «Остановиться» as the only option besides waiting. Under a
   parent, the close report says «ЭТАП <stage> ЗАКРЫТ · ждёт: <stage> после
   <stage>» (`references/parent-session.md` → What comes back), and the
   parent starts that row when the stage it waits for closes.

Examples from the design branch:

- mockups closed, the schema runs in the other session: «ТЗ на экраны ждут
  API; схема БД делается в сессии «1.2.0 · 03 схема БД»; здесь работу
  завершаем» — options: wait, stop;
- mockups closed, looked at and checked, the backend not started (the
  order «сначала экраны», or a backend left for later): one line «ТЗ на
  экраны напишу, когда будет готов API» and the offer of the schema;
- the API closed, the architecture and the screen specs not done: offer
  both, in parallel.
