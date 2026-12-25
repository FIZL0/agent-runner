# B1217: hidden slots hang on Claude Code's trust dialog

Cause: the slot preparation trusted only the slot worktree (`~/runs/comeover/sN`) in ~/.claude.json, but the
newer dialog asks "Trust this repository? <main checkout>, opened from <worktree>": the main checkout was never
trusted. And a session at that dialog writes no transcript, so `watch.stalled` (quiet counted from the
transcript's mtime, 0 when there is none) never fired: 328 min with no word.

Fix:
- `slot_prep.trust` also trusts `state.ROOT` (the main checkout).
- new `trust_prompt.py`: the dialog's words (ANSI stripped) in the slot log after the session's header; the
  loop's `watch_stall` then logs an EV_STALLED line (events notify), rings, and ends the session.

Reproduced: `python3 tests/test_trust_prompt.py` on main's slot_prep failed:
"FAIL the main checkout is trusted too (the dialog asks about the repository)" (and trust_prompt did not exist).
After the fix: all checks passed. test_loop, test_slots pass.

**Not verified**
- A real fresh project's hidden slot with the newer Claude Code: this machine has Claude Code 2.1.356, whose
  binary holds no "opened from" text, so the dialog cannot be shown here; whether the newer version keys the
  repository's trust by the main checkout's path under `projects` is inferred from its wording.
