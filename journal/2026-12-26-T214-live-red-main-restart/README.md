# T214: B1229's live check, red main and changed code at once

What I did: added `live_red_main_and_code_change` to tests/test_loop_upgrade.py. It runs a real `loop.Run`
with the merge queue on, in a temp project whose main gate is red (a BROKEN file), while changed code waits for a
restart (`restart_due`, CODE['held']) and another merge thread keeps the restart off. Two tasks finish: C1
(critical, removes BROKEN) and N1 (ordinary). Result: neither is held for the restart (with the merge queue on,
`hold_merge` holds nothing: before restart_wait `restart_holds` says no, after it `held_too_long` says no), the
queue lands C1 first and N1 on the green main, no restart happens while a merge runs, and once nothing merges
`upgrade_tick` lets the restart go. So the deadlock B1229 fixed does not come back. All checks pass.

Tried first: expected N1 to be held past restart_wait; it is not (by design since B1229), so the test now
asserts what the code does.

**Not verified**: a real restart onto a newly installed version (the test stubs `restart_if_upgraded`,
`auto_upgrade`, `watch_code`): restarting a process from inside the gate would end the test itself.
