# F675 done --review

- Added `--review nothing|skipped|fixed:<what>|filed:<IDs>` (and `fixed:<what>;filed:<IDs>`) to `done`.
- `done_refusals.review_refusal`: refuses a missing one (when `[run] review` is on, the task ticks and is no concept) with the exact flag, and a malformed one with the forms.
- done appends the matching `review: …` line to the commit message itself, so PR mode (pr.py) and History keep reading it; no fallback reads an old hand-written line.
- Brief (REVIEW_PROMPT/ONCE_REVIEW) asks for the flag; test_review/test_harness strings updated.
- Tried: first regex let `\S` eat the `;`; fixed.

**Not verified**: none (full gate passed locally).
