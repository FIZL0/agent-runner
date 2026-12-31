# B1340 Lazy mode shortcuts with Caps Lock and Shift

Before (main): the lazy-mode handler in 189-lazy.js looked up `e.key` directly, so with Caps Lock on, `j` arrives as
`J` and runs J (move the Plans row) instead of moving; `n` arrives as `N`, `h` as `H`, and so on. The new
test_lazy.py check `test_caps_lock_and_shift`, run against main's code (git archive main in /tmp, new test copied in),
FAILS: "B1340: the lazy keys read the key through lazyKey" (main reads the raw `e.key`, so no Caps Lock fixing exists).

Fix: `lazyKeyOf(key, caps, bound)` + `lazyKey(e)`: with Caps Lock on the letter's case is flipped back; then a letter
that is bound in only one case answers to both (Shift+c = c, Shift+w = W). Used in the main lazy handler, the page-mode
handler (j k h l i + panel keys), the i/Tab focus wish and the n/N box wish. 184-keys.js left as is: its shortcuts are
Alt+letter via e.code-like matching and Ctrl+C already takes both cases.

After: test_lazy.py all checks pass; the node table covers j, J+Caps, k/K, n/N with and without Caps, Shift+c, Shift+h,
w, g/G (G is a run key, so Shift keeps it), Enter and digits.

Why B1300/F859's checks missed it: they were about controls' speed and pressure files, unrelated to key case;
nothing tested key case before.

**Not verified**: a real keyboard with Caps Lock in a browser (node harness with getModifierState stub instead).
