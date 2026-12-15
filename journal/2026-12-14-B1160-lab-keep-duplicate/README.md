# B1160 Lab Keep on a near-duplicate

Keep in the lab chat (tools/lab_chat.py) ran `plan add` and, on exit 3 "already open, and may be the same work",
printed the raw refusal with its `plan note` / `--force` commands.

## Reproduced (before the fix)
Added to tests/test_lab_chat.py a plan stub that refuses like the real `plan add` (same stderr, exit 3).
On main's lab_chat.py it failed:
  FAIL the chat shows no command
  FAIL two buttons are offered
  FAIL the page draws the buttons
  KeyError: 'choices'

## Fix
- `same_work()` reads the task ids from the refusal; Keep holds the change and adds a chat line with two
  choices: "Add to F804 as a note" (`plan note ID TEXT`) and "File as new task" (`plan add ... --force`).
  A word-for-word twin (which --force never adds) gets only the note button.
- POST /lab/chat/keep takes {how, task}; the page draws the buttons under the last line, removed once pressed.
- After: test_lab_chat passes all checks (both buttons work, each once). Screenshot at 390px via `run shot`:
  both buttons shown, no overflow.

## Not verified
- The real `./run plan note` against the real TODO.md from the lab (would edit the live plan); the stub
  checks the arguments passed, and `plan note` takes `ID TEXT` per plan.py's command table.
