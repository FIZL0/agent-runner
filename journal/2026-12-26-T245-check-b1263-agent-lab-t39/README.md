# T245: check B1263 on agent-lab T39

- agent-lab T39 is still unlanded: queued 1 of 1 at 10:08, no merge since (main ends at B21).
- B1263 (3de5184a6, 15:49) is on main but in no release: installed agent-runner is 0.146.0, the repo says 0.147.0, no tag contains it.
- agent-lab's run last restarted on 0.143.3 and its log is quiet since 11:13, so it does not run B1263's code yet.
- No code change. Blocked until a release with B1263 is out; auto_upgrade then restarts agent-lab's run and T39 should land.

**Not verified**: the check itself (T39 landing): needs a release carrying B1263 and agent-lab's run restarted on it.
