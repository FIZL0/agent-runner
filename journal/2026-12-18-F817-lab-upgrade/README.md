# F817 Lab upgrades agent-lab before launch
- web_lab.upgrade(): agent-lab tags no releases, so "newer" = its checkout (~/repos/agent-lab) HEAD commit differs from the commit last installed (stamp in ~/.cache/agent-runner/agent-lab.rev). Reinstalls with `uv tool install --force --reinstall`, else pip --upgrade. Once per commit per process; honours [run] auto_upgrade; failure just starts the installed one.
- Test in tests/test_web_lab.py with faked rev and upgrade commands.
**Not verified**: a real reinstall of agent-lab on this machine (would change the installed tool outside the test); the checkout is not git-pulled, so it only follows what the checkout has.
