# T311: make tests/test_pr.py robust

## What it raced
No log of R196's failing gate is kept (gates/*.out held only passing runs). Running 8 copies of the suite at once
reproduced failures in all 8: `OSError: [Errno 28] No space left on device` and git "cannot create directory".
/tmp (tmpfs) had 44 GB free but 100% of its inodes used (1,040,655 of 1,048,576). ~920 `agent-runner-test-*`
temp roots, left by suites killed by a timeout or signal (no atexit), held ~239k of them; the rest is other
projects' junk (chromium, openmx, lab-*). test_pr.py makes many small git repos, so it is among the first to hit it.
So the race is a shared machine resource (inodes of /tmp), not the test's own logic.

## Fix
`tests/_check.py` now writes its pid in its temp root (`.suite-pid`) and, at start, removes `agent-runner-test-*`
roots whose owner pid is gone or that are older than 6 h (no suite runs past the gate's 900 s), and old
`agent-runner-test-gitconfig*` files. A running suite's root is never touched. New `tests/test_check_sweep.py`.
After the first run: inode use 82%, and 8 parallel runs of test_pr.py all pass.

## Not verified
- That R196's failure was this exact cause: its gate output is not kept; the inode exhaustion was present on this
  machine at the time and reproduces the failure.
- Other projects' /tmp leftovers (~800k inodes) are outside this repo and were not touched.
