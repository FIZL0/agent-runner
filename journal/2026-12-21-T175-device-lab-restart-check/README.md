# T175: check that a Devices page running the lab restarts on a new agent-lab commit

Added a check to tests/test_lab_proxy.py: a temp git checkout stands in for agent-lab's (web_lab.LAB_HOME),
a real device page keeper runs `sleep 60 # agent-lab --chat`, a new commit is made, and
device_page.restart_stale_labs restarts it (new pid, new lab_rev, not stale). It passes; no code change needed.

**Not verified**: the real agent-lab binary and its reinstall (upgrade is stubbed: a real reinstall takes minutes
and changes the installed tool), and the 300 s watch tick timing (lab_tick calls restart_stale_labs, read only).
