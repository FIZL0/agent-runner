# C108a merge health looks after two checks

Added PENDING_EVERY, queue_looks, _plan_targets; stamp keeps seen/pending keys; due() shortens to 30 min with pending. Tests in looks().

Look is added through `run plan add` (which commits itself); not tested against a real plan repo.

**Not verified**: git status clean of the real plan repo after a real plan add (fake run script used).
