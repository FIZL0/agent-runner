# B1144 Tools page terminal dies at once (lumen)

## What I did
Tried to reproduce on the main branch's code and on the live runner the person used (lumen on omarchy-desktop,
runner 0.127.0, through Runner Home over https on the tailnet). Every path gave a working shell:

1. `repro.py`: temp repo, this worktree's code (main, 7e4792cb9), the run app's /t/KEY/tool-ID proxy, real headless
   chromium loading the frame: `RESULT: OK prompt answered` (`echo $TERM $((6*7))` -> `xterm-256color 42`).
2. Same script on omarchy-desktop (as ryha, its ttyd 1.7.7): OK.
3. `live_probe.py` on omarchy-desktop against lumen's own run app (127.0.0.1:43647): term_open in
   /home/ryha/repos/lumen, page 200, token 200, WebSocket 101, prompt `lumen main ❯`, command answered: OK.
4. `home_probe.py` from this machine through https://omarchy-desktop...ts.net:8771/p/lumen/t/KEY/tool-ID/ (Home's
   WebSocket tunnel, tailscale serve in front): 101, prompt, answered: OK.
5. `home_browse.py`: the frame URL through Home in headless chromium: OK.
6. `page_browse.py`: the whole run page through Home, Tools > terminal > Project clicked, frame's xterm read:
   panel says "a terminal is open in /home/ryha/repos/lumen" and the shell answers, at 1280 and at 390 wide: OK.

Each opened terminal was ended afterwards (term_close / termhide).

So no check fails the way the person saw it. The existing test (tests/test_tools_terminal.py test_ttyd) already
opens a project terminal through the proxy and reads a prompt back, and passes.

## Hypotheses not confirmed
- The runner was restarted/upgraded between the report and now (a restart ends every Tools terminal; an open frame
  then shows ttyd's bare "Press Enter to Reconnect").
- The terminal was swept (15 min with nothing typed, or 45 s with no page connected) while its frame stayed open.
- A phone browser (iOS Safari) difference: not tried, no such device here for this.

## Not verified
- The person's own device/browser: unknown which; the iPhone here is iFizBox's test phone, not theirs.

Blocked with DECIDE: couldn't reproduce.

## 2026-12-15: reopened (reproduced by the person on agent-runner itself, desktop browser)
Tried again on this machine's live run app (127.0.0.1, `live_probe.py` and a new `page_direct.py`: the run page
itself in headless chromium, Tools > terminal > Project): both got a working shell (`xterm-256color 42`). So the
failure still does not reproduce here. Reading the code, the person's two facts fit one path: the frame's page is
served by ttyd (so ttyd was alive then), its WebSocket closed ('Press Enter to Reconnect'), and 45 s with no page
connected later the sweep ended ttyd (so pgrep found none). Why the WebSocket closed in their browser is not found.

Fix, as the brief asks: make it say why.
- ttyd's stderr goes to an unnamed temp file; its exit code and last line are said when it ends at once, when the
  panel polls an ended one, and in the frame's 404.
- 'open' only once ttyd serves its page (HTTP 200 with its login), not on a bare TCP connect.
- A swept terminal leaves its reason (no page connected for 45 s / 15 min idle / ttyd's exit) for 50 ids; term_read
  and the frame say it, and the panel shows it within one poll (5 s).
- The attach ttyd leak (c225 x5) is another area: filed as B1163.

Check: tests/test_tools_terminal.py test_why. On main's code: `FAIL ttyd that ends at once: its exit code and error
are said  {'ok': False, 'out': 'ttyd ended at once: the terminal could not open'}` (then a traceback: no _answers).
With the fix: all checks passed.

## Not verified
- The root cause of the WebSocket closing in the person's desktop browser: not reproduced here (headless chromium,
  direct and through Home, both work). With this change the panel now names the reason the next time it happens.

## Second session (2026-12-15): fix landed from wip/B1144
The person reproduced it on agent-runner itself: no ttyd for a /tool- path ran while the panel said "open". So the
ttyd ended (or was swept) and nobody was told why. Fix (from the earlier session's uncommitted work on wip/B1144):
ttyd's stderr goes to an unnamed temp file; open waits until ttyd serves its page (HTTP 200 with its login), not just
a TCP connect; a ttyd that ends at once is refused with its exit code and last stderr line; a swept/ended terminal
keeps its reason, which term_read, the panel and the frame's 404 page show.

Before (main's tools_terminal.py with the new test): `FAIL ttyd that ends at once: its exit code and error are said
{'ok': False, 'out': 'ttyd ended at once: the terminal could not open'}`, then AttributeError (_answers missing).
After: `python3 tests/test_tools_terminal.py` -> all checks passed.

The attach-ttyd leak (many ttyds per session id) is filed as a follow-up, not fixed here.

## Not verified
- The person's own browser showing the new reason line live: the real cause on their runner is still unknown; the
  next time it happens the panel now says why.
