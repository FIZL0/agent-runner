"""T50: serve the demo project's run page (holding a B1034 edits-held ask) on a port, for a screenshot."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import importlib  # noqa: E402
import pkgutil  # noqa: E402
import agent_runner  # noqa: E402
for m in pkgutil.iter_modules(agent_runner.__path__):  # every module first: init shares C with those loaded
    if m.name == '__main__':
        continue
    try:
        importlib.import_module(f'agent_runner.{m.name}')
    except Exception:  # noqa: BLE001
        pass
from agent_runner import state as S, web  # noqa: E402

S.init(Path(sys.argv[1]))
S.share_bridge = None
import agent_runner.watch_usage as WU  # noqa: E402
WU.C = S.C  # B1078: watch_usage is not in state.FAMILY, so init leaves its C None; set it here
srv = web.serve('tok', int(sys.argv[2]), '127.0.0.1')
time.sleep(int(sys.argv[3]) if len(sys.argv) > 3 else 120)
