---
name: continue
description: >-
  User command: says where the project stopped, from its files, and asks the next step. In chat, «где я» is pipeline.
disable-model-invocation: true
---

# Continue the project

A new session remembers nothing of the last one; the project's files do. This command reads them and puts the user
back at the right stage.

1. Run `python3 "${CLAUDE_SKILL_DIR}/../pipeline/scripts/where_am_i.py"` from the project's root. Its output is the
   evidence — never what an earlier session seemed to say. Exit code 2 with a list of projects: the repository holds
   several, so put the script's question to the user in its own words and run it again with the folder they chose —
   every script of this session gets that folder. An iteration open only by its branch («Итерация … открыта
   по ветке») is read by the script without switching: asking where the project is must not move the user's folder.
   The `open_iteration.py` command it prints runs with the answer that continues the work, not before
   (`where-am-i.md`, п. 2).
2. Read the output by `pipeline` → `references/where-am-i.md` (`${CLAUDE_SKILL_DIR}/../pipeline/references/where-am-i.md`):
   it owns which open point comes first.
3. Answer in plain Russian: where the project is, what is done, what is stale or waiting, and the next step — asked as
   `pipeline` → «Asking before a transition» asks it (run, skip, or stop). Start nothing before the answer.
4. In a parent session (`pipeline` → `references/parent-session.md`), the answer starts the iteration's sessions: in
   that turn open **every** session the session list has not opened yet, then send «начинай» to the one the answer
   chose — not that one alone.
