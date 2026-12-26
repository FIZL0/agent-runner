# T176: check F765 (push tap opens the right Needs you item) on a simulator; push on run death

Partial. The run-death push is checked end to end; the tap in a simulator could not be done.

## Done
- New suite `tests/test_push_receiver.py`: a fake push service (HTTP server on 127.0.0.1) gets real pushes through
  `web_push.post`, decrypted as a device does (aes128gcm):
  - a new Needs you item in Runner Home's look sends one push whose payload has `url: p/alpha/`, `hash: need-B2`,
    `need: B2` (what the service worker's notificationclick opens);
  - a run killed without a stop: Home's `RunWatch` with its real `push_run_died` restarts it and sends one push to
    the run's subscription and one to Home's, naming the run, the cause (oom-kill) and the restart; a second look
    sends nothing. 18 checks pass.

## Tried, did not work
- iFizBox's simulator (omarchy-desktop, tools/ui-sim.sh) is simbox/x86sim on Linux: no `xcrun simctl`. Its
  `x86sim push BUNDLEID` is simctl push for native apps by bundle id; the run app is a Home Screen web app with web
  push, which simctl push cannot reach (iFizBox docs/simulator.md lists "push notifications from Apple" as what it
  cannot check). So "send a fake push, app open and closed" has no target on the simulator.
- The simulator was also locked by T178 the whole session (`tools/ui-sim.sh state` -> T178), and it is not a
  [run.tools] tool, so `run wait-for` cannot wait on it.
- The live run page has nothing under Needs you right now, so a headless shot of `#need-<id>` had no item to open.

## Not verified
- The tap on a notification in iOS opening the item (app open and closed): no web push on the simulator (above);
  a real phone is ruled out by the task. The page side (hash selects the item) is covered by F765's own tests.
- Screenshots: none taken, for the reasons above.
