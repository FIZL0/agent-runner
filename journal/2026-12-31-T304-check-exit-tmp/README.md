# T304: test_check_exit leaves a temp folder

Cause: the "process still writing" case starts a writer that runs 2 s and recreates `d/sub` after the
suite's TemporaryDirectory is removed, leaving `agent-runner-test-*/tmpX/tmp` behind. Fix: `suite()` takes
`settle` seconds to wait before removal; that case waits 2.5 s.
Checked: ran the suite with a fresh TMPDIR, waited 3 s, folder empty.

**Not verified**: none
