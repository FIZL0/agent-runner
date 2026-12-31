# T258: live check, merge-queue gates running with slots nearly empty

- `run status`: only one other slot busy (s1, T257), merge queue 34 in order, 4 of 6 gates running.
- Screenshot of the live run page at 1280 (localhost:8770): the state pill reads "1/5 working · 33 merging" (warn tone from queue), not "Stalled"; no "Merge queue · finished" seen.
- Code: `ui_model_snapshot.py` pill only says Stalled when `not working and not merging`, so at 0 slots busy with gates running it shows "0/5 working · N merging".

**Not verified**: the exact moment of zero busy slots (one slot was busy; emptying it would disturb the run). The `#work` hash did not switch the screenshot to the Work page, so the Work page card itself was not pictured; the pill is drawn from the same snapshot.
