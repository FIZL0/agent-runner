# F782: edits outside the repo get a general recipe in the setup doc

Redone fresh on today's main (wip branches failed merge on conflicts / old test_control), reusing the
wip design by hand: `agent_runner/outside_repo.py` (brief rule, doc-changed check, personal-detail scan),
`[plan] setup_doc` (default docs/SETUP.md), `done --outside-repo "<what>"` refuses while the doc is
unchanged or gains a home path/IP/username/hostname; every non-blocked `done` prints the question.
docs/SETUP.md gets the section with the Hyprland example. Tests: test_outside_repo, setting_checks,
brief, done, control pass.

Choice: done can't know by itself whether a task edited outside the repo, so it asks (prints) every time
and the agent declares it with the flag; the brief rule tells it to.

**Not verified**: monitor names and tokens are not detected automatically (no reliable pattern); the brief forbids them.
