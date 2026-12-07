# F467b: run shot --click / --wait

- `agent_runner/shot.py`: `--click SELECTOR` (repeatable, in order: waits for the element, clicks it with JS `.click()`), `--wait SELECTOR` (waits until it is on the page and takes room), both up to LOAD_WAIT s; a missing target or a wait that never shows exits 1 with a reason.
- `tests/test_shot.py` `test_click_wait`: a local page whose button opens a `<dialog>`; with the click, `--wait dialog[open]` passes; without it, it fails.
- Tried: `wait_for` default `limit=LOAD_WAIT` bound at definition, so the test's shortened wait was ignored; now read at call time.

**Not verified**: none (chromium is on this machine; the test ran it).
- Gate failed once in tests/test_web_work_swipe.py: removing its temp folder raced chromium's children still writing the profile; tests/_web.py in_tmp now ignores cleanup errors (as shot.py already does).
