# B1249: tests/test_off_limits.py fails on main in the runner's gate

Cause: the suite sets HOME to a temp folder, then runs `node` for the Runner Home toggle check. The runner's
PATH (unlike a slot's) has the mise shims dir, so `node` is a mise shim, which reads ~/.config/mise under the
fake HOME... in fact the real config path but untrusted under the fake HOME, and exits with "Config files ... are
not trusted": `the page part runs` fails. In a slot the PATH has mise's real node bin, so it passed there.

Before (main, 1e55561d0, with the runner's PATH):
`env PATH=~/.local/state/omarchy/agent-accounts/bin:~/.local/share/mise/shims:/usr/local/sbin:/usr/local/bin:/usr/bin python3 tests/test_off_limits.py`
-> `FAIL the page part runs ... mise ERROR Config files in ~/.config/mise/config.toml are not trusted.` FAILED.

Fix: the test keeps the environment from before it changes HOME and runs node with it. After: same command -> ok;
plain run -> ok.

Tried first without result: running under load (8 copies), under a 150M memory scope, with the real
XDG_STATE_HOME, in the merge worktree: all passed until the runner's PATH was used.

B1183 was about tests/test_windows_posix_scan.py, a different suite; the "still broken after B1183" in the brief
is the filing template's, not a repeat of that bug.

tests/test_page_only.py also runs node with a changed HOME; checked with the runner's PATH: it passes.

**Not verified**: none.
