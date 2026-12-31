# B1299b: the page never draws an older state of the run

- Cause of the screenshot (Stopping in the header, Running on the Run card): ctlHold set run.state for a held press
  but kept the snapshot's run.say, and runPill reads say first. Reproduced on main's code: with the say line taken
  out, tests/test_web_run_state.py test_out_of_order FAILS "go_on by stream, step 0: the pill says what the Run card
  says" ({'state': 'Running', 'pill': 'Paused'}); with the fix it passes.
- New 099-snaporder.logic.js: snapStale/snapMark (drop a snapshot with a lower seq than the last of the same boot, or
  than the floor a run control's answer set from after_seq), ctlAfter (the answer's `after` sets the run's state at
  once), snapFeed (the steps takeSnap takes, for the tests).
- takeSnap (180-live.js) drops stale snapshots; 020-live.js applies the answer and asks for a fresh snapshot when
  ctlSettle says so; ctlSettle at 15 s first asks (ask:true), and lets the old state show only once a newer snapshot
  came or 5 s more passed. test_web_control_press updated for that.
- Test feeds snapshots out of order after Go on, Take the stop back and Slot -1; "by stream" and "by poll" both go
  through takeSnap's same steps, so the test runs the shared step function for each.

**Not verified**: the live page in a browser under a loaded machine (the out-of-order arrival is timing; covered by the
pure-step test only).
