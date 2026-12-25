# F844 New project chat

Did:
- `agent_runner/new_project.py`: `agent-runner new-project NAME --summary .. --task "F: text | files: a" --in DIR`
  makes the folder (beside the current repo by default), README with the plan, .gitignore, runner.toml (setup's),
  git init + first commit, queues each task with `plan add` in the new project (slot env vars stripped so a slot's
  binding does not refuse it), and lists it on Runner Home (`home.add_project`).
- Quick ask `newproject` (ui_model_chat.QUICK_ASKS) whose first message tells Claude: no name at the start, plan
  first, then 3-5 name options, then run `new-project`. A "New project" chip on the chats home row.
- tests/test_new_project.py; test_ui_model_chat's quick-ask list updated.

Tried: `plan add` in a temp repo from inside a slot is refused (it is tied to this project) — hence `clean_env`.

**Not verified**
- A real end-to-end chat with Claude on the run page (needs a live run and a Claude session; the chat text and the
  command are tested separately). The chip's look was not screenshotted: `.chips` wraps, one more chip of the same kind.
