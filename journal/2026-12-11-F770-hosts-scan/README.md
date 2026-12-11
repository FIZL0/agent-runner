# F770 hosts scan

Added agent_runner/hosts.py: `hosts scan [SSH_HOST]` (wired into project_hosts.main), scan over ssh of
"$HOME"/repos/*/.runner and "$HOME"/*/.runner, adds new projects with remote absolute path and machine
(hostname), keeps existing entries. `hosts add --ssh H --path ~/x` resolves ~ on the remote. The run calls
hosts_scan_tick (loop.py) which at most hourly starts a thread; daily_tick keeps a stamp in
<config>/hosts_scan.json so each known ssh host is scanned once a day.
Tests: tests/test_hosts_scan.py with a fake ssh.

**Not verified**: a real ssh scan of ryha (omarchy-desktop) — not run, to avoid writing this machine's real
hosts list from a task; covered only by the fake ssh.
