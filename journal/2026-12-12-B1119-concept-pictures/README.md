# B1119: concept pages filed with --file lose their pictures

- Reproduced on main's code: new tests/test_concept_pictures.py failed 6 checks: srcset, CSS url() (style
  attribute and <style>), SVG <image href> were left as file names, and `plan concept-updated --file` copied the
  page with no inlining at all (shutil.copyfile) - the likely path K20 took: plain <img src> was already inlined
  by `plan concept --file`, but an update overwrote the copy with the raw page.
- Fix: page_copy inlines srcset, SVG image href and CSS url() too (SVG mime set even where mimetypes lacks it);
  concept_news.updated inlines; `plan concept` / `concept-updated` warn on stderr naming pictures with no file.
- Failed first try: url("data:…") broke a style="…" attribute; now url(data:…) unquoted (checked in test).
- After: all checks pass; headless shot of the served copy (concept_pick.local_copy of the inlined page) at 390
  shows the SVG img, the PNG via srcset and the CSS background all drawn.

**Not verified**: the live iFizBox K20 page itself (another project's run; the same code path is tested here).

Second attempt (after the first was parked): the first's gate failed on tests/test_control.py, which fails the
same 9 checks on main's own code (prompt-length checks, unrelated); re-applied the work, re-ran the before (7
FAILs + missing_images error on main) and after (all ok).

Third attempt: re-applied wip/B1119-2 code on fresh main (B1123 fixed test_control); test_concept_pictures all ok.
