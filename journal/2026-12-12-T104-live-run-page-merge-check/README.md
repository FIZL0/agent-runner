# T104: live run page with the F766/T98 merge view

- The up run (0.126.0, 127.0.0.1:41937) now serves the F766 code: its page holds `mergeGroups(ms).map(mergeGroupHTML)` in the Finishing up section.
- Shots at 390 and 1280 of the served page (#status): renders, no sideways overflow; Finishing up shows "Nothing is finishing up."

**Not verified**
- The batch group drawn while a real batch merge runs: no merge was in progress when checked (3 slots working, none finishing). T98 already shot the view from live rows; the next batch merge shows it on the page.
