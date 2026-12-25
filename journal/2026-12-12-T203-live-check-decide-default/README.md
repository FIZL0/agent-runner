# T203: live check of F838 (go with the recommended answer after a wait)

Ran auto_decide on copies of the real plans of every project in ~/repos (agent-runner, openmx, openmx-mods,
opentennis, ps2-decomp-kit, ps2-decomp-kit-win), 48 h wait:
- agent-runner: 1 DECIDE, F658 due -> "Add a setting listing extra DNS names counted as this machine" (the marked pick).
- openmx: 2 DECIDEs; R95 due -> "Ship them" (marked pick); B178 has no marked pick, so it stays.
- others: no DECIDEs.
round_() on the openmx copy reopened R95 with the answer note; due() was then empty; undo R95 put the
same DECIDE back word for word. No real plan was changed.

**Not verified**: a round by the live runner itself on a real plan (that would settle real asks the person
still holds); same-text merge had no real duplicate to show (none open now).
