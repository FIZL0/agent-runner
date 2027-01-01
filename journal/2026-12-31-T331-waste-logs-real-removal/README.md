# T331: real removal check for F928 (waste_logs in the waste watcher)

- Dry count on this machine now: 6 project homes, 0 removable temp folders, 0 removable logs, 0 Clean choices
  (the 39 MB F928 counted is gone; the live watcher log shows no temp/log/worktree lines, so it went some other way, probably the test runs' own cleanup).
- Waste mode here is `end`.
- Real removal: made `/tmp/premerge-T331check` (3 MB, dated 3 days back), ran `Watcher(store).look_disk(now, 'end')`
  with the real /proc and temp roots. It returned the folder as `temp`, the folder was gone, and the store's
  waste.jsonl got `{"what": "/tmp/premerge-T331check", "kind": "temp", "why": "idle temp folder", "mb": 3}`.
  The same call ran the scratch/gate/repair cleanups too: nothing else was removed.
- No code change needed.

**Not verified**: removal of a real ended session's big log and of a merged task worktree on this machine (none exist
past their age now; tests/test_waste.py covers them with fakes).
