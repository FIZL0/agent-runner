# T89: B1107's skipped check: press Approve on a live pitch in a browser

Did: new suite `tests/test_web_pitch_approve_press.py`, on the pattern of T54's `test_web_by_hand_press.py`.
It builds a repo with `[run] approve = true` and a bare push remote, lands F1 and F2, opens pitch1 with F1 only,
draws the run page from that snapshot (frozen, so the page stays "as drawn"), then adds F2 to pitch1 and presses
Approve on the real run page in headless Chromium (CDP). Result: F1 pushed, F2 still waiting, remote at F1. Passes.

Mutation check: with `answer_argv` sending no keys, the suite fails (F1 and F2 both approved), so it does test B1107.

Tried that failed: first run had approve off; `config._cfg` is cached per root and fake_repo's `S.init` read the
settings before runner.toml was written; the test clears that cache.

I also started on the demo project (`run demo`) by hand, then moved to the suite; the demo was removed again.

No product code changed: B1107's fix works in a real browser.

**Not verified**: none (no person's phone browser; headless Chromium runs the same page code).
