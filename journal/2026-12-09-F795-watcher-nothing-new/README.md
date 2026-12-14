# F795 watcher: nothing new, no task

Took the earlier wip/F795 change (it had not landed) and folded its two branches into one.
A timer watcher that has a check (url:, ci:, or a check name) now runs that check first and files its agent task only when the check fires (something changed). A timer watcher without a check still files a task every time, because without a check there is no way to know whether anything is new. Test: test_timer_nothing_new.

**Not verified**: whether lumen's R22/R23 watchers had a check (lumen's watcher list was not read). If they had none, they need a check (e.g. url:) added to get this behaviour.
