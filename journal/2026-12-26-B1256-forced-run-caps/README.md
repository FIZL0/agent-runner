# B1256: a --force run says the caps are ignored

Cause: `run --force` (what bare `agent-runner` starts in the background) bypassed the caps through `a.force`,
separate from FORCED, so STATE said `forced: false`, status printed HELD, and `force --off` changed nothing.

Before (main): `python3 tests/test_background_caps.py` printed
`FAIL a forced run at 95% with weekly_max 90 shows the caps-ignored line` (and the force --off / start_forced checks failed).

Fix: `cap_hold.start_forced` turns FORCED on at start for --force (a restart keeps what was set, so force --off stays off);
the loop reads only FORCED for the caps; `held_line` says "caps ignored: … `force --off` holds them" when forced past a cap
(status and the run page both show that line). guide.py tells agents to start with `agent-runner run N`.

After: all checks in tests/test_background_caps.py pass; test_cap_hold and test_loop pass.

Did not create ui_model_status.py: the existing held_line already feeds status and the run page.

**Not verified**: a live run at real 95% usage (needs a real account at that usage); covered by the unit test instead.
