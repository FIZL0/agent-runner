# T100 stall check: tool output growth

Redone fresh on main (wip branches not reused, per the note). watch.stalled() now also counts bytes the tool process tree wrote (/proc/<pid>/io wchar, new tree_written) as a sign of life apart from CPU. Test test_stalled_tool_writing: a no-CPU tool whose output grows for 70 min is not stalled; a silent one is.

**Not verified**: a real long network-bound tool in a live session (needs a 65+ min live run); covered by the mocked-clock test.
