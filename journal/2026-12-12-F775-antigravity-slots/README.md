# F775: Antigravity in slots

- config: a [models] role may name `antigravity:<model>` (CLI_PROVIDERS accepted by parse_model and task_model); `cli_model()`.
- slots: `Agy` backend (no Remote Control, no stream engine) runs `agy -p` with the brief; backend_for picks it.
- loop: `park_agy` parks a task whose agy pool is at 0% (`agy usage`, read at most every 5 min) until the reset; parked tasks are picked over.
- login.missing: an antigravity task with no agy login is held like other providers.
- test_antigravity: slot test with a fake agy runs task F1, and park/unpark.

Limits: agy keeps no transcript the runner reads, so the stall check sees no transcript activity; a resume starts agy again on the brief.

**Not verified**: a real agy (not installed here); a full run loop start through the hidden terminal (the argv the slot runs was run directly instead).

Retry: cherry-picked only the F775 commit from wip/F775 (it had T100 commits mixed in) onto main after B1123; test_antigravity, config, slots, loop, login, control pass.
