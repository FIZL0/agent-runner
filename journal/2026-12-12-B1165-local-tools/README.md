# B1165: a tool in runner.local.toml gets its web page and start

- Before (main's code): new test `test_local_tool` in tests/test_devices.py FAILED: "both files' tools are read" got only `{'rig': ...}`, the runner.local.toml tool `lab` was missing, so no page/start.
- Fix: `devices._toml_tools` reads the main checkout's runner.toml, then runner.local.toml laid over it tool by tool (local fields win per tool).
- After: test passes; on the real project /mnt/dev/sa-local-runner, `tool_page` for `lab` now returns page ':8791', its start command and page_id.
- Tried: the first fixture lacked `check`, which tools_problem rejects; added it.

**Not verified**: the Tools page in a browser on sa-local-runner (that runner must restart onto the merged code); the function feeding it was checked on its real files.
