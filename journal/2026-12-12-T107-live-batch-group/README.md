# T107 Watch the batch group during a real batch merge

- The served run page (http://192.168.0.8:8770/p/agent-runner/) now has the F766 code (`mergeGroupHTML` in its HTML).
- run.log's last batch ("merging together with") was 2026-12-12T05:36, before the merge queue (F767d1) landed; none
  in the 12 hours and ~1000 log lines since.
- Waited 25 minutes on run.log for a "merging together with" or "reusing the merge already built" line: none came.

**Not verified**: the batch group drawn on the live page during a real batch merge: no batch merge happened while
I watched, and batches look rare since the merge queue. The view itself was checked from live rows in T98
(status-live-390.png). Filing a fourth follow-up for the same check would loop; I left it to the person.
