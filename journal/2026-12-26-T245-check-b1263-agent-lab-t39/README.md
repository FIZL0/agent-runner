# T245: check B1263 on agent-lab T39

- agent-lab T39 is still unlanded: queued 1 of 1 at 10:08, no merge since (main ends at B21).
- B1263 (3de5184a6, 15:49) is on main but in no release: installed agent-runner is 0.146.0, the repo says 0.147.0, no tag contains it.
- agent-lab's run last restarted on 0.143.3 and its log is quiet since 11:13, so it does not run B1263's code yet.
- No code change. Blocked until a release with B1263 is out; auto_upgrade then restarts agent-lab's run and T39 should land.

**Not verified**: the check itself (T39 landing): needs a release carrying B1263 and agent-lab's run restarted on it.

## Reopened (after 0.147.1 passed)
- B1263 is now in v0.148.0 (released 22:40). Installed agent-runner here: 0.147.0.
- agent-lab's run.log: still "this run is 0.143.3" at 17:13; it never auto-upgraded since 11:13 (auto_upgrade waits for no merge running; the stuck T39 merge may be what holds it).
- T39 still open, task/T39 unmerged; agent-lab main ends at B21.
- Blocked again: needs agent-lab's run restarted on 0.148.0 or later.

**Not verified**: T39 landing — agent-lab's run has not restarted on B1263's code.

## Reopened (0.148.0)
- agent-lab run still 0.143.3 (log 17:13); T39 unmerged, main at B21.
- auto_upgrade waits for no merge; the stuck T39 merge holds it: filed B1266.

**Not verified**: T39 landing; needs agent-lab run restarted.

## Reopened (answer "Done: yes", 2026-12-30 22:53)
- agent-lab's run process (pid in .runner/run.pid) still started Dec 15 21:42; log still says "this run is 0.143.3" (17:13). So the restart did not happen.
- task/T39 still not in main (main now at T62, V4 landed after it).
- Blocked again: the run must really be stopped and started (`agent-runner` in agent-lab).

**Not verified**: T39 landing; agent-lab's run is still the old process on 0.143.3.

## Reopened (after the restart)
- Checked: agent-lab main has "Merge branch 'task/T39'" (c1233a2); run.log: T39 pushed main 2027-01-01T01:33, released in agent-lab 0.3.2. The check passes.

**Not verified**: none
