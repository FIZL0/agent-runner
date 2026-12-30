# B1320: no follow-up tasks nobody can use

Reproduced on main: new `test_unusable_follow_ups` in tests/test_outcome_triage.py failed 6 checks before the fix:
- reachable() true for "needs an iPhone on iOS 17; tried the simulator, VoiceOver is checked by ear" and for "the simulator has no VoiceOver speech";
- settle_hand queued `Run the check T14 (Run the check F12 skipped: x) ...` (no B1142 guard; it came through resort(), which runs first, and the plain loop);
- settle() queued `Next try at x (F45): Look again if Apple gives keyboards a call`, no history note;
- triage text said "keep at most 10" (= by_hand_max) so the next check over the limit started another triage.

Fix (agent_runner/outcome_triage.py): SIM_TRIED (simulator named as tried / lacking) no longer makes a check reachable; is_check_follow_up guard in resort() and settle_hand; OUTSIDE regex turns a not-possible next step waiting on an outside event into a history note (handled, no card); triage keeps at most half of by_hand_max. A plain "in the iPhone simulator" check stays the agent's (tested). After: whole suite passes, as do the other outcome suites.

Why B1278/F851's checks missed it: they tested covering follow-ups and the re-sort of anywhere vs iPhone checks, never a check text that names the Simulator only as already tried, a follow-up's own title, an outside-event next step, or the triage target.

**Not verified**: the effect on openwhispr-local's real queue (another project's runner; it picks this up on upgrade). The OUTSIDE regex covers phrasings like "look again if/when", "once Apple/Google/upstream ..."; other phrasings still queue.
- Fixed main's test_web_needs: prune_notes (C113) crashed with no project loaded; guarded with AttributeError.
