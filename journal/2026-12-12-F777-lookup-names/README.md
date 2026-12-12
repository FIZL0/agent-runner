# F777 look names up before saying cannot

- Added LOOKUP_NAMES (guide_text.py): look unknown names up in ~/.claude/ACCESS.md, ~/.ssh/config (+Includes), `agent-runner hosts`, try `ssh NAME`; file other-project changes where that runner lives with plan add.
- Put it in the slot brief (brief.PROMPT) and the control brief (CONTROL bullet next to `hosts`).
- tests/test_brief_lookup.py checks both carry it.
- Optional "hosts learns ssh-config hosts" not done.

**Not verified**: a live control session asked to file to a project on an ssh-only host (needs a real chat session; only the brief text is tested).
