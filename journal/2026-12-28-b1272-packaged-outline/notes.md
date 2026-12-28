# B1272: file outlines work in an installed runner

- Cause: with `[plan] outline` unset, `outline_command` pointed at `tools/outline.py` beside the package. The wheel ships
  only `agent_runner` and its example, so an installed runner has no `tools/`. This repo sets `outline` itself and
  runs from a checkout, so it never showed here.
- Seen in a sunbird brief: `can't open file .../site-packages/tools/outline.py`.
- Fix: the script moved, unchanged, to `agent_runner/outline.py`; the default command, runner.toml and the docs follow.
- Before: a wheel built from the branch had no outline.py, and the new `test_default_outline` (a copy of the package
  alone) failed. After: it passes, and a wheel installed in an empty venv outlined `agent_runner/config.py`.

**Not verified**: Windows.
