# F725 Tools page names each machine's ssh host

- New `agent_runner/web_tools.py`: `machines()` lists this machine (hostname) then each SSH device with the ssh host that reaches it (alias, else user@host -p port); `line()` gives one text line for a future brief/status (F726 can use it).
- `devices.page` adds `machines` to GET /tools; `130-tools.js` draws a Machines card under Devices (only when there is at least one SSH device).
- Test: `tests/test_web_tools.py`.

Decision: the device's name stands for the machine (e.g. ryha); the remote's own hostname is not fetched (it would need a connection with secrets).

**Not verified**: the card's look at 390px was not screenshotted (needs a Tools page with an SSH device set up in a scratch state dir); it reuses the existing card/small/tooltext classes.
