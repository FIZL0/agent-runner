# Which test runs are waste, and what would stop them (R220)

Window: 2026-12-24 to 2026-12-31 (7 days), read from `.runner/run.log` and `.runner/fixer.log` (rycs) and each project's
`run.log` over ssh (omarchy-desktop, read only). No suite was run. Every count is a log line. Double logging: checked, no
two lines are identical (same second, same text), so the counts are not doubled.

## What the log cannot say (so what is estimated)

- **The run log records no gate start, end or minutes.** A gate leaves a line only when it fails (`its gate failed on …,
  not yet passed`; `its gate failed; out of the queue`) or when its entry lands. Machine minutes are therefore an
  estimate: past notes put one full gate at 11-20 min with the queue backlogged. I use **15 min** and say so wherever
  minutes appear. A failed gate stops at its first failing suite, so it costs less than 15 min: the real total is
  probably 40-100% of what I give. **F910 must log every gate (start, end, entry, stack depth, result, first failing
  suite, suites run) before anything else.**
- The brief's 625 starts for 12-30..12-31 were counted from other lines; my count of gate results for the same day is of
  the same size (1745 failed-ahead + 135 own failures + 159 landed).

## agent-runner on rycs, per day

| day | landed | failed on an entry ahead | failed own gate (out for repair) | merge-fail lines | killed | stack conflicts | repairs ending with no change |
|---|---|---|---|---|---|---|---|
| 12-25 | 69 | 0 | 157 | 52 | 0 | 82 | 23 |
| 12-26 | 117 | 0 | 65 | 61 | 0 | 2 | 20 |
| 12-27 | 20 | 0 | 2 | 2 | 0 | 0 | 1 |
| 12-28 | 15 | 0 | 2 | 2 | 0 | 0 | 0 |
| 12-29 | 18 | 13 | 6 | 4 | 0 | 0 | 1 |
| 12-30 | 93 | **1638** | 99 | 52 | 13 | 10 | 30 |
| 12-31 (to 11:30) | 66 | 107 | 36 | 1 | 23 | 6 | 1 |
| **7 days** | **398** | **1758** | **367** | **174** | **36** | **100** | **76** |

Gate results (each failed-ahead, failed-own and landed line is one gate): about 1758 + 367 + 398 = **2,500 for 398
landings, 6.3 per landing**. At 15 min that is up to ~37,000 machine minutes (~620 h), ~94 min per landing; the
failed-ahead part alone is ~26,000 min (70%).

### Shares of the ~2,500 gate results

| kind | gates | share | note |
|---|---|---|---|
| passed, entry landed | ~398 | 16% | the useful ones |
| failed only because of an entry ahead | **1758** | **70%** | 1638 of them on 12-30 (one incident, below) |
| failed on their own, sent to repair | 367 | 15% | 76 repairs found nothing to change (flake/load), ~46 fixes were real |
| killed for memory (signal 9) | 36 | 1.4% | rerun with no repair session: works as designed |
| merge conflict before any test ran | 100 lines | n/a (no test ran) | 82 on 12-25, 99 of 100 before 12-27, since fixed by the joinable files |
| flaky (failed in the gate, passed alone) | 30 | 1.2% | test_red_queue 7, test_merge_queue_run 4; T283 filed |
| cancelled / restarted | not logged | ? | 11 real restarts; a gate outlives the runner (adopted, not rerun); a stack rebuild cancels the gates behind and no line says so |

### The one incident that is the waste (12-30 00:54)

B1286 failed at the head of a **stack of 36 entries** (B1286, B1302, V133, … T267). Each entry is gated on top of every
entry ahead of it, all at once, so one red entry made **all 35 behind it fail on the same fault** (00:54:50-01:00:03).
When B1286 left the queue for a repair (01:00:52) the other 35 were rebuilt and gated again, and the next red entry did it
again. The cost is *(bad entries) x (stack depth)* gates, not *(bad entries)*. 792 + 801 failed-ahead lines fell in the
hours 00 and 01; B1296a alone failed ahead 57 times, F872/F865a/F869/T258 about 48 times (118 different entries over the
week). On days with no deep stack (12-25..12-29) the count was 0-13. B1286's own repair committed nothing
(`gave no FLAKE:/MAIN: line`): its failure was load or a flake, and the whole stack paid for it.

Also: `restart due for over …` is logged 2,217 times (~300 a day) while merges "made no end": it costs no test but shows
the stack waiting on one repair.

## The same suite on the same code, more than once

A task's code can run its suites in the session, in `done`'s gate, in premerge, in the merge gate (whole on core files,
`test_since` otherwise), and again after a repair.

- `.runner/gates/*.pass|.failed` (a result kept per exact tree, `merge.merge_gate`) holds 264 records, **none newer than
  12-13**, and the line `the gate already passed on this exact merge; not run again` appears **0 times in the 7
  days**. The gate pool (`gate_pool.py`) has no `gate_key` or `.pass` in it. So **the result kept per tree exists in code
  but the queue does not use it**: every gate starts from scratch, also the rerun of an unchanged stack (76 `gate runs
  once more` after an empty repair, 36 killed, 30 flakes: ~140 of ~2,500, 5%).
- Per tree a key only helps an identical stack: an entry gated after one ahead of it leaves is a different tree.

## What other settings would have cost (15 min per gate, 7 days)

| setting | gates saved | minutes saved | what would get through |
|---|---|---|---|
| Stack depth capped at 6 (= `gates_max`): the 7th entry waits; a red head fails at most 5 behind it | ~1,300 of 1758 | ~19,000 | nothing: a failed-ahead result is never a verdict. Only deep entries start later, but 6 gates is all that runs at once |
| Batches (one gate for k entries, bisect on red) | ~1,500 | ~22,000 | nothing: blame comes from a smaller gate |
| Result kept per exact tree, used by the queue | ~140 | ~2,100 | nothing |
| One plain rerun of a failed gate before a repair session | 76 sessions + their reruns | ~1,100 + tokens | nothing |
| `test_since` | on since 12-30 06:45; 798 gates used it | not measurable | not measurable (below) |
| `[run] mode = "rapid"` (F906: no merge gate) | all ~2,500 | up to ~37,000 | ~46 real fixes in the week land red first (below) |

`test_since` (tools/test_since.py): runs suites named after or importing a changed module; the whole suite for a core file or a
file no suite names; none for plan/, CHANGELOG, journal/. No landed merge was found red in the 7 days because of a skipped
suite (`red_main.py` logged none), but that is absence of evidence: with no record of which suites ran, a miss shows only as
a later red main. F910's gate record makes it measurable.

### What the gates really caught (evidence for keeping a gate)

`the repair session committed N fix(es) on the merge` (46 lines in 7 days). Each is a bug the task's own session could not
see, since the branch passed alone:

- two tasks fine alone, wrong together: B1212 vs B1210/B1219 (a merged change dropped a call); F838's setting-words
  group vs main's F166/F681 checks; test_web_tool_page's three identical questions vs `same_asks`;
- a size rule hit only by the merge: B1314 pushed `merge.py` and `slots.py` over the 1500-line limit (12-30 00:31);
- a test expecting every textarea to block the drawer vs a later change (B1212).

So the merge gate catches about 46 per 398 landings (12%), all of them interaction bugs. Rapid mode would land them red and
the nightly (F907) would find them a day later.

## Other projects (omarchy-desktop, 7 days, run.log read over ssh)

| project | landed | gate failed | failed ahead | killed | repairs | empty repairs | flaky | note |
|---|---|---|---|---|---|---|---|---|
| iFizBox | 283 | 34 | 5 | 0 | 16 | 6 | 1 | `done_test` check-fast.sh, rapid; the only other with failures: 0.12 per landing |
| lumen | 241 | 2 | 0 | 0 | 2 | 1 | 0 | cargo test --workspace, gates_max 3 |
| sunbird | 82 | 1 | 0 | 0 | 1 | 1 | 0 | |
| comeover | 175 | 1 | 0 | 0 | 1 | 0 | 0 | rapid |
| openwhispr-local | 108 | 1 | 0 | 0 | 1 | 0 | 0 | rapid |
| openscrap | 78 | 0 | 0 | 0 | 0 | 0 | 0 | rapid |
| veil | 66 | 1 | 0 | 0 | 1 | 0 | 0 | rapid |
| Clay | 32 | 2 | 0 | 0 | 1 | 0 | 0 | |
| TrueNAS | 16 | 0 | 0 | 0 | 0 | 0 | 0 | |
| partyboard | 1 | 0 | 0 | 0 | 4 | 1 | 0 | |
| ps2-decomp-kit-linux, sidedrop | 3 | 0 | 0 | 0 | 0 | 0 | 0 | |
| openmx, openmx-mods, opentennis, dotfiles | | | | | | | | no `run.log` under ~/repos there |

Other projects stay near 1.0-1.15 gates per landing: **the waste is agent-runner on rycs**: deep stacks (36) with a
6-gate pool, and 506 suites. Their gate minutes cannot be given (no durations logged).

## Tests that take the most time, and that never failed

Suite durations are not recorded, so a time ranking is not possible from the logs. What they say: in the whole
`fixer.log` the suites failing a gate are few: test_control 19, test_merge_queue_run 17, test_runner 12, test_settings 8,
test_no_claude 6, test_web_chat_bars_scroll 5, test_red_queue and test_loop_upgrade 4 each. In the 7 days 9 of 506
suites appear in a repair's failure line: **~497 never failed a repaired gate** (output of a failed-ahead gate is not kept, so a
suite that fails only inside a deep stack is not counted).

## Ranked fixes (minutes saved against bugs let through)

| # | fix | saves (7 days) | bugs through | choice needed |
|---|---|---|---|---|
| 1 | Log every gate (start, end, minutes, depth, result, first failing suite, suites run) | makes the rest measurable | none | no: F910 |
| 2 | Cap the stack depth (`[run] stack_max`, default `gates_max`) | ~19,000 min | none | the number |
| 3 | Batch the stack, bisect on red | ~22,000 min | none | batches yes/no |
| 4 | One plain rerun of a failed gate before a repair session | ~1,100 min + 76 sessions | none | no |
| 5 | The queue uses the result kept per exact tree again | ~2,100 min | none | no |
| 6 | Rapid mode for agent-runner itself, with the F907 nightly | up to ~37,000 min | ~46 interaction bugs a week land red first | **yes** |

Recommendation: 1 (in F910), 2, 4, 5 without asking (no bug gets through, about half the minutes). 3 once 1 gives
numbers. Keep this repo on the merge gate (6 is the person's choice): its real catches are exactly the interaction bugs rapid
mode would land on main. Other projects: nothing to change.

## Not verified

- Gate minutes (not logged): 15 min per gate is from earlier notes in run.log.
- That failed-ahead gates are waste is read from the log wording; no gate's output was opened.
- That the gate pool never reads `.pass` is from grep, not from a run.
- omarchy-desktop counts are greps of each run.log for the week; four projects had no log.
- test_since misses: no source in the logs.
