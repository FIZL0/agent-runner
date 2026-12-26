# T210: live check of B1241 (run page after a forced stop and restart under merge load)

- Ran tests/test_web_run_state.py on this branch: all checks passed (it simulates an 8 s first snapshot).
- The live check needs this repo's real run force-stopped and restarted while many merges start. That run is
  serving the other slots' sessions right now (no restart since 19:01:30 in .runner/run.log); `stop --force` ends
  their sessions and merges, so an unattended task must not do it. The idle demo run does not show the slow first
  snapshot (B1241's journal), so it cannot stand in.
- No code changed.

## Not verified
- The person's case live: watch the run page across the next forced stop and restart of the real run while merges
  start; it should show the run up within seconds, and a refresh should not show 'Not up'. Left to the person
  (it happens anyway the next time they restart the run).
