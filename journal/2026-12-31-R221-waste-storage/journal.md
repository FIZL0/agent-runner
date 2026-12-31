# R221 waste storage
Read only. Measured with btrfs filesystem du -s (exclusive) at nice 19, one at a time, on rycs and omarchy-desktop (ssh). Result in plan/research/waste-storage.md; page journal/R221/findings.html.
Key find: Claude Code temp layout claude-1000/s/<12 digits>/scratchpad is not matched by vitals.session_folders (slug/UUID), so 117 GB of ended session folders are never cleaned.
No settings changed. Nothing deleted.
**Not verified**: unpushed/uncommitted work in gates and repair trees (out of scope; F911 must check per tree); liveness of the newest session folders (no per-folder process check); ~/.cache internals.
