# C123 merge.py split

Moved the research-task group (research_code..research_held) to agent_runner/merge_research.py, re-exported from merge.py; added it to state.FAMILY so tests share names. Moved test_research_queues to tests/test_merge_research.py. Narrowed T245 and T313 files (check-only tasks) to their tests; B1343 keeps merge.py (queue logic).

**Not verified**: full gate not run by me (done runs it).
