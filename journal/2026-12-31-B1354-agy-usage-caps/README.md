# B1354 agy usage caps (R31 Parity G1)

Did: `antigravity.cap()` reads `agy usage` (0% window, reset still ahead) for the pool a model draws on;
`note_cap()` parks antigravity in capped.json till that reset so fallback picks another model; `until`'s
`login:antigravity` now is a known check and waits (not yet) while a pool is used up, passing once usage is left.

Reproduced: the new test_antigravity checks run against main's until.py (copied in temporarily) FAILED:
"login:antigravity waits while its usage is used up: no provider named 'antigravity'; there is: claude, copilot,
codex, gemini, ollama". After the fix all checks pass; test_until passes too.

Not done here: calling `note_cap` from fallback.py's cap handling on a session end (fallback.py is not in this
task's files); filed as a follow-up.

**Not verified**: a real `agy` binary (not on this machine); tested with a fake agy and parsed usage text.
