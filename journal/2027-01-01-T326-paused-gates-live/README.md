# T326 live check of B1362a (paused run ends gates)

- omarchy-desktop's agent-runner is 0.161.0; the B1362a fix first ships in v0.163.0, so the live check there cannot pass yet.
- iFizBox there has no run up and no cargo processes: nothing paused to watch. Starting/pausing the person's run remotely would interfere with their project, so I did not.
- Local suite tests/test_rest_gates.py passes.

**Not verified**: the live check itself (needs omarchy-desktop updated to >=0.163.0 and a paused iFizBox run).
