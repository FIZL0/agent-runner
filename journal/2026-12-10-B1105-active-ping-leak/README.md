# B1105 raw ESC]7717;active BEL in a chat's input

Reproduced: new test in tests/test_session_frame.py feeding ACTIVE split in two reads at every cut failed on main (13/13 leaked the bytes); also the frame sent the ping before the attach was up (before its terminal is raw, the tty echoes it as `^[]7717;active^G` — the "freshly opened chat" case).

Fix:
- attach.Typed holds a trailing partial ACTIVE (2+ bytes, `ESC ]…`) until the next read; a lone trailing Esc is sent at once (it is a key), and if the next read starts with the rest of ACTIVE, that rest is taken out. So at that one cut the agent gets a lone Esc.
- session_frame: `active()` sends nothing until the session has drawn (`drew`), i.e. the attach is up.

After: test passes; tests/test_attach.py passes.

**Not verified**: opening a real chat on the live run page by hand and looking at the input line — the race is timing-dependent; the before-attach path is covered by the `drew` guard only by reasoning (ttyd echo in cooked mode).
