# F824a: queue an app-use pass by itself

- New `agent_runner/app_user_queue.py`: `tick(run)` from `loop_after` (beside `audit.tick`); when the project's runner.toml has an `[app_user]` block and `every` changes landed since the last queued pass (event `app use queued`, new `EV_APP_USE` in state.py), and none is open, it adds an `(app use)` task naming the files those commits changed plus one everyday task, commits the plan, logs the event; `status` lists it under lately.
- Tried first reading `S.C.raw`: the config drops unknown tables, so it reads the config file through `app_user.read`.
- Task kind: the audit's research kind (`audit.kind()`).

**Not verified**: a live idle run queuing it (the test simulates the tick); in the test the "nothing landed since" check also hits the open-pass guard, as the fake landings are stamped in the future.
