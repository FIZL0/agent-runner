# B974: a task held back by a taken task's files says what it waits for

Done: the Work tab's row words (`planWords`) now say "Waits for B973 (same files)" when a ready task's files
meet those of a queue row that is under way (taken by hand, waiting to resume) or that a slot runs.
Next: let the snapshot carry the scheduler's own reason (`sched.explain`) per row, so touched files count too.

Reproduced first: `test_same_files_wait` in tests/test_page_logic.py, run on main's page code, failed 4 checks
(taken by hand, two whole-directory globs, a named file, a slot's task: each said "Ready to start when a slot
is free"). After the fix the suite passes, and so do test_pri_high, test_row_hold, test_web_plan, test_web_shared.

How: the page judges it from the queue rows alone (the task's files stay in agent_runner/page/**): the overlap
follows `sched.file_overlap` on the lines' files (a whole-directory glob meets only another one; other entries
meet by `plan.overlap`). A merging task is left out: it holds only the files it changed, which the page does
not see. A slot's running task is included as it holds its line's files the same way.

Tried: my first test case had a named file under a dir another task globbed; the scheduler does not hold on
that (globs are a guess), so the test was wrong, not the code; changed it to a named file both list.

**Not verified**: files a running or taken task has touched beyond its line (the scheduler holds those too,
the snapshot does not carry them), so such a wait still reads Ready; not drawn in a browser against a live
run with a taken task (the logic is checked in node; the callers only pass the queue along).
