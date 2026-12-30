# B1308: gates leave page-only processes behind

- Looked at the 91 live `page-only --handed` processes on this machine: every one has its cwd in a
  `/tmp/agent-runner-test-*/…/proj` test project, almost all `(deleted)`. So they are handed the page by a test
  run's stop (several suites: test_web_*, test_loop, test_runner…), detached in a session of their own, and outlive
  the removed project for ever, since the idle end only fires where Runner Home can start them again.
- test_page_only.py alone leaves none (checked: count before and after the suite, no new one).
- Before (main code): new test `test_project_gone` (serve, then remove the project) FAILED:
  "with its project removed it ends by itself" (got the thread still alive; first try after the fix showed
  asked_to_end raising on the gone notes dir, so the project check goes first).
- Fix: page_only.serve ends with "its project is gone" once S.C.root is no longer a folder.
- After: tests/test_page_only.py all checks passed, the new check ok.
- Decided not to add a gate-worktree process sweep in gate_pool.py: the leftovers' cwd is the test's /tmp project,
  not the gate worktree, so a sweep by gate dir would not find them; the self-end covers every test that removes
  its project, gate or not.

**Not verified**: a full gate run counting page-only processes after (the merge runs the gate); the 91 old
processes were not killed (not started by this session; they run the old code and will not self-end).
