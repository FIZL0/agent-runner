# B1032 concept options from captions, not h2 headings

Reproduced: K45's page (copied to tests/data/k45_concept_page.html) parsed to options
['What each does', 'In every option', 'More that could go into A', 'Pick one']; the new test failed.
Cause: the page names options in `<div class="cap">A · …</div>` captions, which the parser never saw as headings,
so it fell back to h2s. Fix: `_Copy` records caption blocks (class cap/caption, figcaption); two or more lettered
captions are the options. Test now passes: A, B, C, A recommended.

**Not verified**: the run app card by hand (the model test covers what it reads).
