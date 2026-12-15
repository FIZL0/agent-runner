# B1157a: the rest of B1157

B1157's fix (DECIDE lines read when no option-tasks file was written) is on main and its test passes. What was left:
the no-file path called `asks_of(text, uuid)` without forwarding `bare`, so Needs you (which reads with bare=True)
dropped a DECIDE line with no bracket: that question was still lost. Obvious: `file_asks` takes `bare` and every
other path forwards it; this one line did not.

## Reproduced
Added to `test_no_file_decide_lines_b1157`: `Q.ask([you, say('DECIDE: Which build for the phone?')], bare=True)`.
On main's code: `FAIL no bracket: still asks under Needs you`. After forwarding `bare`: all checks passed.
The chat card (bare=False) still asks nothing for a no-bracket line, as before.

## Not verified
- A live control session; transcript fixtures only (a real session costs a real chat).
