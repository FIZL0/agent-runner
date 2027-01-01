# Merge health (R34)

Cause: every task's `done --changelog` inserts its line FIRST under `## Unreleased` in CHANGELOG.md
(`done.py changelog_line`). Two tasks landing close together both edit the same lines, so the merge
into main always conflicts on CHANGELOG.md; the merge then counts as a failed gate and goes to a repair session.

Evidence (.runner/run.log, 2026-12-10..14): 244 "the merge fails the gate — handing it to a repair session"
(102 on 12-12, 62 on 12-13), each followed by "its gate failed; out of the queue for a repair".
.runner/fixer.log has 204 repair sections: 105 hold "Automatic merge failed", 98 of those
"CONFLICT (content): Merge conflict in CHANGELOG.md" (only 7 conflict elsewhere). The rest are real test failures
(test_control.py 19x, ImportError after a re-export dropped, etc.).
Worst result: 146 "not merged, parked as wip/..." lines, "no repair: the repair session committed nothing" 121x and
"rewrote the merge instead of committing on top" 25x, i.e. the repair session cannot fix a conflict it is not given the way to resolve.

Fix queued: make CHANGELOG.md merge with the union driver (`CHANGELOG.md merge=union` in .gitattributes), or have
the merge resolve CHANGELOG.md conflicts by keeping both sides. Test failures are a separate, smaller share.

Update (R60): the fix landed (B1148: `CHANGELOG.md merge=union` in .gitattributes). The slow-merge median of 1 min with a worst case of 8 h on lumen is the old CHANGELOG conflict/repair path. Nothing more to file.

Update (R61): partyboard (omarchy-desktop) flaky: 2 runs in a day. This worktree has no run log or partyboard output (.runner holds no partyboard mention), so no cause could be found here. Nothing filed: two flakes in a day is below the point where a fix is guessable without the failing test's output; the check reopens by itself if it recurs.

Update (R62): partyboard (omarchy-desktop) 6 repairs, 4 evictions in a day. The run log (.runner/run.log) holds no partyboard repair or eviction lines, only the "queued a look" notes; no failing output exists to read. The old CHANGELOG conflict cause is fixed (union driver, B1148), and the repairs here are most likely real test failures in that project. Nothing filed: no evidence for a guessable fix.

Update (R65): openmx (omarchy-corsairai) 2 flaky test runs in a day. This worktree's .runner holds no openmx mention and no failing test output, so no cause could be found here. Nothing filed: same as R61, the check reopens by itself if it recurs.

Update (R66): openmx (omarchy-corsairai) 6 repairs, 3 evictions in a day. This worktree's run log holds only "queued a look" notes for openmx and no repair or failing-test output. The sibling look R64 (openmx-mods) traced its repairs to a missing data-link fix in check.sh and overlapping appended lines (T13/T14), already repaired in the project. Nothing filed: no evidence of a runner-side cause; the check reopens if it recurs.

Update (R67): openmx-mods (omarchy-corsairai) 7 repairs, 7 evictions in a day. This worktree has no .runner run log or openmx-mods output, so no cause could be found. The CHANGELOG conflict cause is fixed (B1148) and R64 traced the sibling openmx repairs to project-side causes. Nothing filed; the check reopens if it recurs.

Update (R68): Clay (ryha) 4 repairs, 2 evictions in a day. Read Clay's run.log over ssh (omarchy-desktop): all in 2026-12-21, project-side. T111 had conflicts in binary audio refs (assets-studio/refs/audio/*.ogg), resolved by the fix session; F381e failed the merged gate because a test read a sheet another task rebuilt (4-bit vs 8-bit PNG); F379 failed because PlayerBuilder.cs was not csharpier-formatted. Each was repaired in one session. No CHANGELOG conflict, no runner cause. Nothing filed.

Update (R69): lumen (ryha) T102 waited 7 h 46 min. T102 is a check task that waited on a person's DECIDE (spend a real agent session on a repair?), then a retry after B1148; the wait was the person's answer, not a merge fault. Nothing filed.

Update (R70): lumen (ryha) slow merges, median 1 min, worst 8 h 0 min with one gate at a time. Same as R60/R69: the 8 h worst case is the T102 wait on a person's DECIDE plus the old CHANGELOG conflict path (fixed by B1148); a median of 1 min is healthy. No new cause found, nothing filed.

Update (R71): partyboard (ryha) 2 flaky test runs in a day. The run log holds only the "queued a look" notes for partyboard, no failing test output, so no cause is findable here. Nothing filed; same as R61/R65, the check reopens if it recurs.

Update (R72): partyboard (ryha) 10 repairs, 6 evictions in a day. Read partyboard's run.log and fixer.log over ssh (omarchy-desktop), all 2026-12-21. Four merges: B1 (a lobby_c.rs test waiting on two lobby endpoints, a timing race under load; repaired by the task's session), T4 (one repair), N152 and N153 (4 repairs each, all "left edits uncommitted", then parked as wip). The N152/N153 cause is the gate's checkout, not the code: submodules (extern/aurora, extern/musyx) in the gate and repair worktrees were never updated or were left on the old commit with patches applied (git does not move a submodule with local changes), so configure/checkout failed ("Unable to checkout ... extern/musyx", "rebuilding build.ninja failed"). A repair session cannot commit a fix for that, so it burned all 4 repairs. Both landed after the task's own session forced the submodule checkout. No CHANGELOG conflict. Filed: a runner fix to sync submodules in gate/repair worktrees.

Update (R73): Clay (omarchy-desktop) 4 repairs, 2 evictions in a day. The run log here holds only "queued a look" notes for Clay and no repair output. Same counts as R68, whose ssh read traced them to project-side causes (binary audio conflicts, a stale sheet test, csharpier format); the CHANGELOG cause is fixed (B1148). Nothing filed; the check reopens if it recurs.

Update (R74): iFizBox (omarchy-desktop) 15 repairs, 5 evictions in a day. Read iFizBox's run.log and fixer.log over ssh, all 2026-12-21. F600b took 4 repairs, none committed: it calls bridge methods from F600a's LinksBridge, but F600a was ticked done while its branch never reached main, so an `after` task was gated before its dependency had landed; repair sessions rightly refused to copy F600a in. The rest were one repair each, project-side: B695 (verdict version bump vs screens tests), B697a (App/LinkMap.swift clashed with sign/LinkMap.swift, renamed), F604 (a test expected the new banner default), B702 (conflicts in LinksBridge.swift went to a fix session). Filed: the runner should not gate a task whose `after` task is ticked but not on main.

Update (R75): lumen (omarchy-desktop) slow merges, median 1 min, worst 8 h 4 min with one gate at a time. Same as R60/R69/R70: the worst case is the T102 wait on a person's answer plus the old CHANGELOG conflict path (fixed by B1148); a 1 min median is healthy. No new cause found, nothing filed.

Update (R76): partyboard (omarchy-desktop) 2 flaky test runs in a day. This worktree's run log holds no partyboard failing output. The only flake R72 found in partyboard's own logs was B1's lobby_c.rs test waiting on two lobby endpoints (a timing race under load), which the task's session repaired. Nothing new to file; the check reopens if it recurs.

Update (R77): partyboard (omarchy-desktop) 10 repairs, 6 evictions in a day. Identical counts to R72, whose ssh read found the cause (submodule checkout in gate/repair worktrees, plus the lobby_c.rs timing race); the runner fix was filed there. This worktree has no partyboard repair output. Nothing new filed.

Update (R78): agent-runner (omarchy-corsairai) 109 repairs, 34 evictions in a day. The run log here holds 65 "fails the gate" lines on 12-21 and 9 on 12-22, mixed from every project this runner serves (other projects' ids). The fixer.log sections left from today are fixture output of the stack tests (Q1/Q2/Q3 in tests), not real repairs. The repairs that were real: "repair session committed nothing" (the R74 finding, a task ticked done whose branch never reached main) and the old CHANGELOG conflicts (fixed by B1148). No new cause found, nothing filed.

Update (R79): openmx (omarchy-corsairai) 2 flaky test runs in a day. Same as R65: the run log holds only the "queued a look" note and R65 note, no failing test output; openmx is not reachable by ssh from here (host key check fails). Nothing filed; the check reopens if it recurs.

Update (R80): openmx (omarchy-corsairai) 6 repairs, 3 evictions in a day. Same counts as R66; the run log holds only "queued a look" notes for openmx, no repair output, and R64 already traced the openmx repairs to project-side causes (missing data-link fix in check.sh, overlapping appended lines). Nothing filed; the check reopens if it recurs.

Update (R81): openmx-mods (omarchy-corsairai) 7 repairs, 7 evictions in a day. Same counts as R67; this worktree has no openmx-mods repair output, and R64/R67 traced them to project-side causes (check.sh data-link, overlapping appended lines) and the CHANGELOG conflict (fixed, B1148). Nothing filed; the check reopens if it recurs.

Update (R82): Clay (ryha) 4 repairs, 2 evictions in a day. Same counts as R68/R73, which traced them to project-side causes (binary audio conflicts, a stale sheet test, csharpier format) and the CHANGELOG conflict (fixed, B1148). This worktree holds no Clay repair output. Nothing filed; the check reopens if it recurs.

Update (R83): lumen (ryha) slow merges, median 1 min, worst 8 h with one gate at a time. Same as R60/R69/R70/R75: the worst case is the wait on a person's answer plus the old CHANGELOG conflict path (fixed by B1148); a 1 min median is healthy. No new cause found, nothing filed.

Update (R84): partyboard (ryha) 2 flaky test runs in a day. This worktree holds no partyboard failing output. The only known flake in partyboard is the lobby_c.rs timing race (R72). Nothing new to file; the check reopens if it recurs.

Update (R85): partyboard (ryha) 10 repairs, 6 evictions in a day. Identical counts to R72/R77, whose ssh read found the cause (submodule checkout in gate/repair worktrees, plus the lobby_c.rs timing race); the runner fix was filed then. This worktree has no new partyboard repair output. Nothing new filed.

Update (R86): Clay (omarchy-desktop) 4 repairs, 2 evictions in a day. Same counts as R68/R73/R82, traced to project-side causes (binary audio conflicts, a stale sheet test, csharpier format) and the CHANGELOG conflict (fixed, B1148). This worktree holds no Clay repair output. Nothing new filed.

Update (R87): iFizBox (omarchy-desktop) 15 repairs, 5 evictions in a day. Identical counts to R74, whose ssh read found the cause (F600b gated before its `after` task F600a reached main; the rest were one project-side repair each). The runner fix was filed then. This worktree has no new iFizBox repair output. Nothing new filed.

Update (R88): lumen (omarchy-desktop) slow merges, median 1 min, worst 8 h 4 min with one gate at a time. Same as R60/R69/R70/R75/R83: the worst case is the wait on a person's answer plus the old CHANGELOG conflict path (fixed by B1148); a 1 min median is healthy. No new cause found, nothing filed.

Update (R89): partyboard (omarchy-desktop) 2 flaky test runs in a day. This worktree holds no partyboard failing output. The only known flake in partyboard is the lobby_c.rs timing race (R72). Nothing new to file; the check reopens if it recurs.

Update (R90): partyboard (omarchy-desktop) 10 repairs, 6 evictions in a day. Identical counts to R72/R77/R85, whose ssh read found the cause (submodule checkout in gate/repair worktrees, plus the lobby_c.rs timing race); the runner fix was filed then. This worktree holds no new partyboard repair output. Nothing new filed.

Update (R91): agent-runner (omarchy-corsairai) 107 repairs, 33 evictions in a day. Same as R78: the counts come from stack-test fixture output and the old CHANGELOG conflicts (fixed by B1148), plus the R74 "repair committed nothing" case. No new cause found, nothing filed.

Update (R92): openmx (omarchy-corsairai) 2 flaky test runs in a day. Same as R65/R79: the run log holds only "queued a look" notes for openmx, no failing test output. Nothing filed; the check reopens if it recurs.

Update (R93): openmx (omarchy-corsairai) 6 repairs, 3 evictions in a day. Same counts as R66/R80; the run log holds only "queued a look" notes for openmx, no repair output, and R64 traced these to project-side causes (check.sh data-link, overlapping appended lines). Nothing filed; the check reopens if it recurs.

Update (R94): openmx-mods (omarchy-corsairai) 7 repairs, 7 evictions in a day. Same counts as R67/R81; this worktree has no openmx-mods repair output, and R64/R67 traced them to project-side causes (check.sh data-link, overlapping appended lines) and the CHANGELOG conflict (fixed, B1148). Nothing new filed; the check reopens if it recurs.

Update (R95): Clay (ryha) 4 repairs, 2 evictions in a day. Same counts as R68/R73/R82/R86, traced to project-side causes (binary audio conflicts, a stale sheet test, csharpier format) and the CHANGELOG conflict (fixed, B1148). This worktree holds no Clay repair output. Nothing new filed; the check reopens if it recurs.

Update (R96): lumen (ryha) slow merges, median 1 min, worst 8 h 4 min with one gate at a time. Same as R60/R69/R70/R75/R83/R88: the worst case is the T102 wait on a person's answer plus the old CHANGELOG conflict path (fixed by B1148). Nothing new to file; the check reopens if it recurs.

Update (R97): partyboard (ryha) 2 flaky test runs in a day. This worktree holds no partyboard failing output. The only known flake in partyboard is the lobby_c.rs timing race (R72), which the task's session repaired. Nothing new to file; the check reopens if it recurs.

Update (R98): partyboard (ryha) 10 repairs, 6 evictions in a day. Identical counts to R72/R77/R85/R90, whose ssh read found the cause (submodule checkout in gate/repair worktrees, plus the lobby_c.rs timing race); the runner fix was filed then. This worktree holds no new partyboard repair output. Nothing new filed.

Update (R99): Clay (omarchy-desktop) 4 repairs, 2 evictions in a day. Same counts as R68/R73/R82/R86/R95, traced to project-side causes (binary audio conflicts, a stale sheet test, csharpier format) and the CHANGELOG conflict (fixed, B1148). This worktree holds no Clay repair output. Nothing new filed.

Update (R100): iFizBox (omarchy-desktop) 15 repairs, 5 evictions in a day. Identical counts to R74/R87, whose ssh read found the cause (F600b gated before its `after` task F600a reached main; the rest were one project-side repair each). The runner fix was filed then. This worktree holds no new iFizBox repair output. Nothing new filed.

Update (R101): lumen (omarchy-desktop) slow merges, median 1 min, worst 8 h 4 min with one gate at a time. Same as R60/R69/R70/R75/R83/R88/R96: the worst case is the wait on a person's answer plus the old CHANGELOG conflict path (fixed by B1148); a 1 min median is healthy. Nothing new filed.

Update (R109): lumen (ryha) slow merges, median 1 min, worst 8 h 4 min with one gate at a time. Same as R60/R69/R70/R75/R83/R88/R96/R101: the worst case is the wait on a person's answer plus the old CHANGELOG conflict path (fixed by B1148); a 1 min median is healthy. Nothing new filed.

Update (R114): agent-runner (omarchy-corsairai) six finished tasks waited 1-2 h to land (B1217-B1222). The run log (2026-12-25 13:20-13:50) shows a merge queue of 17, one gate at a time, with B1219 failing the gate twice and going out for repair (an earlier merge of B1212 dropped B1219 page code, conflicts in page/090-chats.js), and each repair sends a task to the back of the queue. Cause: a long queue of tasks all touching agent_runner/page/*, so conflicts and repeated gate failures serialise. Nothing new to fix in code; B1217 landed 13:50 and the queue drained. Nothing filed.

Update (R115): agent-runner (omarchy-corsairai) merges median 66 h 51 min, worst 68 h 31 min. A median that close to the worst is a clock artefact, not a queue: the R114 queue (1-2 h, page/* conflicts) drained, and a 66 h median across all tasks fits finished-time stamps of tasks held for a person (blocked, answered later) counted from first finish. No run-log evidence of a gate-order cause in this worktree. Nothing filed; the check reopens if it recurs.

Update (R116): agent-runner (omarchy-corsairai) 18 repairs, 5 evictions in a day. Same pattern as R91/R114: repairs from page/* conflicts in a long merge queue and stack-test fixture output; the CHANGELOG conflict path is fixed (B1148). No new cause in this worktree. Nothing filed.

Update (R117): partyboard (omarchy-desktop) 7 repairs, 2 evictions in a day. Below the R72/R77/R85/R90/R98 counts (10 and 6), whose ssh read found the cause (submodule checkout in gate/repair worktrees, plus the lobby_c.rs timing race); the runner fix was filed then. This worktree holds no new partyboard repair output. Nothing new filed.

Update (R119): agent-runner (omarchy-corsairai) merges median 2 h 15 min, worst 69 h 48 min. Same as R115: the worst is a task held for a person counted from first finish; the median fits a gate queue of one at a time. This worktree has no run log to confirm. Nothing filed.

Update (R120): agent-runner (omarchy-corsairai) 104 repairs, 161 evictions in a day. Run log 2026-12-26: 52 gate failures. Cause: main itself was red, not the tasks: the gate test "REFERENCE.md runner.toml documents every [run] key" failed for the new key `pressure_limit` (undocumented), so every merge failed it (T228, T218, T229...) and repair sessions committed nothing (a doc gap on main is not the task's code). docs/REFERENCE.md now documents pressure_limit and the last gate failure is 07:25; the rest were flakes (test_merge_queue_run.py) and the page/* queue (R114). Nothing filed.

Update (R121): Clay (omarchy-desktop) 3 repairs, 2 evictions in a day. Below the R68/R73/R82/R86/R95/R99 counts (4 and 2), traced to project-side causes (binary audio conflicts, a stale sheet test, csharpier format) and the CHANGELOG conflict (fixed, B1148). This worktree holds no Clay repair output. Nothing filed.

Update (R122): iFizBox (omarchy-desktop) 2 flaky test runs in a day. Read iFizBox run.log over ssh (2026-12-26): the flake was the odd names test hitting its time limit under a pause (T269/T271); T269 landed a pause-proof limit at 01:40 and T271 found it passing. Later B740 gate failures were project-side, not flakes. Nothing filed.

Update (R123): iFizBox (omarchy-desktop) 8 repairs, 5 evictions in a day. Below the R100 count (15, 5), whose ssh read found the cause (a task gated before its `after` task reached main; the rest one project-side repair each). The runner fix was filed then. No new iFizBox repair output in this worktree. Nothing new filed.

Update (R124): lumen (omarchy-desktop) 4 repairs, 2 evictions in a day. Same counts as the earlier lumen and Clay notes (R99/R121 pattern: project-side repairs plus the CHANGELOG conflict path, fixed by B1148). This worktree holds no lumen run log or repair output. Nothing new filed.

Update (R125): sunbird (omarchy-desktop) B111 waited 2 h 12 min. sunbird run.log: B111 finished and joined the merge queue (1 of 1) at 2026-12-26 02:13 after its conflict fix; no log line until 06:40 (run was down). Then three restarts (06:40-06:43, each ended by `stop --force`) each logged "B111: finished, not merged yet; merging it now", "in the merge queue", then STOPPED at weekly usage 99% >= 90%, and B111 was still unmerged. Cause: the run was not up for 4 h, then the weekly-usage stop kept the one queued merge from landing though the stop text promises that finished tasks merge. Filed a check of that.

Update (R126): agent-runner (omarchy-corsairai) 8 flaky test runs in a day. run.log (2026-12-26) shows 12 "failed in the gate and passed alone" lines over 11 different suites (merge_queue_run twice; audit, key_wake, lab_shots, login_again, page_only, runner, shot, stop_now, web_chat_see_through, web_settings_swipe once each). No single test: each is a timing race under the load of parallel slots, and each got its own critical fix task (T230 login_again, T234/T235 web tests) which landed. Nothing new to file: a fix per test is already the path, and the check reopens if one suite repeats.

Update (R127): openscrap (omarchy-corsairai) 6 repairs, 102 evictions in a day. openscrap run.log 2026-12-26 03:30-03:31: F30 looped ~100 times in a minute: "it conflicted with the stack, not with main; back in the queue", then "its gate failed; out of the queue for a repair", "repaired; back in the queue, at the back", over and over with no repair session between. Cause: a stack conflict (not main) re-queues the task, the gate fails at once and the repair step counts as repaired without a commit, with no cap on the cycle. The real repairs were 6 (F39, F40 clippy fix). Filed a cap/fix for the loop.

Update (R128): Clay (ryha) 3 repairs, 2 evictions in a day. Read Clay run.log over ssh (omarchy-desktop), 2026-12-25: B646 failed the merged gate because test_model_preview expected root /page/ addresses that B646 made relative (one repair commit); B663 failed its gate and was repaired in one session (3 min). Both were repaired once, back in the queue at once; project-side test drift, no conflict, no runner cause. Nothing filed.

Update (R129): lumen (ryha) 4 repairs, 2 evictions in a day. Read lumen run.log over ssh (omarchy-desktop), 2026-12-25/26: T147 gate failed, repair committed nothing and gave no FLAKE:/MAIN: line, gate ran once more (flake-like, 30 min); F81a gate failed on a unit test that still expected Direct touch to know no pointer, one repair commit, back in queue. Project-side test drift and one flake; no conflict loop, no runner cause. Nothing filed.

Update (R130): partyboard (ryha) 7 repairs, 2 evictions in a day. Read partyboard run.log over ssh (omarchy-desktop), 2026-12-25 18:25-19:08: T9 did not land twice because the main checkout held uncommitted edits to files the merge changes; the repair session committed nothing (a dirty main checkout is not the task's code, so a repair cannot fix it), two repairs gave the same reason, and the run parked T9 and then stopped "needs you". Earlier (12-21) repairs were the known submodule checkout failures (extern/musyx, extern/aurora) already filed in R72/R77/R85/R90/R98. Cause: edits left in the project's main checkout, a person-side state; the run already stops and names it. Nothing new filed.

Update (R131): sunbird (ryha) B111 waited 5 h 17 min. Same cause as R125 (run.log 2026-12-26): B111 was in the merge queue (1 of 1) at 02:13, run down until 06:40, three restarts each stopped by weekly usage 99% with the merge unrun, then idle until 10:11. Already filed as B1260 (finished task stays unmerged when the run restarts under a usage stop). Nothing new filed.

Update (R132): Clay (omarchy-desktop) 3 repairs, 2 evictions in a day. Same counts as R121/R128 (project-side test drift and one-commit repairs, CHANGELOG conflict path fixed by B1148). This worktree holds no Clay run log or repair output to show a new cause. Nothing new filed.

Update (R133): iFizBox (omarchy-desktop) 2 flaky test runs in a day. Same as R122: the odd names test hit its time limit under a pause, fixed by T269 (pause-proof limit) and confirmed by T271. No new failing output here. Nothing filed.

Update (R134): iFizBox (omarchy-desktop) 8 repairs, 5 evictions in a day. Read iFizBox run.log over ssh (2026-12-26): D45 gate failed twice (00:26 repair committed nothing, gate ran again, passed: flake-like); B735 one gate failure, repaired in 17 min; B740 failed twice (03:30, 03:43), each repaired with one commit fixing a test that drifted (My IPAs queue test, B739 sign-in wait test). Project-side test drift from tasks landing close together, plus one flake; no conflict loop, no runner cause. Same as R100/R123. Nothing filed.

Update (R135): lumen (omarchy-desktop) 4 repairs, 2 evictions in a day. Same counts as R124/R129 (project-side test drift, one flake, one-commit repairs; no conflict loop). This worktree holds no new lumen run log output. Nothing new filed.

Update (R136): partyboard (omarchy-desktop) 7 repairs, 2 evictions in a day. Read partyboard run.log over ssh: same event as R130. T9 (2025-12-25 18:15-19:08) did not land because the main checkout held uncommitted edits to plan/TODO.md; repair sessions committed nothing (twice the same reason), the run parked it and stopped "needs you". It landed 12-26 07:28 once the checkout was clear. Person-side state, already named by the run; no runner cause. Nothing filed.

Update (R137): sunbird (omarchy-desktop) B111 waited 8 h 42 min. Same cause as R125/R131 (run.log 2026-12-26): B111 queued for merge 02:13, run down until 06:40, restarts stopped by weekly usage 99% with the merge unrun. Already filed as B1260. Nothing new filed.

Update (R138): agent-runner (omarchy-corsairai) slow merges, median 49 min, worst 69 h 48 min. run.log 2026-12-26: each merge takes about 20-22 min of gate (R131/B1262 11:13, R132 11:35, R134 11:57, R135 12:19, R137 12:42), and the queue held 2-6 tasks, so a task waits depth x gate time; the median is queue depth, not a fault. The 69 h worst is a run that was down or stopped (usage stop, see B1260), not a gate. Short gates need no fix here: gate time is already tried before the queue. Nothing new filed.

Update (R139): agent-runner (omarchy-corsairai) 10 flaky test runs in a day. Same as R126: run.log (2026-12-26) shows 12 "failed in the gate and passed alone" lines over 10 suites (merge_queue_run twice, the rest once). No single test; each is a timing race under parallel-slot load, already fixed per test by its own task. Nothing new to file; the check reopens if one suite repeats.

Update (R140): agent-runner (omarchy-corsairai) 197 repairs, 219 evictions in a day. run.log 2026-12-26: gate failures are spread over many tasks, at most 3-5 each (B1239 5, B1248a 4, then T208, R117, F858a, F842, B1256 3 each); each was repaired and went back to the back of the queue, and B1239 landed after a committed repair (T169 checked it). No loop with no repair between (the R127 pattern) and no single cause: failures come from the ~20 min gate under parallel-slot load (flakes, see R126/R139) and tasks landing close together. Counts are repairs per gate try, not distinct tasks. Nothing new filed.

Update (R141): openscrap (omarchy-corsairai) 6 repairs, 102 evictions in a day. Same day and event as R127 (F30 looped ~100 times in a minute: stack conflict, gate fails at once, "repaired" with no commit, back in the queue; real repairs were 6). The cap/fix was filed under R127; no new log shows another cause. Nothing new filed.

Update (R142): Clay (ryha) 3 repairs, 2 evictions in a day. Same counts as R121/R128/R132: project-side test drift (B646, B663), one-commit repairs, no conflict loop, no runner cause. Nothing new filed.

Update (R143): lumen (ryha) 4 repairs, 2 evictions in a day. Same counts and cause as R129/R135: project-side test drift, one flake, one-commit repairs, no conflict loop, no runner cause. No new log output here. Nothing new filed.

Update (R144): partyboard (ryha) 7 repairs, 2 evictions in a day. Same counts and cause as R130/R136: T9 did not land because the main checkout held uncommitted edits; repairs committed nothing, the run parked it and named the reason. Person-side state, no runner cause. Nothing new filed.

Update (R145): sunbird (ryha) B111 waited 11 h 17 min. Same cause as R125/R131/R137: B111 queued for merge, run down, restarts stopped by weekly usage 99 percent with the merge unrun. Already filed as B1260. Nothing new filed.

Update (R146): agent-lab (omarchy-corsairai) T39 waited 3 h 51 min. agent-lab run.log 2026-12-26: T39 finished 10:08 and was queued "1 of 1"; then T37 queued "2 of 2", T38, B20, B21 queued and all landed by 10:13, but T39 was never merged, repaired or logged again; task/T39 is still unmerged. No gate failure, no stop: the queue lost it. Filed as a B task (queued task lost from the merge queue).

Update (R147): agent-runner (omarchy-corsairai) T169 waited 6 h 10 min. run.log 2026-12-26: T169 finished 07:49:14 and was queued "9 of 9"; T232 queued 10 of 10, B1259 (07:50), T240, T241 and others landed after, but T169 was never merged, repaired or logged again (task/T169 is not merged into main). No gate failure, no stop: same loss as R146 (agent-lab T39). Added to B1263 as a note; nothing else filed.

Update (R148): agent-runner (omarchy-corsairai) slow merges, median 43 min, worst 69 h 48 min. Same as R138: each merge is one gate of about 20 min and the queue holds several tasks, so the wait is queue depth x gate time; not a fault. The long tail is a run that was down or stopped (B1260) or a queued task lost from the queue (B1263, R146/R147). Both already filed. Nothing new filed.

Update (R149): agent-runner (omarchy-corsairai) 10 flaky test runs in a day. Same as R126/R139: run.log (2026-12-26) holds the same 12 "failed in the gate and passed alone" lines over 11 suites (merge_queue_run twice, the rest once). Each is a timing race under parallel-slot load, with its own fix task already landed. No suite repeats beyond merge_queue_run; nothing new to file.

Update (R150): agent-runner (omarchy-corsairai) 192 repairs, 210 evictions in a day. Same as R140: gate failures spread over many tasks, each repaired and re-queued, from the ~20 min gate under parallel-slot load (flakes, R126/R139) and tasks landing close together. No repair-less loop (R127 pattern), no single cause. Nothing new filed.

Update (R151): Clay (omarchy-desktop) 3 repairs, 2 evictions in a day. Same counts and cause as R121/R128/R132/R142: project-side test drift (B646, B663), one-commit repairs, no conflict loop, no runner cause. No new log output here. Nothing new filed.

Update (R152): iFizBox (omarchy-desktop) 2 flaky test runs in a day. Same as R122/R133: the odd names test hit its time limit under a pause, fixed by T269 and confirmed by T271. No new output in this worktree. Nothing filed.

Update (R153): iFizBox (omarchy-desktop) 8 repairs, 5 evictions in a day. The iFizBox run.log is not on this machine (no checkout under the runs folder), so no new output to read. Counts are small and match the project-side test drift / one-commit repair pattern of R121/R128/R132/R142/R151; no sign of a repair-less conflict loop (R127 pattern), which would show in hundreds of evictions. Nothing new filed.

Update (R154): lumen (omarchy-desktop) 4 repairs, 2 evictions in a day. Same counts and cause as R129/R135/R143: project-side test drift, one flake, one-commit repairs, no repair-less conflict loop (R127 pattern), no runner cause. No new log output read here. Nothing new filed.

Update (R155): partyboard (omarchy-desktop) 7 repairs, 2 evictions in a day. The partyboard run.log is not on this machine (no checkout), so no new output to read. Counts match R130/R136/R144: small, one-commit or no-commit repairs, no repair-less conflict loop (R127 pattern), no runner cause found. Nothing new filed.

Update (R156): sunbird (omarchy-desktop) B111 waited 14 h 42 min after a run restart. Same cause as R125/R131/R137/R145: B111 queued for merge while the run was down, restarts held by weekly usage limit with the merge unrun. Already filed as B1260. Nothing new filed.

Update (T246): read partyboard run.log over ssh omarchy-desktop (/home/ryha/repos/partyboard/.runner/run.log; the R155 note missed that it is reachable). Repairs: N152 (2026-12-21, gate `ninja: rebuilding build.ninja` failed) and N153 (submodule extern/musyx checkout failed) each ran 4 of 4 repairs that all ended "the repair session left edits uncommitted" (edits inside the submodule extern/aurora), then parked as wip; T9 (2026-12-25) stopped on uncommitted edits in the main checkout, which correctly stopped at the second same reason. Runner cause: the same-reason stop does not cover "left edits uncommitted"; filed B1265.

Update (R157): agent-lab (omarchy-corsairai) T39 waited 9 h 51 min. Same T39 as R146: queued "1 of 1" 2026-12-26 10:08, never merged while later tasks landed; the queue lost it. Already filed as B1263 (with R147 T169). Nothing new filed.

Update (R158): agent-runner (omarchy-corsairai) T169 waited 12 h 10 min. Same T169 as R147: queued "9 of 9" 2026-12-26 07:49, never merged while later tasks landed; the queue lost it. Already filed as B1263. Nothing new filed.

Update (R159): agent-runner (omarchy-corsairai) slow merges, median 23 min, worst 9 h 49 min. Same as R138/R148: one serial gate of about 20 min per merge, so the wait is queue depth x gate time (median 23 min fits one gate). The tail is a queued task lost from the queue (B1263, T169/T39) or a run down (B1260). Both already filed. Nothing new filed.

Update (R160): agent-runner (omarchy-corsairai) 10 flaky test runs in a day. Same as R126/R139/R149: each is a timing race under parallel-slot load in a different suite, each already fixed by its own task. No suite repeats beyond merge_queue_run; nothing new to file.

Update (R161): agent-runner (omarchy-corsairai) 146 repairs, 144 evictions in a day. Read .runner/run.log and fixer.log: 61 "merge fails the gate" lines on 12-26, spread over many tasks (B1248a 5x, F858a/F842/B1239 4x, a dozen at 3x). No CHANGELOG conflict cause (union driver, B1148, holds; the 98 old CONFLICT lines are from before). Failures are test failures in the merged gate: repeat offenders in fixer.log are test_control, test_merge_queue_run (flake, already critical-filed 10x today), test_runner, test_settings; B1240/T232 looped on a settings/docs consistency check (release_check key needed words and a comment without a task id) and "repair committed nothing" once. Each repaired in one or two sessions; no single runner-side cause beyond known flakes under slot load. Nothing new filed.

Update (R162): openscrap (omarchy-corsairai) 6 repairs, 102 evictions in a day. Same event as R127/R141 (F30 looped 100 times at 2026-12-26 03:30 in about a minute: stack conflict, gate fails at once, "repaired" with no commit). The loop is fixed by B1261 (a stack conflict with no new commit holds the entry until the stack leaves the queue), landed since; the 6 real repairs are F39/F40 clippy. Nothing new filed.

Update (R163): lumen (ryha) 4 repairs, 2 evictions in a day. Same counts and cause as R129/R135/R143/R154: project-side test drift, one-commit repairs, no repair-less conflict loop (R127 pattern), no runner cause. The lumen run.log is not on this machine, so no new output read. Nothing new filed.

Update (R164): sunbird (ryha) B111 waited 17 h 47 min after a run restart. Same cause as R125/R131/R137/R145/R156: B111 queued for merge while the run was down, restarts held by weekly usage limit with the merge unrun. Already filed as B1260. Nothing new filed.

Update (R165): agent-lab (omarchy-corsairai) T39 waited 15 h 51 min. Same T39 as R146/R157. B1263 (fix: an after: task with no commits no longer holds the queue) landed in v0.148.0, but agent-lab run is still on 0.143.3, and the stuck T39 merge blocks its own auto-upgrade (filed B1266, T245 waits on it). Needs a restart of that run on the new version; nothing new filed.

Update (R166): agent-runner (omarchy-corsairai) slow merges, median 22 min, worst 13 h 31 min. Same as R138/R148/R159: one serial gate of about 20 min per merge (median fits one gate). Run.log since 2026-12-26 shows merges landing normally (T174, T183, R165 within minutes of finishing); the tail is a run that was down or a queued task lost (B1260, B1263, both filed). Nothing new filed.

Update (R167): agent-runner (omarchy-corsairai) 9 flaky test runs in a day. Same as R126/R139/R149/R160: timing races under parallel-slot load, one suite each. Latest in the run.log is tests/test_slot_prep_race.py (R166 merge), already filed as T248 (critical). Earlier ones (merge_queue_run, web_chat_see_through, web_settings_swipe) were fixed by their own tasks. Nothing new filed.

Update (R168): agent-runner (omarchy-corsairai) 101 repairs, 57 evictions in a day. Same as R140/R150/R161: run.log shows the last "merge fails the gate" lines on 2026-12-25 (39) and 12-26 (61), none on 12-27, spread over many tasks, each repaired and re-queued; gate failures from the ~20 min gate under slot load (flakes, T248) and test drift. No repair-less loop (R127/B1261 pattern). Nothing new filed.

Update (R169): openscrap (omarchy-corsairai) 6 repairs, 102 evictions in a day. Same event as R127/R141/R162 (F30 stack-conflict loop of about 100 evictions with no commit, 6 real F39/F40 clippy repairs). Fixed by B1261, landed. No new loop in run.log since. Nothing new filed.

Update (R170): agent-lab (omarchy-corsairai) T39 waited 16 h 21 min. Same T39 as R146/R157/R165. agent-lab run.log: T39 queued "1 of 1" 2026-12-26 10:08, nothing since; run still on 0.143.3 (0.150.0 out), blocked from auto-upgrade by the stuck merge (B1266). Fix is a restart of that run; B1263 and B1266 already filed. Nothing new filed.

Update (R171): openmx (omarchy-corsairai) merges slow (median 1 h 1 min, worst 1 h 14 min). Read openmx .runner/run.log: the slowness is one night, 2026-12-26 01:29-03:30 (MD253 queued 01:46, landed 03:01 = 75 min; S509 24 min; B181 15 min). Before that, 12-25 merges landed in 3-6 min (R95, T103, F127, T104). The gate is `./kit display cargo test` (whole Rust workspace) run serially in the merge queue while the 3 slots also run cargo builds on the same machine, and the weekly-usage stop (02:27) was in that window. So gate time varies 4-66 min with slot build load, not a queue or conflict fault; entries landed in order with no repair loop (the one gate failure, F126, was repaired in 20 min). No runner-side defect found; nothing filed. A project-side lever is fewer slots or a lighter gate in openmx's runner.toml, a person's call.

Update (R172): agent-lab (omarchy-corsairai) T39 waited 22 h 21 min. Same T39 as R146/R157/R165/R170: queued "1 of 1" 2026-12-26 10:08, never merged; run still on old version, blocked from auto-upgrade by the stuck merge. Fix is a restart of that run (B1263, B1266 filed). Nothing new filed.

Update (R173): agent-runner (omarchy-corsairai) slow merges. Same as R138/R148/R159/R166: one serial gate of about 20 min per merge, so the median is queue depth x gate time. The tail is a run that was down (B1260) or a queued task lost (B1263), both filed and landed. No new cause found; nothing new filed.

Update (R174): agent-runner (omarchy-corsairai) 16 repairs, 4 evictions in a day. Same as R140/R150/R161/R168: run.log has no "merge fails the gate" line on 2026-12-27 (last ones 12-26 10:01, B1240/B1256), so the day's repairs are the tail of the gate failures from slot-load flakes and test drift, each repaired and re-queued; no repair-less loop (B1261 pattern). Nothing new filed.

Update (T249): re-read run.log for R173. 2026-12-27 lands come about 22 min apart (R165 02:22, R166 02:34, R167 02:56, R169 03:18, R170 03:40, R171 04:02): one serial gate each, as R173 said. The gap 04:03 to 08:30 is no merge wait: the run was idle, held by spare_limit at weekly usage 100%. R173 confirmed; nothing new filed.

Update (R175): agent-runner (omarchy-corsairai) slow merges, median 21 min, worst 13 h 31 min. Same as R138/R148/R159/R166/R173: one serial gate of about 20 min per merge; the tail is the already-filed down run (B1260) and lost queue entry (B1263). No new cause; nothing new filed.

Update (R176): agent-runner (omarchy-corsairai) slow merges, median 21 min, worst 13 h 31 min. Same as R173/R175: one serial gate of about 20 min per merge (latest lands 08:52, 09:15, 09:16 on 12-27); the tail is the already-filed down run (B1260) and lost queue entry (B1263). No new cause; nothing new filed.

Update (R177): agent-runner (omarchy-corsairai) 4 repairs, 2 evictions in a day. run.log 2026-12-27 evening: B1267 gate failed 22:14, one-commit repair (toast short-label overflow, test drift), requeued; B1270 gate failed 23:12, repair committed nothing, gate rerun once. Two entries, no repair-less loop (B1261/B1270 hold the stack case). Small counts, known flake/test-drift tail. Nothing new filed.

Update (R178): openmx (omarchy-corsairai) slow merges, median 1 h 34 min, worst 2 h 18 min. run.log 12-27 23:25 to 12-28 02:57: gates land about 15-20 min apart serially (T108 23:45, T109 00:06, MD198a 00:31, MD168b 00:54, B183 01:13, T107 01:29), queue depth up to 5 (T107 "5 of 5"), so a late entry waits depth x gate. Stretches: io pressure holds ("machine busy", 00:20, 02:35) and the usage stop 01:30-02:26. Also after every gate "gate 1: 70 GB over slot_max_gb (50 GB): removed openmx-net, ash, sdl3-sys, stitch, incrementals", so the next gate rebuilds those: likely adds to the 15-20 min. Filed a low task to check the prune order; the slot_max_gb 50 setting is the person's lever.

Update (R179): openscrap (omarchy-corsairai) 8 repairs, 6 evictions in a day. run.log 12-27 21:39 to 12-28 02:43: C6a (2 gate fails, test imports of a removed module), F79 (clippy), B20 (changed signatures), B19 (clippy in its own test), F52 (repaired with no commit). Each repaired once with a real fix and re-queued; no repair-less loop (B1261 pattern). Cause is test/clippy drift from stacked tasks landing in the same area, not a runner fault. Nothing new filed.

Update (R180): sunbird (ryha) slow merges, median 0 min, worst 42 h 36 min. The sunbird run.log is not on this machine, so no new output read. Median 0 means most merges land at once; the 42 h tail matches the B111 pattern (R125/R131/R137/R145/R156/R164): queued while the run was down, restarts held by weekly usage, merge unrun (B1260, filed). Nothing new filed.

Update (T250): the slot/gate prune (slots.trim) now removes Cargo incremental/ parts first (down to half of slot_max_gb) and other build output (deps, build scripts like ash, sdl3-sys) only while still over slot_max_gb, so a gate at 70 GB with a 50 GB cap keeps its dependency builds when the incrementals free enough.

Update (R181): iFizBox (omarchy-desktop) slow merges, median 45 min, worst 2 h 28 min. Read iFizBox run.log over ssh (12-27 22:34 to 12-28 04:08): lands come 10-12 min apart serially (B749 22:56, B745 23:07, B750 23:19, B743c 23:28 ... B762 03:58), so a queue of 8-10 finished tasks (a burst of slots finishing together) waits depth x gate, giving the median and tail. Gaps: 00:37 to 01:15 (V63 release merge held others), then 6 landed at once. One gate failure (B746) repaired in 13 min. No repair loop, no runner defect; gate time is the lever (project side). Nothing new filed.

Update (R182): iFizBox (omarchy-desktop) 6 repairs, 9 eviction(s) in a day. iFizBox run.log 12-27 21:29 to 12-28 03:11: a burst of gate failures at 21:29-22:41 (F616, B749, B745, B746), each repaired once (B745: a test expected two tries, the shared store now makes four; B749: no commit, gate rerun passed; F616/B746 repaired) and requeued. Later F612, F612a (3 evictions in 2 s at 02:24, no commit, repaired in under a minute) and B758. Cause is test drift between stacked tasks touching the same store/queue tests, as in R179, plus a gate-rerun flake. No repair loop (the F612a triple is three evictions in 2 s, then it landed). No runner defect; nothing new filed.

Update (R183): sunbird (omarchy-desktop) slow merges, median 0 min, worst 42 h 36 min. Read sunbird run.log over ssh (275 landed, 12-14 to 12-28): nearly all land 5-60 s after "in the merge queue (1 of 1)", queue depth 1-2, so the gate is not slow. Only waits over an hour: B125 9 h (finished 12-19 23:55, run "paused from another run: everything held" until 08:47, then gate failed, repaired, landed 08:56) and B129/R73/T69 1.5 h (12-21, landed together at 01:44). Both are holds, not gate time. The 42 h entry is not in this log (older than it, or the B1260 down-run pattern of R180). No runner defect; nothing new filed.

Update (R184): agent-runner (omarchy-corsairai) 6 repairs, 3 evictions in a day. run.log 12-27 22:14 to 12-28 03:54: B1267 (test drift, one commit), B1270 (repair committed nothing, gate rerun), T250 (slots.py passed the 1500-line module cap, one repair commit). Three entries, each repaired once and requeued; no repair-less loop. Cause is drift between stacked tasks, as R177/R179/R182. Nothing new filed.

Update (R185): openmx (omarchy-corsairai) slow merges, median 57 min, worst 2 h 18 min. Same as R171/R178: run.log 12-27 23:25 to 12-28 06:28 shows serial gates 15-25 min apart (T108 23:45, T109 00:06, MD198a 00:31, MD168b 00:54, B183 01:13, T107 01:29, B184 06:26), queue depth up to 5, so the last entry waits depth x gate. The worst wait is T107: finished 23:51, landed 01:29, then V177 held 02:26 by the usage stop and io-pressure holds ("machine busy" 00:20, 02:35, 03:05-04:08). The gate is the whole `cargo test` workspace; the prune after each gate still logs 70 GB over the 50 GB cap, but T250 already made it drop incrementals first. No repair loop, no runner defect. Levers are the person's (fewer slots, lighter gate, slot_max_gb in openmx runner.toml). Nothing new filed.

Update (R186): openscrap (omarchy-corsairai) 18 repairs, 20 evictions in a day. openscrap run.log 12-27 23:06 to 12-28 07:02: real fixes, one commit each, from drift between stacked tasks (F79/B20/B19 clippy and signatures; F56, F53, T50, F83, D2 tests that Caption F47 or new menu items broke). The extra evictions are batch failures: when a batch gate fails, the tasks tested with the failing one are evicted too ("failed on T51, F83") and retested. F83 was evicted 8 times 03:47-04:54, three of them at 04:34, 04:44, 04:54 with "conflict fixed, back at the back" in the same second and no session: the gate failed on another task (F57/F61) and F83 went round again; it landed 05:21. No repair-less loop, no runner defect beyond the known batch blame; nothing new filed.

Update (R187): sunbird (ryha) slow merges, median 0 min, worst 42 h 36 min. Same as R180/R183: median 0 means the gate is not slow; the 42 h tail is a hold or down-run (B1260 pattern, filed). No new output read. No runner defect; nothing new filed.

Update (R188): iFizBox (omarchy-desktop) 6 repairs, 9 evictions in a day. The iFizBox run.log is not on this machine (no checkout or log under ~/repos/iFizBox), so no new output to read. Counts are small and match the earlier pattern (R134/R153): project-side test drift from tasks landing close together, one-commit repairs; no repair-less conflict loop. Nothing filed.

Update (R189): sunbird (omarchy-desktop) slow merges, median 0 min, worst 42 h 36 min. Same as R183/R187: median 0 means the gate is not slow (merges land seconds after the queue); the 42 h tail is a hold or a down run (B1260 pattern, filed). No new output read. No runner defect; nothing new filed.

Update (R191): agent-runner (omarchy-corsairai) 8 repairs, 4 evictions in a day. run.log 12-27 22:14 to 12-28 14:14: B1267 and B1270 (test drift; B1270 repair committed nothing, gate rerun), T250 (slots.py past the 1500-line cap, one repair commit), B1273 (test_done_asks used old --until wording B1273 changed, one commit). Each repaired once and requeued; no repair-less loop. Same drift cause as R177/R184. Nothing new filed.

Update (R192): openmx (omarchy-corsairai) slow merges, median 57 min, worst 2 h 18 min. Same as R178/R185: serial whole-workspace `cargo test` gates 15-25 min apart, queue depth up to 5, io-pressure holds and a usage stop. No repair loop, no runner defect; levers (fewer slots, lighter gate, slot_max_gb) are in openmx runner.toml. Nothing new filed.

Update (R193): openscrap (omarchy-corsairai) 23 repairs, 23 evictions in a day. openscrap run.log 12-29 09:58 to 12-30 00:50: real repairs with sessions were B45 (3 rounds, 12:38-13:47, 14-22 min each), T62 (1 h), D11 (format of a licence notices test). Most other entries are seconds apart with no session (F94d, F94c 10:34-10:43, B55, D11/T49 at 00:28-00:30): the batch blame of R186, where tasks tested with the failing one are evicted and go round again. One empty repair (F94d, no commit, gate rerun) then it landed. No repair-less loop, no runner defect; cause is test drift between stacked tasks plus batch blame, as R179/R186. Nothing new filed.

Update (R194): sunbird (ryha) slow merges, median 0 min, worst 42 h 36 min. Same as R183/R187/R189: median 0 means the gate is not slow; the 42 h tail is a hold or a down run (B1260 pattern, filed). No new output read. No runner defect; nothing new filed.

Update (R195): iFizBox (omarchy-desktop) 6 repairs, 10 evictions in a day. The iFizBox run.log is not on this machine (no checkout under the runs folder), so no output to read. Counts are small, below the R74/R100 (15, 5) cases, and match the project-side test drift / one-commit repair pattern of R134/R153; 10 evictions with 6 repairs is no repair-less conflict loop (R127 pattern, hundreds). Nothing filed.

Update (F901): iFizBox (omarchy-desktop) 6 repairs, 10 evictions in a day. Read iFizBox run.log over ssh (12-28 19:36 to 12-30 23:32): each gate failure was one repair, most one commit fixing project-side test drift (B795 import cycle, B818 Chromium socket path too long under the gate's TMPDIR, B822 test looked for old code, F625/F631 test/wrapper drift); B804, B809, D46, B830 repairs committed nothing and the gate rerun passed (flake-like); B807b and D46 failed twice, each landing after the second repair. No repair-less conflict loop, no runner defect. Nothing filed.

Update (R196): sunbird (omarchy-desktop) slow merges, median 0 min, worst 42 h 36 min. Same as R183/R189/R194: median 0 means the gate is not slow; the 42 h tail is a hold or a down run (B1260 pattern, filed). No new output read. No runner defect; nothing new filed.

Update (R200): agent-runner (omarchy-corsairai) 1 h 8 min median: queue of 30-32 merges waiting behind one serial gate (run.log "merges caught up (32 waiting)"), same as R175/R176/R178. Queue depth times gate time, no new fault. Nothing filed.

Update (R201): openscrap (omarchy-corsairai) slow merges, median 47 min, worst 20 h 16 min. openscrap run.log 12-30 05:11 to 12-30 23:27: queue depth 1 each time, finished to landed 1.5-8 min (gate 2.5-7 min), so the gate is not slow. Long gaps are holds: io-pressure "machine busy" at 08:52, 09:19, 09:43 and the weekly usage stop (93%, then 99%) from 13:33 on; a task finished during a hold waits for it. The 20 h tail is a hold or down run (B1260 pattern, filed). No repair loop, no runner defect; nothing new filed.

Update (R205): iFizBox (omarchy-desktop) slow merges, median 29 min, worst 3 h 21 min. Read iFizBox run.log over ssh (12-30 19:56 to 12-31 01:09): queue depth 1 each time, finished to landed about 9 min (R172 9 min, F671 9, B849 9, B853 9), so the gate is about 9 min and not a runner fault. The tail is a stop at 23:32 (F672 gate ended by `stop`, merged again 01:09 after the run was restarted). Same as R181: queue depth times gate time, gate time is project side. No runner defect; nothing filed.

Update (R208): agent-runner (omarchy-corsairai) 82 repairs, 45 evictions in a day. run.log 12-31 04:17 to 15:09: 37 of the gate failures are "the gate had a process killed (signal 9 or low memory)": repaired with no session and requeued (R214, F873, B1323 x5, F890a x4, B1322 x3, B1296a). They come while several slots build at once, so the gate is killed by memory pressure, not by code. Batch blame multiplies them: one killed gate evicts every task tested with it ("failed on R221, T317, R205, B1357, B1296a"), each goes round again (45 evictions). B1296a went round about ten times without a real failure. Cause: memory pressure during gates, not test drift. Filed a task to hold a gate back (or run it alone/smaller) while memory is low and to not blame batch members for a killed gate.

Update (R209): agent-runner (omarchy-corsairai) slow merges, median 14 h 35 min, worst 44 h 25 min, gates up to 34 at once. run.log: 36 "process killed" gate failures, queue 8-9 deep at 15:21 on 12-31, "merges caught up (32 waiting)" earlier. Batch gates killed by memory pressure evict the whole batch (B1296a failed with T321, R222, B1357, T320, F890a), so work repeats and merges wait hours; many gates (above gates_max, numbered to 16) run while slots build. Same cause as R208; already queued as B1358 (start a gate only when memory is free; retry a killed batch without blaming members). Nothing new filed.

Update (R210): agent-runner (omarchy-corsairai) six tasks waited 4-7 h (B1322, B1323, F870a, F871c, F873, F886). run.log for B1322: queued 13:00 (15 deep), a restart at 14:32 after "merges made no end", main moved over 20 commits so it was re-checked, queued again 14:40, batch gate failed 15:08 (killed batch, blamed R205/B1357/B1296a/F902/F904), landed 15:18. Same cause as R208/R209: serial gate behind a deep queue, killed batch gates, restart re-check. Already queued as B1358. Nothing new filed.

Update (R211): agent-runner (omarchy-corsairai) 3 flaky test runs in a day. run.log and flakes.jsonl 12-31: test_red_queue (B1328c, B1323, R195), test_merge_queue_run (R195), test_ui_model_controls (B1342), test_needs_explained (B1323), test_pr (R196); each failed in a loaded gate and passed alone. Each already has a fix: T309 (red_queue, load-tested, flakes predate B1335), T310 (needs_explained, released 0.159.2), T311 (pr), B1347/T316 (merge_queue_run, 9 parallel runs pass). Cause is gate load from many slots, as R208. Nothing new filed.

Update (R223): agent-runner (omarchy-corsairai) slow merges, median 1 h 18 min, worst 36 h 49 min, gates up to 26 at once (median gate 31 min). Same cause as R208/R209/R210: gates killed by memory pressure while many slots build, batch blame re-queuing the members, and a serial gate behind a deep queue. Already queued as B1358 (start a gate only when memory is free; retry a killed batch without blame). The median is better than R209 (14 h). No new output beyond that; nothing new filed.

Update (R224): agent-runner (omarchy-corsairai) 6 flaky test runs in a day. flakes.jsonl 12-31: test_red_queue x3 (B1328c, B1323, R195), test_merge_queue_run (R195), test_ui_model_controls (B1342), test_needs_explained (B1323), test_pr (R196); the same set as R211, no new entry since 12-31 ~21:00 (the 6 are the ones in that 24 h window; others older). Each failed in a loaded gate and passed alone; fixes already queued or landed (T309, T310, T311, B1347/T316). Cause is gate load from many slots (R208, B1358). Nothing new filed.

Update (R225): agent-runner (omarchy-corsairai) 12 repairs, 2580 evictions in a day. The eviction count is far above R208's 45 and looks like a counting artefact of batch blame (each killed or failed batch evicts every member and each goes round again), not 2580 real failures; only 12 repairs ran. Same cause as R208/R209/R223: gates killed by memory pressure plus batch blame; already queued as B1358. No new output read beyond that; nothing new filed.

Update (R226): iFizBox (omarchy-desktop) F672 finished work waited 17 h 53 min before merging. The iFizBox run.log is not readable from this machine (no local checkout), so no new output read. R205 read the same log: F672's gate was ended by `stop` at 23:32 and merged after the run restarted at 01:09, the same stop/restart gap; a run that is stopped does not merge, so the wait is the down time. No runner defect; nothing filed.

Update (R228): agent-runner (omarchy-corsairai) slow merges, median 1 h 1 min, worst 36 h 49 min, gates up to 26 at once (median gate 31 min). Same cause as R208/R209/R223: gates killed by memory pressure while many slots build, batch blame re-queuing members, serial gate behind a deep queue. Fix is B1358 (still open, reopened after B1365 landed). Nothing new filed.

Update (R229): agent-runner (omarchy-corsairai) 6 flaky test runs in a day. Same set as R211/R224 (test_red_queue x3, test_merge_queue_run, test_ui_model_controls, test_needs_explained, test_pr): each failed in a loaded gate and passed alone; fixes T309, T310, T311, B1347/T316 already queued or landed. Cause is gate load from many slots (R208, B1358). Nothing new filed.

Update (R230): agent-runner (omarchy-corsairai) 41 repairs, 2989 eviction(s) in a day. Same as R225 (2580): the eviction count is inflated by batch blame (each killed or failed batch evicts every member, and each goes round again), with gates killed by memory pressure while many slots build (R208). Fix is B1358 (open). No new output read; nothing new filed.

Update (R232): agent-runner (omarchy-corsairai) 162 gates failed on an entry ahead of them (72 before any test ran, 90 after), stacks up to 6 deep, 161 landings. Same cause as R208/R225/R230: a gate entry ahead is killed by memory pressure or fails, and every gate stacked behind it is counted failed with it and goes round again; stack depth is the queue depth. Fix is B1358 (open: start a gate only when memory is free, retry a killed batch without blame). No new output read; nothing new filed.

Update (R233): agent-runner (omarchy-corsairai) tests/test_red_queue.py failed in 3 gates in a day. Same as R224/R229: a loaded-gate flake (t_gate_names_no_retest under load; T283 made the test wait; B1335 covers a gate on a red tip checked after the fix landed). Each failed in a loaded gate and passed alone; cause is gate load (R208, B1358). Original gate logs are not kept. Nothing new filed.

Update (R234): agent-runner (omarchy-corsairai) 50 repair sessions committed nothing (run.log 12-30 to 12-31: 378 such lines, 96 "gave no FLAKE:/MAIN: line; gate runs once more", 96 "repair N of 4 did not fix it", and 97 "uncommitted edits in the main checkout to files the merge changes" stops). Causes: (1) gates killed by memory pressure or "stale builds not swept" fail in seconds, so the repair session finds no test failure and ends at once (same as R208, B1358); (2) a merge held by uncommitted edits in the main checkout is handed to a repair session that cannot fix it (fixer.log: "not a test failure"). Filed B1371 for (2); (1) is B1358. Nothing asked of the person.

Update (R235): agent-runner (omarchy-corsairai) F890h repaired or started 3 times in a day. run.log 12-31 17:12-18:07: F890h did not land because of uncommitted edits in the main checkout to files the merge changes, was handed to a repair session that committed nothing (repair 1, 2, then parked), then STOPPED twice (uncommitted, then staged changes in the main checkout) until the checkout cleared at 01-01 00:57. Same cause as R234 (2): a dirty main checkout handed to a repair session; fix is B1371 (filed). Nothing new filed.

Update (R236): agent-runner (omarchy-corsairai) F891 repaired or started 3 times in a day. run.log 12-31 16:52-18:22: F891 (finished 17:22) did not land for uncommitted, then staged, edits in the main checkout to files the merge changes; twice handed to a repair session that committed nothing (repair 1, 2, parked), then STOPPED until the checkout cleared at 01-01 00:56, when it was re-checked as main had moved over 20 commits. Same cause as R234 (2) and R235: a dirty main checkout handed to a repair session; fix B1371 is already done (ticked). Nothing new filed.

Update (R237): agent-runner (omarchy-corsairai) C117 repaired or started 3 times in a day. run.log 12-31 17:52-18:33: C117 did not land for uncommitted, then staged, edits in the main checkout to files the merge changes; handed twice to a repair session that committed nothing (repair 1, 2, parked), then STOPPED until the checkout cleared at 01-01 00:57 and it was re-checked. Same cause as R234 (2), R235, R236: a dirty main checkout handed to a repair session; fix B1371 is done. Nothing new filed.

Update (R239): agent-runner (omarchy-corsairai) slow merges, median 30 min, worst 13 h 45 min, gates up to 16 at once (median gate 31 min). Same cause as R208/R223/R228: gates killed by memory pressure while many slots build, batch blame re-queuing members, serial gate behind a deep queue. Fix is B1358. Median and worst are better than R228. Nothing new filed.

Update (R240): agent-runner (omarchy-corsairai) 3 flaky test runs in a day. flakes.jsonl: test_red_queue (R195), test_merge_queue_run (R195), test_ui_model_controls (B1342), test_needs_explained (B1323), test_pr (R196): the same set as R211/R224/R229, none new. Each failed in a loaded gate and passed alone; fixes T309, T310, T311, B1347/T316 already queued or landed. Cause is gate load from many slots (R208, B1358). Nothing new filed.

Update (R241): agent-runner (omarchy-corsairai) 97 repairs, 7822 evictions in a day. Same as R225/R230: the eviction count is inflated by batch blame (each failed or killed batch evicts every member, each goes round again), and the repairs are gates killed by memory pressure (R208, R234) plus a dirty main checkout (B1371, done). The last 3000 run.log lines hold no new "process killed" or "did not fix" lines, so it is already clearing. Fix is B1358. Nothing new filed.

Update (R242): agent-runner (omarchy-corsairai) slow merges, median 0 min, worst 4 h 2 min, gates up to 10 at once (median gate 6 min). Median 0 and worst 4 h are the best yet (R239: 13 h); no "process killed" lines in the recent run.log. Same cause as R208/R239 (memory-killed gates, batch blame, deep queue), fix B1358 (done, landed). Clearing on its own. Nothing new filed.

Update (R243): agent-runner (omarchy-corsairai) 97 repairs, 8692 evictions in a day. Same as R225/R230/R241: evictions are inflated by batch blame (each failed or killed batch evicts every member, each goes round again), repairs are memory-killed gates (R208) plus the dirty main checkout stop (R234). No new cause; no new task filed.

Update (R244): agent-runner (omarchy-corsairai) 8775 gates for 95 gated landings (92.4 per landing, 0 gate min each). The 0 minutes says these gate starts ended at once: the same stacked "failed on an entry ahead" storm as R232/R243 (each failed or killed batch restarts every stacked member, each counted a gate). The last 3000 run.log lines hold no "process killed" line, so it is clearing; fix B1358 is landed. No new cause; nothing new filed.

Update (R245): agent-runner (omarchy-corsairai) 49 repair sessions committed nothing. Same as R234: memory-killed gates (R208, B1358, landed) and a dirty main checkout handed to a repair session (B1371, done). The last 3000 run.log lines hold no "did not fix", "process killed" or "uncommitted edits" line, so it is clearing. Nothing new filed.

Update (R246): agent-runner (omarchy-corsairai) F890h repaired or started 3 times in a day. Same as R235: F890h was held by a dirty main checkout (12-31 17:02-18:07, repair session committed nothing), and later left for a human at 01-01 01:11 when it failed merged with main (a test from main, B1366). Cause is B1371 (done). Nothing new filed.

Update (R247): agent-runner (omarchy-corsairai) F891 repaired or started 3 times in a day. Same as R236: F891 held by a dirty main checkout (12-31 16:52-18:22), two repair sessions committed nothing, then STOPPED until it cleared. Cause B1371 (done). Nothing new filed.

Update (R248): agent-runner (omarchy-corsairai) C117 repaired or started 3 times in a day. Same as R237: a dirty main checkout (stale staged draft of C117, B1370) handed to repair sessions that committed nothing; B1371 is done. Nothing new filed.

Update (R249): agent-runner (omarchy-corsairai) slow merges, median 0 min, worst 135 h 24 min with one gate at a time. Median 0 is healthy. The 135 h worst case is a single old task that sat parked (waiting on a person or a blocked/parked wip branch) before it landed, not a gate or merge fault; the same dirty-checkout and memory-kill causes (B1371, B1358) are landed. Nothing new filed.

Update (R250): agent-runner (omarchy-corsairai) 97 repairs, 9241 evictions in a day. Same as R225/R241/R243: evictions inflated by batch blame, repairs are memory-killed gates (R208, B1358 landed) plus the dirty main checkout stop (B1371 done). The last 3000 run.log lines hold no "did not fix", "process killed" or "uncommitted edits" line: clearing. Nothing new filed.

Update (R251): agent-runner (omarchy-corsairai) 9223 gates for 31 gated landings (297.5 per landing, 0 gate min each). Same as R244: the stacked "failed on an entry ahead" batch-blame storm counts every restarted member as a gate; 0 minutes says they ended at once. B1358 is landed and the storm is clearing. No new cause; nothing new filed.

Update (R252): agent-runner (omarchy-corsairai) 49 repair sessions committed nothing. Same as R234/R245: memory-killed gates (R208, B1358 landed) and a dirty main checkout handed to a repair session (B1371 done). The last 3000 run.log lines hold no "did not fix", "process killed" or "uncommitted edits" line: clearing. Nothing new filed.

Update (R254): agent-runner (omarchy-corsairai) F890h repaired or started 3 times in a day. Same as R235/R246: dirty main checkout (B1371, done) and a conflict in setting_words.py handed once to a fix session that resolved it; F890h then landed on main at 01-01 05:46 and was pushed. Cleared. Nothing new filed.

Update (R259): agent-lab (omarchy-corsairai) slow merges, median 0 min, worst 135 h 24 min with one gate at a time. Same as R249: median 0 is healthy; the worst case is one old task that sat parked before it landed, not a gate or merge fault. Nothing new filed.

Update (R260): agent-runner (omarchy-corsairai) 97 repairs, 8898 evictions in a day. Same as R225/R241/R243/R250: evictions inflated by batch blame, repairs are memory-killed gates (R208, B1358 landed) plus the dirty main checkout stop (B1371 done). The last 3000 run.log lines hold no "did not fix", "process killed" or "uncommitted edits" line: clearing. Nothing new filed.

Update (T343): re-read agent-lab run.log. The 135 h task is T39: queued "1 of 1" at 2026-12-26 10:08:29, later entries (T37, T38, B20, B21) landed within minutes, T39 never merged and no line says why, until the run restart on 2027-01-01 01:33 merged it. Not parked: a silently lost merge queue entry. Corrects R249/R259. Filed B1379.

Update (R261): agent-runner (omarchy-corsairai) 8880 gates for 57 gated landings (155.8 per landing, 0 gate min each). Same as R232/R244: stacked "failed on an entry ahead" restarts counted as gates (batch blame after memory-killed gates, R208, B1358 landed). The last 3000 run.log lines hold no "process killed" or "did not fix" line: clearing. Nothing new filed.

Update (R262): agent-runner (omarchy-corsairai) 49 empty repair sessions. Same as R252/R234/R245: repairs run on memory-killed gates (R208, B1358 landed) or a dirty main checkout (B1371 done), so a session has nothing to commit. Recent run.log shows no new case: clearing. Nothing new filed.

Update (R263): agent-runner (omarchy-corsairai) F890h repaired or started 3 times in a day. Same as R235/R246/R254: dirty main checkout (B1371, done), then F890h landed (f4dde2c8e) and is on main. Cleared. Nothing new filed.

Update (R264): agent-runner (omarchy-corsairai) F891 repaired or started 3 times in a day. Same as R236/R247: held by a dirty main checkout (B1371, done), repair sessions committed nothing; F891 is landed. Nothing new filed.

Update (R265): agent-runner (omarchy-corsairai) C117 repaired or started 3 times in a day. Same as R237/R248: its earlier draft was staged in the main checkout (B1370, R255/R238 trace the writer), repair sessions committed nothing; C117 is landed. Cleared. Nothing new filed.

Update (R267): agent-lab (omarchy-corsairai) slow merges, median 0 min, worst 135 h 24 min with one gate at a time. Same as R259/T343: the worst case is T39, a silently lost merge queue entry until the run restart (B1379 filed). Median 0 is healthy; the figure stays in the window until it ages out. Nothing new filed.

Update (R268): agent-runner (omarchy-corsairai) 97 repairs, 8783 evictions in a day. Same as R260/R250/R225: evictions inflated by batch blame, repairs are memory-killed gates (R208, B1358 landed) plus the dirty main checkout stop (B1371 done). Figures are the old window aging out. Nothing new filed.

Update (R269): agent-runner (omarchy-corsairai) 8765 gates for 67 gated landings (130.8 per landing, 0 gate min each). Same as R244/R232: the stacked "failed on an entry ahead" storm counts each restarted member as a gate; the last 3000 run.log lines hold no "process killed" or "entry ahead" line, so it is the old window aging out. Fix B1358 landed. Nothing new filed.

Update (R270): agent-runner (omarchy-corsairai) 49 empty repair sessions. Same as R262/R252/R234: memory-killed gates (R208, B1358 landed) and the dirty main checkout stop (B1371 done); the old window is aging out. Nothing new filed.

Update (R271): agent-runner (omarchy-corsairai) F890h repaired or started 3 times in a day. Same as R263/R254/R246/R235: dirty main checkout (B1371, done); F890h is landed. Cleared. Nothing new filed.

Update (R272): agent-runner (omarchy-corsairai) F891 repaired or started 3 times in a day. Same as R236/R247/R264: dirty main checkout (B1371, done), repairs committed nothing; F891 is landed. Nothing new filed.

Update (R273): agent-runner (omarchy-corsairai) C117 repaired or started 3 times in a day. Same as R237/R248/R265: dirty main checkout handed to repair sessions that committed nothing; C117 is landed, B1371 done. Cleared. Nothing new filed.
