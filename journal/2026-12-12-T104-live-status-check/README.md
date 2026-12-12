# T104: the live run page's Status after F766

- Shot the served live run page (https://omarchy-corsairai…:8771/p/agent-runner/#status, agent-runner 0.126.0, which has F766 and T98) at 1280: live-1280.png. Working rows, Finishing up with one task (F767g), no overflow. Renders fine.
- No batch merge was in progress at the time (one task finishing), so the framed "merging together" group could not be seen live. With the merge queue (F767d) on by default, finished tasks now land one by one through the queue, so a live batch may not happen again; F767f replaces Finishing up with the merge queue view.

**Not verified**: the framed batch group on the live page (no batch running; the queue path makes batches rare). Its look is covered by tests/test_web_status_view.py's fixture shots from T98.
