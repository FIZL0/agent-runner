# F775 Antigravity in slots

Redone on today's main (per the person: do not reuse wip branches). The code from wip/F775-4 still applied
cleanly to agent_runner/ and tests/ only; its earlier failures were main's broken test_control (fixed, B1123) and
conflicts in plan/CHANGELOG files, which are not carried over.

- config: `antigravity:<model>` is accepted for a [models] role (`cli_model`).
- slots: an `Agy` backend runs `agy -p ... --output-format stream-json` in the slot; no remote flags, no transcript.
- loop: `park_agy` parks a picked task when its pool in `agy usage` has a window at 0%, until the reset.
- login: `missing` checks agy's own login.
- test: a fake agy runs task F1 in a slot worktree; parking and its release are checked.

**Not verified**: a real `agy` binary (not installed on this machine); checked with the fake only.
