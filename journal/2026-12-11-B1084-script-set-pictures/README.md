# B1084: pictures a concept page's script sets show in the run's copy

Reproduced: tests/test_page_copy.py's new case (script builds 'court-640.png' from data-b) failed on the branch base;
before.png shows the copy in headless Chromium with a broken picture.
Fix: page_copy.inline_images adds, at the head, a map of picture files beside the page (and in folders the page names
as "dir/") whose name or stem's first word the page's text holds, as data: URIs (25 MB cap), plus a small script
that swaps an <img>'s set src (property or setAttribute) for its data: URI. Literal <img src> files are left out of
the map (B1060 inlines them). after.png: the same page's copy loads the picture (LOADED 1236).
Guide: the concepts guide (guide_topics.py, where that text lives, not guide_control.py) tells authors to prefer literal src.

**Not verified**: opentennis K32 on ryha itself (another machine's page); srcset, CSS backgrounds and
new Image() via fetch are not covered by the shim.
