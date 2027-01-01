# T328: desktop sizes before/after F911 scratch cleanup

- Before (R221): ~117 GB in `claude-<uid>/s/<12 digits>/` on the desktop.
- After (now): `/tmp/claude-1000/s` 41 MB (26 folders), `~/.cache/claude-tmp/claude-1000/s` 43 MB (1 folder). /tmp tmpfs at 28%.
- Dry run of `waste_disk.ended_scratch` on both temp roots: 27 scratch folders, 0 ended (all recent or in use), so nothing left for it to remove. One top folder has an old mtime but newer writes inside / in use, as designed.
- No code change.

**Not verified**: none (the 117 GB "before" figure is R221's, not re-measured).
