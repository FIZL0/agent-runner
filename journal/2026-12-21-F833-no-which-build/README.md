# F833: can't-reproduce never asks which build

- BUG_PROMPT (brief.py) no longer tells agents to block with `DECIDE: Couldn't reproduce ...`; it says never ask which build, retest on the current build (test device, Simulator, here), tick with `--reproduced no` + `--skipped-check --by device` + a journal note, or re-queue with `plan add`.
- `done`'s refusal text in bug_evidence.py said the same DECIDE; changed to match. guide_control.py line updated.
- Test in test_bug_reproduce.py: the brief says "never ask the person which build" and holds no `DECIDE: Couldn't`.

**Not verified**: that a live agent session on an iFizBox bug now ends without a DECIDE (needs a real can't-reproduce bug run; only the brief text is checked).
