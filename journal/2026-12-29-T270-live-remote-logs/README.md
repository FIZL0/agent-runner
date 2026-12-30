# T270: live ssh host log read for B1307

Ran `remote_logs('omarchy-desktop', [veil, Clay, /nonexistent/x], hosts.ssh_run)` against the real host.
Result: veil 897 lines, Clay 2948 lines; the missing last path was left out and did not drop the host.
No code change needed.

**Not verified**: none
