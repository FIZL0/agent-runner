# B1276 Needs-you review: reworded options replace the old ones

- Before: new test `test_reworded_options_replace` failed on main's code ("two reworded give two": got four options).
- Why R149's check missed it: its tests only covered a model repeating the exact old names, or sending one added option; never a reworded set, so "keep old options whose name was not repeated" looked right.
- Fix: options carry `add`; old options are kept only when every sent option is marked as added (PROMPT asks for it). After: suite passes.

**Not verified**: a live model run (Haiku) following the new `add` field; tests use a fake model.
