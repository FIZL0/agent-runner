# T96: real ssh scan of omarchy-desktop

Ran `hosts.scan('omarchy-desktop', {})` from omarchy-corsairai against an empty dict (the real hosts list
was not written). It found 12 projects (Clay, TrueNAS, iFizBox, lumen, openmx, openmx-mods, opentennis,
opentennis-mods, partyboard, ps2-decomp-kit-linux, sidedrop, sunbird), each with an absolute path under
/home/ryha/repos and machine `omarchy-desktop`. `resolve_path('omarchy-desktop', '~/repos/x')` gave
/home/ryha/repos/x (the remote home, not this one). No code change was needed.

**Not verified**: the daily_tick automatic scan in a live run (it calls the same scan()); the real hosts file was left untouched on purpose.
