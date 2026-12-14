# B1048 pinned chat row padding

Reproduced: new tests/test_page_css.py failed on main (40px < pin edge 62px). Set hover-block .crow:has(.pin.on) .thread padding-right to 66px; test passes.

**Not verified**
- no visual screenshot of a pinned live chat: the demo needs a pinned chat with a live dot; the CSS test asserts the geometry.
