# B1208: false "landed work on main is not pushed" alarm on restart

Cause: `push_left` (start/exit push of leftover landed work) treated any refused push as lasting when, after a
fetch, origin/main was an ancestor of main. That is also true when origin/main *equals* main (another push had
just landed it), and it never retried a passing refusal. So it returned `! main is not pushed: origin refused it`
and `loop.push_left_now` raised the STOPPED alarm + notification.

Why C108's check missed it: C108 tested merge-health findings (queueing a look after repeated findings), never
the push_left refusal path, so nothing exercised a refused push whose remote already held main.

Reproduced (before fix, on main's code): new `test_refused_once` in tests/test_push_left.py with a fake net
that refuses the first push failed:
  - refused once, taken on the retry: no alarm  (FAILED)
  - refused once, taken on the retry: the remote holds main  (FAILED)
  - the remote already had main: no alarm  (FAILED)
After the fix: all checks pass; a lasting refusal still returns the `! ... refused it` line (alarm).

Fix: after a refused push, fetch; if main is no longer ahead return '' (nothing said); otherwise retry once,
and only a second refusal with the remote not moved yields the alarm line.

**Not verified**: "clear the item by itself once a later push lands": the STOPPED alarm is a one-off event
line in the feed, not a persisted Needs you item, so there is nothing stored to clear; not changed.
