# B1093: a concept page and DECIDE from a chat in another project (opentennis)

Cause found (reproduced): opentennis's runner.toml sets `notes = "context/notes"`, but the control brief told every
chat to write its option-tasks file under `.runner/option-tasks/` of the main checkout. opentennis has no `.runner/`
the run reads, so the file the chat wrote (or meant to write) never reached that run's Needs you. The concepts guide
also told the chat to publish every concept page to claude.ai with the Artifact tool.

Fix:
- `control.option_tasks_place`: the brief names the real notes folder (`context/notes/option-tasks/`, or an
  absolute one), "here, even for another project".
- `guide concepts`: write the page as a file and file it with `plan concept "…" --file page.html` (no `--page`):
  kept on the run page, shown embedded; the Artifact tool only when the person asks for a claude.ai page.
- `plan concept` takes `--file` alone (the copy becomes /concept/<K id>).

Before/after: `before.txt` (5 FAIL on main's code) and `after.txt` from `tests/test_control_option_place.py`.
The control brief is now 9488 of 9500 chars in the Windows-long test: little room left.

I could not find the opentennis chat's transcript on this machine (no ~/.claude/projects entry for opentennis), so
the exact path it wrote to is not known.

**Not verified**: a live opentennis control chat opening a concept embedded with its DECIDE buttons: it needs a
person's chat session in that project; covered here only through the brief text and `plan concept` tests.
