# T220: tests/test_audit.py robust under load

The gate's failure output for T219 was not kept (only flakes.jsonl and a run.log line), so the race was found by reading.

What it raced: the wall clock. `land()` stamped landing events only 1, 2, 3 minutes ahead of now, while
`audit.landed` compares them with git commit times (`stamp(last(...))`) and with the run's own "queued" events, both real
time. Under load a test such as test_scope can spend more than a minute between `land('F1','F2','F3')` and the plan
commit of the queued audit; then those landings are stamped *before* the commit and drop out ("Tasks landed since (3)"
fails). Same for test_dropped's hand-set "queued" stamp (now + 1m1s).

Fix: the batches are a day apart (and the hand-set stamp now + 1 day 1 s), so no realistic slowness reorders a batch
against a commit made before it. Order between batches is kept, so every assertion means the same.

Tried: 8 copies in parallel on the old code all passed (no local repro).

**Not verified**: that the old version fails under the exact T219 gate load (no failure log kept, could not reproduce);
the new version passes alone.
