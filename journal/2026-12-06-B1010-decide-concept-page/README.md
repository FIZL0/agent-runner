# B1010 — a chat's DECIDE about a concept shows its filed page

Next: none.

- Reproduced: new test `test_concept_page_b1010` (K23 filed with only a claude.ai page, DECIDE naming K23 with no link) failed on main ("the filed page, linked").
- Fix: `chat_question.filed_page(kid)` reads the plan's `concept page: URL` for a K item; `ask_of` uses it when no link and no local copy, setting `page` and `concept` (linked like a link after the bracket; framed only when the run has a copy, via the existing path).
- Test passes after the fix.

Why K23 had no local copy: `plan.concept_copy` only copies when publish-page kept a `<tid>.html`/`.url` with the same URL; a page published outside `run publish-page` (e.g. Claude's own artifact tool in the chat) leaves none to copy. Not changed: the fallback covers it.

**Not verified**: the opentennis K23 case itself — no opentennis plan or concepts dir found at ~/repos/opentennis on this machine; the copy cause above is read from code, not observed.
