# B1305 FLAKE: answer with a quoted name of over three words

Before (main code): `flake_names('"make -C native package"')` returned `[]` — the quotes were stripped, then
plausible_name counted four words and refused it. Failing check on main: ran that call, output `[] []`.

Fix: merge.flake_names takes a name wholly in quotes/backticks as it is (no word count). Prose outside quotes is
still refused by plausible_name.

After: tests/test_flake_marker.py's new B1305 lines pass (quoted, backticked, list, prose refused).

Why B1270's/F856's checks missed it: they tested the merge queue's repair order and the line cap, never the
parsing of the FLAKE: line's names, so a 4-word quoted name was never exercised.

**Not verified**: none.
