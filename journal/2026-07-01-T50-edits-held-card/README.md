# T50: check that a merge held by edits shows as a card under Needs you

Ran B1034's skipped check on a demo project: wrote an edits-held ask (B7) with `edits_held.held`, served
the run page (`serve_demo.py` here, then the real `run page-only`), and screenshotted it at 390 px (`probe.py` reads the page's state).

Found two bugs, both fixed here, since the check could not pass without them:
- The run page's snapshot failed with `AttributeError: 'NoneType' object has no attribute 'run'`: C93 moved
  `claude_login_line` into watch_usage.py, whose `C` is never set, as it was not in `state.FAMILY`. Added it.
  Filed as B1078 (critical), with a note that this branch fixes it. `tests/test_ui_model_need.py` failed on main because of it.
- The edits-held row's `detail` was a string, and the page's `needTap` reads `detail.steps`, so rendering threw
  and the whole Needs you list said "Nothing needs you" (F7's card was missing too). Now `edits_held.cards` builds detail
  with `need_detail.detail`, like every other item; the test checks for a dict with a steps list.

Result: the card "Bug B7 · Do this · the main checkout of the project: Commit or move aside your unsaved edits…"
shows under Needs you (needs-b7.png, page-only-b7.png).

Tried and failed: the screenshots first showed a stale image (same path reused); `--out` with a new name each time fixed that.
A server launched from outside the project read the ask files of the wrong folder (`asks.ask_file` uses the cwd's
config); real processes start in the project (page_only spawns with cwd=root), so I'm not treating that as a bug.

**Not verified**: the card on a live run with a merge that was actually held 30 min (I simulated the hold with
`held(..., now=+31 min)`); the merge-loop side is covered by test_merge.
