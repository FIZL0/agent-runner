# B1222 (spare) proposal card renders its markdown

## Before (main, f33164b2b)
- `python3 tests/test_spare_prompt.py` with the new B1222 checks: FAILED (`spare_prompt` has no `card_text`).
- An ask file `{"summary": "# Proposal\n\n## Options\n\n- Do A\n- Do B"}` (what B1216's brief told agents to write)
  read by `need_detail.asks_file`: summary `'# Proposal ## Options - Do A - Do B'`, text `None`. The summary's
  whitespace is folded, so headings and lists can never render; only the ask file's "text" is drawn as markdown
  (needExplain / explainHTML).
- Why B1216's check missed it: its test was written after `sys.exit(...)` in tests/test_spare_prompt.py, so it never
  ran, and it only checked the prompt's words, not what the card gets.

## Fix
- `spare_prompt.card_text`: `done --blocked` of a (spare) task copies docs/spare/<ID>.md into the ask file's "text"
  (a "text" the agent wrote stays); the brief now says "summary" is one sentence and the markdown goes in "text".
- done.py calls it on a block, after the (spare) refusal.

## After
- Same suite: all ok (headings and lists kept in `text`, summary kept, a non-(spare) task writes nothing).

## Not verified
- The Needs you card itself in a browser: no (spare) task is blocked here to show; the rendering of "text" is the
  existing B809b path, not changed here.
- A concept card from a page the agent still publishes is not prevented in code (only the brief says not to).
