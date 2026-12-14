# T59: look of the Devices note (F671) in a browser

Built the run page with a stubbed fetch (`build.py`: snapshot, Tools, and `https-offer` in the
Install and Turn-on-https states), opened the Tools view and shot it with `run shot`
at 390 (light and dark) and 1280. Pictures here.

Result: the note "View it from anywhere with Tailscale" sits under Devices as one quiet card;
the title, one line of second text, one button, and in the serve state the command with Copy.
No sideways overflow at either width; dark mode reads well. Nothing to fix.

Tried: adding `class="btn"`/`.btns` to the note's buttons; the shot came out the same (plain
buttons are already styled), so I reverted it.

**Not verified**: the note on Runner Home (same function, `050-home.js`), and against a real
`tailscale` backend: the data was stubbed, not read from this machine.

Gate fix: tests/test_config.py failed on main ("status prints the line"): C93 moved the login code to watch_usage.py, which state.share never updated (not in FAMILY), so `run status` crashed with C=None. Added watch_usage to FAMILY.
Also: tests/test_watch.py mocked watch.C, but the login line moved to watch_usage (C93); the test now mocks watch_usage.C too. Tried reading state.C at call time in watch_usage: broke the test mocks, reverted.
