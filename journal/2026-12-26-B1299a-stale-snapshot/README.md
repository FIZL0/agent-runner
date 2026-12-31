# B1299a: a snapshot built from before a press is not kept

- Before (main code): new check in tests/test_web_stream_slow.py, a maker held for the build while a press (fresh) lands, FAILED:
  `no stream gets the state from before the press: {"v": "old", ...}` and `snapshot numbers rise: 0 0`.
- Fix: Snapshots.get notes self.gen when a build begins; if fresh() came during it, it builds again (up to 3 tries;
  the last is kept with at=0 so the next get rebuilds). Each new state gets `seq`, rising within one boot (only when
  the content changes, so streams do not resend every tick). A run control answer carries `after_seq` and `after`
  (run_glance: up and state). Runner Home's proxy passes the body through as is, so seq holds there.
- After: test passes.

**Not verified**: not run on a loaded machine with the real run page; the page does not yet read after_seq (not asked).
