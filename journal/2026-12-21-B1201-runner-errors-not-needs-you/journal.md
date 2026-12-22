# B1201: a task that fails on a runner or tool error must not reach Needs you

## What the person saw (iFizBox, on omarchy-desktop)
- B663: its `model:` field was garbled into `sonnet (still broken after R43: first say why R43's check missed it)`;
  every session failed with "There's an issue with the selected model", resumed in a loop, then ended in Needs you.
  (B1141 since blocks such a field: also Needs you.)
- F593: `run wait-for iphone15` said "no shared tool named iphone15; this project names none" though iFizBox's
  runner.toml has `[run.tools.iphone15]` (checked over ssh). Run by hand from the iFizBox checkout, a subfolder,
  it resolves; so the slot's agent ran it where `main_checkout()` of the cwd is not the project (a repo cloned
  inside the worktree): wait-for read the config from the cwd, not the slot's worktree.

## Before (main's code, my new tests copied into a worktree of main)
- tests/test_shared_tools.py: `FAIL B1201: run from a nested repo ...` got
  `(2, 'run wait-for: no shared tool named phone; this project names none ...')` — the same words as in iFizBox's slot log.
  Also FAIL for the tool named by its label / in another case.
- tests/test_model_check.py: `FAIL the session starts` (got True: blocked), `FAIL not blocked`, and the log said
  `B663 not started: its model: field is no model name; blocked`; retry_due did not exist.

## Fix
- shared_tools.cmd_wait_for reads the config and task from `AGENT_RUNNER_WORKTREE` (the slot's worktree) when set,
  and `resolve_name` finds a tool by its name or label in any case, spaces/dashes left out.
- model_check.refuse no longer blocks: logs, and slots.task_model drops a field that is no model name (default model).
- model_check.retry_due + loop.reap: a session whose last turn is an API error saying its model cannot be used
  is queued (the fallback path) to go on in the same slot on the kind's / `[models] code` model; nothing when it was
  already on that model (no loop).

## After
test_shared_tools, test_model_check, test_fallback, test_loop: all checks passed.

## Not verified
- A live slot on a really unavailable model: no account here lacks a model; covered by a faked transcript with the
  exact error text from iFizBox's slot log.
- The exact cwd the F593 agent stood in is not in its log (ANSI-mangled); the nested-repo cause is inferred from the
  message "this project names none", which only an empty config gives.
