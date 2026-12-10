# F726 projects on other machines

- New `agent_runner/project_hosts.py` + `hosts` command: per-machine `<config>/project_hosts.json` maps a project to
  its machine, ssh host and (optional) path. Status prints `Projects elsewhere: iFizBox on ryha (ssh omarchy-desktop)`
  (always, run up or not, since control sessions read status).
- Control brief (guide_control.py, not guide_topics.py as the brief guessed: the "what the person asks" list lives
  there) says to check that line before searching this disk, and how to record one.
- Recorded iFizBox on ryha / omarchy-desktop on this machine's config.
- tests/test_project_hosts.py.

**Not verified**: a live control session actually following the new line (needs a person's chat).
