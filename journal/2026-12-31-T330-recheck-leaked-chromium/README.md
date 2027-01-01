# T330: rerun B1360's check with a real leaked Chromium

Started a real headless Chromium (`--user-data-dir=/tmp/claude-1000/t330/prof-real1`) through
`systemd-run --user` with `sh -c 'chromium … &'`, so its parent became `systemd --user` (a true orphan);
Chromium moved itself to an app-*.scope. Its /proc cmdline was the rewritten one-string form
(`--ozone-platform=wayland …` flags first, spaces for NULs): the B1360 case.

`waste.look()` found it: kind `browser`, act `end?`, profile `/tmp/claude-1000/t330/prof-real1`.
A `Watcher` in `end` mode (second look 0) ended it on tick: no chromium with that profile left,
and the profile folder was removed. B1360's fix holds. No code change.

Tried first: `setsid -f chromium …` from the session: the orphan goes to the slot shim (a subreaper),
not init, so waste rightly ignores it. `hyprctl dispatch exec` failed (Lua config syntax).

**Not verified**: none.
