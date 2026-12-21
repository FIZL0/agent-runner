# F823c Spare limit, part 3: the switch and the docs

- The Settings row for `[run] spare_limit` already came with F823a (setting_words: Upkeep group, right after the audit
  rows, saved for this machine via `_HOMES` = DEVICE, a switch). This task rewrote its description in the brief's
  plain words ("uses leftover Claude usage to research one proposal at a time for your yes or no. Saved for this machine").
- No change to `060-settings.logic.js` was needed: the switch is drawn by the general row code. Decided not to make it a
  Settings question (SETTING_ASKS) like Audit by itself: the brief asks for a switch only.
- `tests/test_setting_ask.py`: test_spare_row checks type switch, group upkeep, home device, default off, the plain
  words, and that it sits right after Audit by itself in order.
- `docs/REFERENCE.md`: a **Spare limit** bullet after Auto audit with all the rules from spare.py's docstring.
- Screenshots: `shots.py` here serves this worktree's run page on a throwaway repo and shoots Upkeep at 390 and 1280
  (upkeep-390.png, upkeep-1280.png). The row shows with its switch off, no sideways overflow (the chip bar scrolls).

Tried and failed: tools/lab.py serves its own example settings (no Upkeep); the first `/settings` read in headless
chromium is sometimes dropped ("Could not reach the run page"), as B1152 was for Tools; the script clicks Try again.

**Not verified**: the screenshots show the row; the "Who can open the run page?" first-run question covers the
bottom, which is the fresh test repo, not this change.
