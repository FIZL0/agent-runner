# T211 a version item checks every host's version over ssh

Did: outcome_limits.host_versions/hosts_behind read `agent-runner --version` over ssh on every known host
(hosts list); _runner_self names the hosts behind or unreachable in the closing note. The item still closes
(auto_upgrade upgrades hosts), no person is asked. Test with a fake ssh in tests/test_outcome_self.py.

**Not verified**: a real ssh to a real host (the suite fakes ssh so it never reaches other machines).
