# T201: check F829a's Settings row (spare limit, three-way choice)

- The earlier session's screenshots (saved on leftover/T201) showed the main Settings view only; the spare row is not there:
  `run.spare_limit` lives in the Upkeep fold and is saved for this machine (Local scope).
- Took a 1280-wide headless shot of the live run page with `run shot`, clicking This project › Local, then Upkeep.
  The row "Use spare limit · Use usage that would expire" shows a select reading "Near the weekly reset"
  (this machine's value). Crop: `spare-row.png`. No layout problem seen; the only overflow reported is the
  section chip bar, which scrolls sideways by design.
- The three choices come from config_settings (`False, True, 'now'`) with words Off / Near the weekly reset / Now
  (setting_words.py); the select is built from those.
- Dropped the earlier full-page shots from the commit (large, and they did not show the row).

**Not verified**: the open drop-down list itself (headless shot cannot open a native select); the three option
words are taken from the code above, not from a picture.
