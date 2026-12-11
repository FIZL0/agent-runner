# B1095 Lab frame refused through Runner Home

Reproduced: `curl -b cookie http://localhost:8770/p/agent-runner/lab/x/?t=lab` — Home's proxy replaces `t` with the run's token, web_lab passed it on, the lab (token `lab`) answered "the run page needs its token" (the person's screenshot). The lab itself answers `/?t=lab` fine.

Fix: web_lab.target() sets t=lab on what it forwards. tests/test_web_lab.py covers it.

**Not verified**: the live frame through Home after merge (needs the run page restarted with the fix).
