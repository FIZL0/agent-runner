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
