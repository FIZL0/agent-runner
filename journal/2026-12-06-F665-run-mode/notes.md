# F665 [run] mode: rapid / careful / production

- `MODES` + `apply_mode` in agent_runner/config.py: a preset laid under the settings files' keys after `given`
  is read, so a key set by hand wins and preset keys do not count as given.
- Failed first: `[run] mode` was a REMOVED key (the 0.32.0 pick mode), dropped before it was read. Took it out
  of REMOVED; an old or unknown value now warns in the run log and counts as "careful".
- rapid's "done runs affected_tests": `done` already runs `[run] affected_tests` when set; there is no generic
  affected command, so rapid only uses it when the project has one (documented in the key's comment).
- Documented in `run settings` through the DEFAULTS comment.

**Not verified**: a real run in each mode (only Config resolution is tested).
Next: none.

- Gate fixes: test_home used [run] mode as its removed-key example (now wizards); REFERENCE.md and
  setting_words needed the key; test_web_home's node driver exited before a piped write over 8 KB ended
  (the new setting grew it), now it exits in the write callback.
