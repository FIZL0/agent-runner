# F767e: releases in the merge queue

- sched: with the merge queue on (`merge_run.on()`, new `sched.release_queued`), a release is no longer held while a merge holds MERGE ('merging'), and `mark_ready_releases` marks none (so no merge holds for a release).
- autorelease: `release_cut_now`: with the queue on, the idle auto release is cut too (`plan add V --now`), waiting on no open task; what lands meanwhile goes in the next release.
- merge_run: a release entry always runs the full gate (small addition outside the listed files; needed for "with the full gate").
- tests/test_release_queue.py: a release and two tasks finished together all land in order, gated side by side; release gets full gate.
- Old-path tests (test_sched, test_release_start, test_release_ahead) now set `merge_queue = false`, since they test the old holds.
- User-written `after: all` releases keep their wait (left alone on purpose: that is what the person wrote).

**Not verified**: a live run with a real release in the queue (only temp-repo tests); the full gate suite runs at `done`.
