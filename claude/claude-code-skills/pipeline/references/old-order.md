# An iteration of the old order

Read when `scripts/where_am_i.py` says «Порядок этапов — прежний». Until 1.2.322 the stands were built inside the release
stage, after the audit, and CI came last. An iteration opened then is finished that way: its sessions, their titles and the
refusals recorded by earlier plugins carry the old numbers, and a renumbering halfway would offer a stage that is done and pass over one that
is not.

**What decides.** The iteration itself, not the plugin's version: `open_iteration.py` (under a parent session
`subsessions.py plan`) writes `"chain"` into `documentation/.dev-pipeline.json` when an iteration starts. A version whose
files are there with no such line is of the old order; the file goes with the branch, so another computer reads the same. The
next iteration starts with the line and goes by the chain of `SKILL.md`. An iteration `plan` renamed for another level keeps its
order, also when the rename stopped half way: git shows the move of its folder. With two iterations open, `"chain"` is a list,
a line for each. Do not add the line to an iteration under way.

**The order**: 6 repository skeleton → the meeting point; 7 mockups, 8 screen specs, 9 UI test cases → the meeting point; 10
document set check, 11 plan, 12 work, 13 UI acceptance, 14 security audit, then

| # | Stage | Skill | Then offer |
|---|---|---|---|
| 15 | Release: the stands when there are none, then the kit | `deploy-topology`, `MODE kit` (it starts with the stands by itself — `references/kit-mode.md`) | `operations-doc` |
| 16 | Operations document | `operations-doc` | `ci-pipeline` |
| 17 | CI workflow | `ci-pipeline` | nothing — the iteration's close |

Everything else in `SKILL.md` holds: read its stage by the name, not by the number. The numbers the scripts print are
already the iteration's own.

**A stand is needed before stage 15** — the browser suite at the end of `work`, the UI acceptance run. The question is
«Тестового стенда нет…» (`references/transition-texts.md` → No stand); on a yes `deploy-topology` `MODE stands` runs
then, and stage 15 is left with the kit. Under a parent session it is the release session that does it, and it is usually
open already, waiting: send it «начинай: /dev-pipeline:deploy-topology MODE stands», and when it reports the stands,
`subsessions.py … mark <its row> ждёт` — the kit follows in the same session in its turn. `subsessions.py … add deploy` is for
a list with no release row at all; beside a waiting one it would open a second release session.

**The two checks after the code go one after the other**, each with its own question, its own fix plan and its own re-check: the UI
acceptance, its fixes, then the audit and its fixes. `references/two-checks.md` does not apply, except its One build for both, and the scripts do not
offer the two together.

**CI earlier** is the user's word, not an offer: they ask for it, the stand exists → run `ci-pipeline`, and the chain goes on
from where it stood.
