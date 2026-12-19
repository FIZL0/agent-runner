# T165: run the check B1180 skipped

- Ran `tests/test_queue_upstream.py` (simulated remote that moved under the queue): all checks pass.
- Real run: iFizBox is not on this machine; `agent-runner hosts` puts it on ryha via `ssh omarchy-desktop`, which failed: "Could not resolve hostname omarchy-desktop".

**Not verified**: a real merge-queue run on iFizBox after its remote main moved; the host holding it is unreachable from here.
