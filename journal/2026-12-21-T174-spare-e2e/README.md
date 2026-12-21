# T174: real (spare) session near the weekly reset

- Read spare.py / spare_prompt.py / done.spare_refusal. Usage reading: the weekly window reset at 2026-12-21 02:00 UTC,
  hours before this session (now 14:48 UTC), so spare.verdict says "the weekly window has reset"; no (spare) task can
  be queued for real until the next window's last 24 h (from about 2026-12-27 02:00 UTC).
- Nothing changed in code. Blocked with --until date:2026-12-27 so the check reopens inside the window.

**Not verified**: the whole end-to-end run; it needs the real clock inside 24 h of the weekly reset.
