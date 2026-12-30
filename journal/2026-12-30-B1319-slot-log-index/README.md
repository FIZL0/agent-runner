# B1319 slot log header index

- Caller confirmed by code: ui_model_snapshot.py:550 calls watch.last_session per task on every snapshot; it read every slot*.log whole each call.
- Why C113's check missed it: C113 cached control transcripts only; its check measured those, never slot logs.
- Added agent_runner/slot_headers.py: per-log index of `=== ` headers, keeps byte offset and inode, reads only appended bytes, restarts on replace/shrink, leaves a half-written last line for later. watch.last_session, watch.resumes, vitals.slot_session answer from it.
- Before (main's watch.py, tests/test_slot_headers.py): `FAIL second call reads no old bytes`.
- After: all checks ok; test_watch and test_vitals pass.

**Not verified**: rchar on a live run with 100 MB+ slot logs over a minute (needs the long-running iFizBox run restarted on this build; the runner can check it after landing).
