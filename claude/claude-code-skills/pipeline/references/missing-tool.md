# A program the check needs is not on this machine

Read when a stage has to run an outside program — a linter of the CI file, a scanner, a renderer, `gh` — and the machine
does not have it. One order for every stage, so that nothing is installed behind the user's back and no check is dropped
in silence.

1. **Docker first**, when the stage's own text gives an image and its version; no image named there → step 2. It works → no
   question, nothing to say.
2. **Asked once in this project already** — the program is in the list `"tools_declined"` of
   `documentation/.dev-pipeline.json` → go to 4. The program has appeared since → the check simply runs: the record
   forbids the question, not the check.
3. **One question** — `transition-texts.md` → A program is missing: what is missing, what it checks, the ready command for
   this system, at an exact version where the installer takes one.
   - **Yes** → run that command and nothing beyond it, then the check. A command that wants an administrator's password
     or a sign-in is the user's to run: give it to them and wait.
   - **No** → add `"<program> · <reason>"` to that list (Edit, the file's other keys kept; the user's words, «пользователь
     отказался» when they gave none) and commit the file by its path. The answer is the project's, not the version's: asked
     again at every stage, it would only teach them to press «нет».
   - **Nobody to ask** (a run without the user, `unattended.md`): no install and no record; go to 4.
4. **The stage closes without the check, and its report says so**: «не проверено: <что> — нет <программа>». Never leave
   the line out, also when the refusal is an old one: a check nobody named reads as passed.

An executor neither asks nor installs. It finishes what does not need the program and names in its report the program and
what stayed unchecked; the session goes through this list and runs the check itself or sends it back.

Not this rule: a dependency of the project — that is a change of the project and belongs to a plan — and a check that
has a way without the program, which its stage's text gives.
