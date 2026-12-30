# T274

tests/test_answer_toast.py ran a real `./run plan confirm` child process (no timeout, gate env, real checkout ROOT lookups), the only load-sensitive part. Replaced with a fake confirm that checks the argv; the toast words depend only on argv and added titles.

**Not verified**: could not reproduce the original failure under load; the race source is inferred.
