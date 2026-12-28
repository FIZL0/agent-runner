# T230: make tests/test_login_again.py robust

Races found by reading the test against agent_runner/login_hold.py:
- the test waited for `hold.viewers` empty then set `hold.left` back; the leaving browser's thread clears viewers then stamps `left` (both under `hold.lock`), so its stamp could undo the test's edit and the hold never ended. Now the test edits `left` under `hold.lock`.
- the fake ttyd listed its client after sending the greeting, so `clients[-1]` could still be the previous (closed) one when the browser had already read 'link'. It now lists it first.
- the silent-browser check could pass before the browser was even listed; it now waits for it to be listed first.

Checked: suite passes alone and 8 copies at once.

**Not verified**: the original gate-load failure's log was not available, so which of these races hit is inferred.
