"""B1342: memory_watch must not crash when no config is loaded (state.C is None, as in tests)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent_runner import state, watch_guard  # noqa: E402


class _Stop(Exception):
    pass


calls = []


def _sleep(_s):
    calls.append(1)
    if len(calls) > 2:
        raise _Stop


watch_guard.time.sleep = _sleep
watch_guard.shared_tools.prune = lambda: None
watch_guard.shared_tools.say_memory = lambda: None
state.C = None
try:
    watch_guard.memory_watch()
except _Stop:
    print('  ok   memory_watch goes on with no config loaded')
except Exception as e:  # noqa: BLE001
    print(f'  FAIL memory_watch crashed with no config: {e!r}')
    sys.exit(1)
print('\nall checks passed')
