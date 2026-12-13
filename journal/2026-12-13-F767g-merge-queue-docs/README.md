# F767g merge queue docs

Redone fresh on today's main (wip branches failed on conflicts): reapplied the wip's REFERENCE.md and GLOSSARY.md text, which applied cleanly, and added `[run] gates_max` (default 0) to config.py DEFAULTS, since gate_pool.py reads it and the runner.toml block names it.
Glossary: "Merge queue" was already taken by GitHub's PR queue, so the term is "Run merge queue".
Slip: first applied the patch in the main checkout by mistake; reversed it at once with `git apply -R --index` (main checkout clean again).
tests/test_runner.py passes (D3 included).

**Not verified**: the full gate runs in `done`.
