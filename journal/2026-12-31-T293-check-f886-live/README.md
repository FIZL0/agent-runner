# T293 check F886 live (second try)

My own brief still reads "Never touch the main checkout, and never merge..." without the F886 exception "(but its runner.local.toml, below)" that agent_runner/brief.py now has: the running runner still serves pre-F886 briefs, so it has not restarted on current code. No live task can show the F886 behaviour yet, and one session cannot wait for a future task.

**Not verified**: a live task whose fix is a runner.local.toml change lands with no Needs you item — runner not yet restarted on current code.
