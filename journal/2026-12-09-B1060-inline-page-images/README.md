# B1060 inline a page's local pictures in its copy

- Reproduced: tests/test_page_copy.py on main's code: the copy kept `src="shots/a.png"` and a file path (3 FAIL).
- Fix: `page_copy.inline_images` turns every local <img src> (relative, absolute, file://) into a data: URI;
  used by `publish_page` and `plan concept --file` (two lines in plan.py, outside the listed files, as the brief names that command).
- After: the same test passes. Remote, data: and missing pictures are kept.

**Not verified**: a real claude.ai publish of an inlined page (needs the one-shot publish; size of big pages not measured). CSS background images and <source>/srcset are not inlined.
