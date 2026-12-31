# T305: screenshot of the slot advice's button on a live Home (F885's skipped check)

The real Home (port 8770) had no advice to show: `/vitals/device` gave `advice: null`, because this machine
had no held-work records. So I started a second Runner Home from the main checkout's code (`run home serve 8799`,
read-only use) with `XDG_CACHE_HOME` set to a temporary folder. In it the machine-budget folder held one
`held.jsonl` line (25 min held by memory for agent-runner) and a fresh live note (3 slots, pid 1). Everything
else was this machine's real state: its projects, Needs you and token.

- overview.png (390 px): the health overview's Needs you shows the advice card, "Use 2 slots on agent-runner"
  (accent) and "Not now". There is no sideways overflow.
- asking.png: after one tap on the button. agent-runner's runner.toml sets slots by hand, so the card asks
  "You set the slots on agent-runner by hand. Use 2 instead?" and shows "Yes, use 2 slots on agent-runner" and
  "Cancel". Nothing was posted.

The server was stopped (by its pid) and the temporary folder was removed. No code changed.

**Not verified**: the second tap that posts the act to /act. It would really change agent-runner's slots on
this machine, and test_web_device.py covers it. The Devices tab card: `run shot` cannot set the tab, and the
card uses the same devAdviceHTML as the overview.
