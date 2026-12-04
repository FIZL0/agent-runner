# F649: file-miss count (follow-up to control session 125)

The person answered "Yes, queue the file-miss count". There was nothing left to queue. F637 already built it.
`agent_runner/file_miss.py` saves, for each task that lands, the files its branch touched that were not on its files: list,
and the listed files it never touched. `land.py` calls `record` when a task lands. `rate_text` adds the totals to
`agent-runner cost` and to the auto audit's prompt (`audit.py:346`). I filed no new task, because it would be a copy of that work.

**Not verified**: none. I checked the code with grep.
Next: none.
